#!/usr/bin/env python3
"""Records visits in which the prompts are entered by a script instead of by hand.

    python record_auto.py CONTROL_FOLDER

Uses the person's own Opera in the same way as record_opera.py: it waits until Opera is closed, starts
it on the Wi-Fi route (country must be RU), records ONE new window and no other, opens the shared link
in a private window, and at the end closes Opera and opens it again normally. Guest visits also use a
private window, which has no cookies or logins. Network recording, saving and log are those of record.py.

The steps come as small command files in CONTROL_FOLDER (see main and commands). The script pastes and
sends the three prompts, each after the previous answer has finished, and clicks the share buttons.
It never types or reads a password and never solves a captcha: the person does that.
The log row says that the prompts were entered by a script.
"""
import asyncio, glob, json, os, queue, re, subprocess, sys, threading, time
from urllib.parse import urlsplit
sys.dont_write_bytecode = True
import record as R
import record_opera as O
import websockets
M = R.M

IDLE = 45 * 60
BOX = """(()=>{const a=[...document.querySelectorAll('textarea,[contenteditable="true"]')].filter(e=>{const b=e.getBoundingClientRect();return b.width>100&&b.height>10});
return a.sort((x,y)=>y.getBoundingClientRect().bottom-x.getBoundingClientRect().bottom)[0]||null})()"""
CENTER = "(()=>{const e=%s;if(!e)return null;const b=e.getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]})()" % BOX
TEXT = "(()=>{const e=%s;return e?(e.value??e.innerText).trim():null})()" % BOX
# Keeps a copy of what the page's own "copy link" button puts on the clipboard.
CATCH = """(()=>{if(window.__c!==undefined)return;window.__c='';const c=navigator.clipboard,w=c.writeText.bind(c),v=c.write.bind(c);
c.writeText=t=>{window.__c=String(t);return w(t)};c.write=async i=>{try{for(const x of i)if(x.types.includes('text/plain'))window.__c=await(await x.getType('text/plain')).text()}catch(e){}return v(i)};
document.addEventListener('copy',()=>{const s=String(getSelection())||(document.activeElement&&document.activeElement.value)||'';if(s)window.__c=s},true)})()"""
O.Browser.extra = ["--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding"]


def old_login(svc):
    """The login of the earlier recording: (field, value)."""
    for f in sorted(glob.glob(os.path.join(M.CAPS, svc, "*", "I1", "info.val")), reverse=True):
        i = M.read_info(f)
        for k in ("useremail", "userphone"):
            if i.get(k):
                return k, i[k]
    return "", ""


def same_login(body, want):
    """True if an address or number in the text, possibly with asterisks, is this login."""
    if "@" in want:
        got = re.findall(r'"([^"\s@]+@[^"\s@]+)"', body)
    else:
        want = re.sub(r"\D", "", want)[-10:]
        got = [re.sub(r"[^\d*]", "", g)[-10:] for g in re.findall(r'"(\+?[\d*][\d*\s()\-]{8,18})"', body)]
        got = [g for g in got if len(g) == 10 and sum(c.isdigit() for c in g) >= 4]
    return any(re.fullmatch(re.sub(r"(?:\\\*)+", ".*", re.escape(g)), want, re.I) for g in got)


class AutoPanel:
    """Stands in for the window of record.py."""
    def __init__(self):
        self.q, self.done, self.shot, self.clicked = queue.Queue(), threading.Event(), threading.Event(), threading.Event()
        self.result = {}


class Auto:
    panel = folder = svc = last_chat = None

    async def start(self):
        self.finished, self.blocked, self.same_account = set(), {}, "not shown"
        self.first, self.want = M.SERVICES[self.svc][2], old_login(self.svc)[1]
        await super().start()
        Auto.last_chat = self
        w = (await self.call("Browser.getWindowForTarget", targetId=self.tab))["windowId"]
        await self.call("Browser.setWindowBounds", windowId=w, bounds={"left": 0, "top": 0, "width": 1150, "height": 900})
        self.driver = asyncio.create_task(self.commands())

    def event(self, name, p, sid):
        super().event(name, p, sid)
        if name in ("Network.loadingFinished", "Network.loadingFailed"):
            self.finished.add(p["requestId"])
            for e in self.byid.get(p["requestId"], [])[-1:]:
                if p.get("blockedReason") or "BLOCKED_BY_CLIENT" in p.get("errorText", ""):
                    h = urlsplit(e["url"]).hostname
                    self.blocked[h] = self.blocked.get(h, 0) + 1
                if self.want and self.same_account != "yes" and name.endswith("Finished") and R.own_host(e["url"], self.first) \
                        and "json" in self.resp.get(id(e), {}).get("mimeType", "") and p.get("encodedDataLength", 0) < 500_000:
                    self.spawn(self.check_account(sid, p["requestId"]))

    async def check_account(self, sid, rid):
        if same_login((await self.call("Network.getResponseBody", sid, requestId=rid))["body"], self.want):
            self.same_account = "yes"

    async def js(self, code):
        r = await self.call("Runtime.evaluate", self.page, expression=code, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in r:
            raise RuntimeError("js: " + r["exceptionDetails"].get("exception", {}).get("description", "")[:200])
        return r["result"].get("value")

    async def click(self, x, y):
        for t, n in (("mouseMoved", 0), ("mousePressed", 1), ("mouseReleased", 1)):
            await self.call("Input.dispatchMouseEvent", self.page, type=t, x=x, y=y, button="left" if n else "none", clickCount=n)
            await asyncio.sleep(0.1)

    async def enter(self):
        for t in ("keyDown", "keyUp"):
            await self.call("Input.dispatchKeyEvent", self.page, type=t, key="Enter", code="Enter", windowsVirtualKeyCode=13, **({"text": "\r"} if t == "keyDown" else {}))

    async def shoot(self, name):
        await self.screenshot(os.path.join(self.folder, name + ".png"))

    async def send(self, i):
        """Pastes prompt i, sends it, and waits until the page text has not changed for 8 seconds."""
        text = M.PROMPTS[i - 1]
        await self.click(*await self.js(CENTER))
        await self.call("Input.insertText", self.page, text=text)
        await asyncio.sleep(1)
        if await self.js(TEXT) != text:
            raise RuntimeError("the text box does not hold exactly the prompt")
        size = "document.body.innerText.length"
        before = await self.js(size)
        await self.enter()
        await asyncio.sleep(3)
        if await self.js(TEXT) == text:
            raise RuntimeError("the prompt was not sent")
        last, still, t0 = -1, 0, time.time()
        while still < 8:
            if time.time() - t0 > 240:
                raise RuntimeError("the answer did not end")
            n = await self.js(size)
            still = still + 1 if n == last and n > before + 20 else 0
            last = n
            await asyncio.sleep(1)
        print(f"PROMPT {i} answered, page text grew by {last - before} characters in {time.time() - t0 - 8:.0f} s")

    async def commands(self):
        """CONTROL_FOLDER/cmd_N.json: js, click, send (list of prompt numbers), wait, shot, finish, cancel. Result in out_N.json."""
        print("READY", self.svc)
        idle = time.time()
        while not self.panel.done.is_set():
            if time.time() - idle > IDLE:
                print("STOPPED: no command for a long time. Nothing saved.")
                self.panel.result = {"cancelled": True}
                return self.panel.done.set()
            for f in sorted(glob.glob(os.path.join(self.folder, "cmd_*.json"))):
                c = json.load(open(f, encoding="utf-8"))
                os.remove(f)
                out = None
                try:
                    if "js" in c:
                        out = await self.js(c["js"])
                    if "click" in c:
                        await self.js(CATCH)
                        await self.click(*c["click"])
                    for i in c.get("send", []):
                        await self.send(i)
                    await asyncio.sleep(c.get("wait", 0))
                    if "shot" in c:
                        await self.shoot(c["shot"])
                    if "finish" in c:
                        out = await self.finish(c["finish"])
                    if "cancel" in c:
                        self.panel.result = {"cancelled": True}
                        self.panel.done.set()
                except Exception as x:
                    out = f"ERROR {type(x).__name__}: {x}"
                with open(f.replace("cmd_", "tmp_"), "w", encoding="utf-8") as h:
                    json.dump(out, h, ensure_ascii=False)
                os.replace(f.replace("cmd_", "tmp_"), f.replace("cmd_", "out_"))
                idle = time.time()
            await asyncio.sleep(0.3)

    async def finish(self, c):
        """c: consent, login (guest or old), title and share as page expressions."""
        v = {"consent": c["consent"], "login": c["login"], "title": (await self.js(c["title"]) or "").strip(),
             "conversationurl": await self.js("location.origin+location.pathname"), "shareurl": (await self.js(c.get("share", "window.__c")) or "").strip()}
        if v["shareurl"] and not (v["shareurl"].startswith("https://") and R.own_host(v["shareurl"], self.first) and " " not in v["shareurl"]):
            raise RuntimeError("the copied text is not a share link")
        if c["login"] != "guest":
            k, x = old_login(self.svc)
            v[k or "useremail"] = x
        self.panel.result = v
        self.panel.clicked.set()
        self.panel.done.set()
        return {"filled": {k: bool(x) for k, x in v.items()}, "same account": self.same_account, "blocked by the browser": self.blocked}


class AutoTab(Auto, O.TabRecorder):
    pass


class AutoPrivate(Auto, O.PrivateTab):
    pass


async def after():
    """Closes the Opera that this script started and opens it again without the recording settings."""
    if not O.Browser.url:
        return
    try:
        async with websockets.connect(O.Browser.url, max_size=None) as c:
            await c.send(json.dumps({"id": 1, "method": "Browser.close"}))
            await asyncio.sleep(3)
    except (OSError, websockets.WebSocketException):
        pass
    for _ in range(30):
        if not O.opera_count():
            subprocess.Popen([O.OPERA], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return print("Opera restarted normally")
        await asyncio.sleep(1)
    print("Opera is still closing; the person should reopen it")


def note():
    r, s = Auto.last_chat, O.TabRecorder.last
    where = "a private window of Opera (no cookies, no login)" if r.private else "one window of the user's own Opera (existing profile and login)"
    checked = ", ".join(sorted(R.CHECKED))
    stuck = s and s is not r and s.last_title.lower().startswith("just a moment")
    return (f"repeat recording in {where}; prompts and share link entered by a script (record_auto.py), not by hand; "
            f"country checked with {checked}; requests blocked by the browser: {sum(r.blocked.values())}" + ("" if r.private else f"; same account as the first test: {r.same_account}")
            + ("; I2 IS NOT USABLE: it stopped at the security check" if stuck else ""))


async def main(folder):
    """Waits for Opera to close, then for start_SERVICE.guest or start_SERVICE.login files; the file 'quit' ends it."""
    print("WAITING for Opera to be closed")
    end, quiet = time.time() + IDLE, 0
    while quiet < 3:
        if time.time() > end:
            return print("STOPPED: Opera was not closed. Nothing recorded.")
        quiet = 0 if O.opera_count() else quiet + 1
        await asyncio.sleep(1)
    print("OPERA CLOSED")
    Auto.folder, end = folder, time.time() + IDLE
    try:
        while time.time() < end and not os.path.exists(os.path.join(folder, "quit")):
            for f in glob.glob(os.path.join(folder, "start_*")):
                os.remove(f)
                svc, how = os.path.basename(f)[6:].split(".")
                Auto.svc, Auto.panel = svc, AutoPanel()
                R.CHECKED.clear()
                try:
                    await R.chat_job(Auto.panel, svc, rec=AutoPrivate if how == "guest" else AutoTab, share_rec=O.PrivateTab, note=note)
                except Exception as x:
                    print(f"ERROR {type(x).__name__}: {x if isinstance(x, RuntimeError) else ''} at line {x.__traceback__.tb_lineno}")
                print("END", svc)
                end = time.time() + IDLE
            await asyncio.sleep(0.5)
    finally:
        await after()


if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True)
    os.makedirs(sys.argv[1], exist_ok=True)
    asyncio.run(main(sys.argv[1]))
