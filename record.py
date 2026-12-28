#!/usr/bin/env python3
"""Records one chatbot visit; the person does the chatting, this tool does the recording.

    python record.py chat SERVICE [--account guest|free]     chat (I1), then the shared link (I2)
    python record.py share FOLDER_NAME                       only the shared link of an existing I1

- Opens a normal, visible Chrome with a new empty profile (deleted afterwards).
- Sends only that Chrome over the Wi-Fi adapter (direct_proxy.py), so a VPN can stay on for other apps.
  It refuses to record unless the country is RU, and checks again at the end.
- Reads the network traffic from Chrome's DevTools protocol, from before the first page is opened,
  and saves it as a HAR without cookies, authorisation headers, passwords or response bodies.
- It never types, clicks, logs in or solves a captcha.
Prints only counts and yes/no answers, never chat text, links or e-mail. measure.py is not changed.
"""
import argparse, asyncio, base64, csv, datetime, json, os, queue, re, shutil, subprocess, sys, tempfile, threading, time, urllib.request
from urllib.parse import urlsplit
import websockets
sys.dont_write_bytecode = True
import measure as M

HERE = M.HERE
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
DROP = {"cookie", "set-cookie", "authorization", "proxy-authorization"}
PW = [(re.compile(r'("(?:password|passwd|pwd)"\s*:\s*")(?:[^"\\]|\\.)*', re.I | re.S), r"\1[removed]"),
      (re.compile(r'(\\"(?:password|passwd|pwd)\\"\s*:\s*\\").*?(?<!\\)(?=\\")', re.I | re.S), r"\1[removed]"),
      (re.compile(r'(name="(?:password|passwd|pwd)"\r?\n\r?\n)[^\r\n]*', re.I), r"\1[removed]"),
      (re.compile(r"((?:^|&)(?:password|passwd|pwd)=)[^&]*", re.I), r"\1[removed]")]


CHECKED = set()  # which services confirmed the country


def own_host(url, first):
    return any(h in first for h in M.parents(urlsplit(url).hostname or ""))


class Direct:
    """The local pass-through proxy, bound to the Wi-Fi adapter."""
    def __enter__(self):
        ps = "(Get-NetIPAddress -InterfaceAlias 'Wi-Fi' -AddressFamily IPv4).IPAddress"
        ip = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout.strip()
        if not ip:
            sys.exit("Wi-Fi is not connected.")
        self.port = 18099
        self.p = subprocess.Popen([sys.executable, os.path.join(HERE, "direct_proxy.py"), ip, str(self.port)])
        time.sleep(1)
        return self

    def country(self):
        """ipinfo.io; if it does not answer, Cloudflare's trace page, which reports the country in the same way."""
        for url, rx in (("https://ipinfo.io/country", r"\s*([A-Z]{2})\s*"), ("https://www.cloudflare.com/cdn-cgi/trace", r".*^loc=([A-Z]{2})$.*")):
            for _ in range(2):
                r = subprocess.run(["curl.exe", "-s", "--max-time", "6", "-x", f"http://127.0.0.1:{self.port}", url], capture_output=True, text=True)
                m = re.fullmatch(rx, r.stdout, re.S | re.M)
                if m:
                    CHECKED.add(urlsplit(url).hostname)
                    return m.group(1)
        return "?"

    def __exit__(self, *_):
        self.p.terminate()


class Recorder:
    """A fresh Chrome whose traffic is recorded from before the first page opens."""
    extra_args = []

    def __init__(self, port, headless=False):
        self.port, self.headless = port, headless
        self.byid, self.extra, self.resp, self.order, self.ws = {}, {}, {}, [], {}
        self.targets, self.waiting, self.n, self.tasks = {}, {}, 0, set()

    async def start(self):
        self.prof = tempfile.mkdtemp(prefix="study_chrome_")
        # Chrome's page translation sends the page text to Google; that is the browser, not the website.
        os.makedirs(os.path.join(self.prof, "Default"))
        with open(os.path.join(self.prof, "Default", "Preferences"), "w") as f:
            json.dump({"translate": {"enabled": False}}, f)
        args = [CHROME, f"--user-data-dir={self.prof}", "--remote-debugging-port=0", "--no-first-run", "--no-default-browser-check", "--disable-features=Translate",
                f"--proxy-server=http://127.0.0.1:{self.port}", "--disable-quic", "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
                *(["--headless=new"] if self.headless else ["--window-position=0,0", "--window-size=1150,900"]), *self.extra_args, "about:blank"]
        self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        f = os.path.join(self.prof, "DevToolsActivePort")
        for _ in range(100):
            if os.path.exists(f) and len(open(f).read().split()) == 2:
                break
            await asyncio.sleep(0.2)
        port, path = open(f).read().split()
        self.sock = await websockets.connect(f"ws://127.0.0.1:{port}{path}", max_size=None, ping_interval=None)
        self.reader = asyncio.create_task(self.read())
        self.version = (await self.call("Browser.getVersion"))["product"].split("/")[-1]
        await self.call("Target.setAutoAttach", autoAttach=True, waitForDebuggerOnStart=True, flatten=True)
        for _ in range(50):
            pages = [s for s, t in self.targets.items() if t["type"] == "page" and t.get("ready")]
            if pages:
                self.page = pages[0]
                return
            await asyncio.sleep(0.1)
        raise RuntimeError("Chrome page did not open")

    async def call(self, method, session=None, **params):
        self.n += 1
        fut = asyncio.get_running_loop().create_future()
        self.waiting[self.n] = fut
        await self.sock.send(json.dumps({"id": self.n, "method": method, "params": params, **({"sessionId": session} if session else {})}))
        return await asyncio.wait_for(fut, 20)

    def spawn(self, co):
        t = asyncio.create_task(co)
        self.tasks.add(t)
        t.add_done_callback(lambda t: (self.tasks.discard(t), t.cancelled() or t.exception()))

    async def read(self):
        try:
            async for raw in self.sock:
                m = json.loads(raw)
                if "id" in m:
                    fut = self.waiting.pop(m["id"], None)
                    if fut and not fut.done():
                        fut.set_exception(RuntimeError(m["error"]["message"])) if "error" in m else fut.set_result(m["result"])
                else:
                    self.event(m["method"], m["params"], m.get("sessionId"))
        except websockets.ConnectionClosed:
            pass

    async def attach(self, sid, info, waiting):
        dup = any(t["targetId"] == info["targetId"] for t in self.targets.values())
        self.targets[sid] = info
        # Sent together, in this order: a paused service worker answers only after it is resumed.
        todo = []
        if not dup:
            todo += [self.call("Network.enable", sid, maxPostDataSize=50_000_000), self.call("Network.setCacheDisabled", sid, cacheDisabled=True)]
            if info["type"] in ("page", "iframe"):
                todo.append(self.call("Target.setAutoAttach", sid, autoAttach=True, waitForDebuggerOnStart=True, flatten=True))
        if waiting:
            todo.append(self.call("Runtime.runIfWaitingForDebugger", sid))
        await asyncio.gather(*todo, return_exceptions=True)
        info["ready"] = True

    async def late_body(self, e, sid, rid):
        e["postData"] = (await self.call("Network.getRequestPostData", sid, requestId=rid))["postData"].encode()

    def event(self, name, p, sid):
        if name == "Target.attachedToTarget":
            self.spawn(self.attach(p["sessionId"], p["targetInfo"], p["waitingForDebugger"]))
        elif name == "Network.requestWillBeSent":
            rid, r = p["requestId"], p["request"]
            hops = self.byid.setdefault(rid, [])
            if hops and "redirectResponse" in p:
                self.resp[id(hops[-1])] = p["redirectResponse"]
            elif hops:
                return
            url = r["url"] + r.get("urlFragment", "")
            e = {"url": url, "method": r["method"], "headers": r["headers"], "wall": p["wallTime"], "type": p.get("type", "Other").lower(), "rid": rid, "hop": len(hops), "postData": None}
            parts = [base64.b64decode(x["bytes"]) for x in r.get("postDataEntries", []) if "bytes" in x]
            if parts:
                e["postData"] = b"".join(parts)
            elif "postData" in r:
                e["postData"] = r["postData"].encode()
            elif r.get("hasPostData"):
                self.spawn(self.late_body(e, sid, rid))
            hops.append(e)
            self.order.append(e)
        elif name == "Network.requestWillBeSentExtraInfo":
            self.extra.setdefault(p["requestId"], []).append(p["headers"])
        elif name == "Network.responseReceived":
            for e in self.byid.get(p["requestId"], [])[-1:]:
                self.resp[id(e)] = p["response"]
        elif name == "Network.webSocketCreated":
            e = {"url": p["url"], "method": "GET", "headers": {}, "wall": time.time(), "type": "websocket", "rid": p["requestId"], "hop": 0, "postData": None, "frames": []}
            self.ws[p["requestId"]] = e
            self.order.append(e)
        elif name == "Network.webSocketWillSendHandshakeRequest" and p["requestId"] in self.ws:
            self.ws[p["requestId"]].update(headers=p["request"]["headers"], wall=p["wallTime"])
        elif name in ("Network.webSocketFrameSent", "Network.webSocketFrameReceived") and p["requestId"] in self.ws:
            sent = name.endswith("Sent")  # received text is not kept
            self.ws[p["requestId"]]["frames"].append({"type": "send" if sent else "receive", "opcode": p["response"]["opcode"], "data": p["response"]["payloadData"] if sent else ""})

    async def tabs(self):
        return [t for t in (await self.call("Target.getTargets"))["targetInfos"] if t["type"] == "page"]

    async def screenshot(self, path):
        d = await self.call("Page.captureScreenshot", self.page, format="png")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "wb").write(base64.b64decode(d["data"]))

    def entries(self):
        out = []
        for e in list(self.order):
            if urlsplit(e["url"]).scheme not in ("http", "https", "ws", "wss"):
                continue
            ex = self.extra.get(e["rid"], [])
            head = {**{k.lower(): v for k, v in e["headers"].items()}, **({k.lower(): v for k, v in ex[e["hop"]].items()} if e["hop"] < len(ex) else {})}
            req = {"method": e["method"], "url": e["url"], "httpVersion": "", "headers": [{"name": k, "value": v} for k, v in head.items() if k not in DROP], "queryString": [], "cookies": [], "headersSize": -1, "bodySize": len(e["postData"] or b"")}
            if e["postData"]:
                pd = {"mimeType": head.get("content-type", "")}
                try:
                    pd["text"] = e["postData"].decode("utf-8")
                    for rx, to in PW:
                        pd["text"] = rx.sub(to, pd["text"])
                except UnicodeDecodeError:
                    pd.update(text=base64.b64encode(e["postData"]).decode(), encoding="base64")
                req["postData"] = pd
            r = self.resp.get(id(e), {})
            res = {"status": r.get("status", 0), "statusText": r.get("statusText", ""), "httpVersion": r.get("protocol", ""), "headers": [{"name": k, "value": v} for k, v in r.get("headers", {}).items() if k.lower() not in DROP],
                   "cookies": [], "content": {"size": 0, "mimeType": r.get("mimeType", "")}, "redirectURL": "", "headersSize": -1, "bodySize": -1}
            t = datetime.datetime.fromtimestamp(e["wall"], datetime.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
            out.append({"startedDateTime": t, "time": 0, "request": req, "response": res, "cache": {}, "timings": {"send": 0, "wait": 0, "receive": 0}, "_resourceType": e["type"], **({"_webSocketMessages": e["frames"]} if "frames" in e else {})})
        return sorted(out, key=lambda x: x["startedDateTime"])

    async def stop(self):
        if self.tasks:
            await asyncio.wait(list(self.tasks), timeout=5)
        out = self.entries()
        try:
            await self.call("Browser.close")
        except Exception:
            self.proc.terminate()
        self.reader.cancel()
        await asyncio.sleep(1.5)
        shutil.rmtree(self.prof, ignore_errors=True)
        return out


def facts(entries, first, info):
    """Yes/no facts, safe to print."""
    fp = [e for e in entries if own_host(e["request"]["url"], first)]
    mk = M.make_markers({k: v for k, v in info.items() if k.startswith("prompt")})
    got = {h[1] for e in fp for h in M.entry_hits(e, mk)}
    return {"requests": len(entries), "first_page": any(e["_resourceType"] == "document" for e in fp[:20]), "prompts_seen": sorted(got)}


def save_har(path, entries, version):
    if os.path.exists(path):
        raise FileExistsError(path)
    with open(path + ".part", "w", encoding="utf-8") as f:
        json.dump({"log": {"version": "1.2", "creator": {"name": "record.py (Chrome DevTools protocol)", "version": version}, "pages": [], "entries": entries}}, f, ensure_ascii=False)
    os.replace(path + ".part", path)


def log_row(**k):
    p = os.path.join(HERE, "run_log.csv")
    cols = "date,time,service,consent,account,account_new_or_old,banner_seen,share_link_available,chrome_version,problems".split(",")
    text = open(p, encoding="utf-8-sig").read()
    with open(p, "a", encoding="utf-8", newline="") as f:
        if text and not text.endswith("\n"):
            f.write("\r\n")
        now = datetime.datetime.now()
        csv.writer(f).writerow([{"date": now.strftime("%Y-%m-%d"), "time": now.strftime("%H:%M"), **k}.get(c, "") for c in cols])


async def share_visit(direct, svc, url, folder, say=lambda t: None, click=None, headless=False, rec=None):
    """Opens the shared link in a new empty Chrome, waits 30 seconds, saves I2."""
    r = (rec or Recorder)(direct.port, headless)
    await r.start()
    if r.page:
        r.spawn(r.call("Page.navigate", r.page, url=url))
    end = time.time() + 30
    while time.time() < end or (click and not click.is_set()):
        say(max(0, int(end - time.time())))
        await asyncio.sleep(1)
    es = await r.stop()
    os.makedirs(folder, exist_ok=True)
    save_har(os.path.join(folder, svc.lower() + "_share.har"), es, r.version)
    return facts(es, M.SERVICES[svc][2], {}), r.version


# ---------- the window with instructions ----------
class Panel:
    def __init__(self, svc, account):
        import tkinter as tk
        self.tk, self.svc, self.account = tk, svc, account
        self.q, self.done, self.shot, self.clicked = queue.Queue(), threading.Event(), threading.Event(), threading.Event()
        self.result = {}
        w = self.w = tk.Tk()
        w.title(f"{svc} - recording")
        w.attributes("-topmost", True)
        w.geometry(f"400x{min(860, w.winfo_screenheight() - 90)}+{max(0, w.winfo_screenwidth() - 420)}+5")
        self.body = tk.Frame(w, padx=12, pady=8)
        self.body.pack(fill="both", expand=True)
        self.status = tk.Label(self.body, text="Tayyari ho rahi hai...", fg="#0a5", font=("Segoe UI", 10, "bold"), wraplength=370, justify="left")
        self.status.pack(anchor="w")
        self.form = tk.Frame(self.body)
        self.form.pack(fill="both", expand=True)
        self.build()
        w.protocol("WM_DELETE_WINDOW", self.cancel)
        w.after(200, self.poll)

    def label(self, text, bold=False):
        self.tk.Label(self.form, text=text, wraplength=370, justify="left", font=("Segoe UI", 9, "bold" if bold else "normal")).pack(anchor="w", pady=(3, 0))

    def entry(self, key, var):
        self.tk.Entry(self.form, textvariable=var, font=("Segoe UI", 10)).pack(fill="x")
        self.vars[key] = var

    def build(self):
        tk = self.tk
        self.vars, self.banner = {}, tk.StringVar(value="")
        self.label("1. Cookie banner aaya?", True)
        f = tk.Frame(self.form); f.pack(anchor="w")
        for t, v in (("Nahi aaya", "nobanner"), ("Accept dabaya", "accept"), ("Reject dabaya", "reject")):
            tk.Radiobutton(f, text=t, value=v, variable=self.banner).pack(side="left")
        tk.Button(self.form, text="Banner ki photo lo (button dabane se pehle)", command=self.shot.set).pack(anchor="w")
        self.label("2. Login: " + ("email se karein, Google se nahi." if self.account == "free" else "na karein. Sirf tab karein jab baghair login chat na chale."), True)
        self.login = tk.StringVar(value="")
        f = tk.Frame(self.form); f.pack(anchor="w")
        for t, v in (("Login nahi kiya", "guest"), ("Purana account", "old"), ("Naya account", "new")):
            tk.Radiobutton(f, text=t, value=v, variable=self.login).pack(side="left")
        self.label("Page translate na karein. Russian: \u041d\u043e\u0432\u044b\u0439 \u0447\u0430\u0442 = New chat, \u041f\u043e\u0434\u0435\u043b\u0438\u0442\u044c\u0441\u044f = Share, \u0412\u043e\u0439\u0442\u0438 = Login, \u041f\u0440\u0438\u043d\u044f\u0442\u044c = Accept, \u041e\u0442\u043a\u043b\u043e\u043d\u0438\u0442\u044c = Reject")
        self.label("3. Nayi chat mein teeno prompts bhejein. Har dafa poore jawab ka intezar karein:", True)
        for i, p in enumerate(M.PROMPTS, 1):
            tk.Button(self.form, text=f"Prompt {i} copy karo", command=lambda p=p: (self.w.clipboard_clear(), self.w.clipboard_append(p))).pack(anchor="w", pady=1)
        self.label("4. Chat ka title (jaisa side mein likha hai):", True)
        self.entry("title", tk.StringVar())
        self.label("5. Chat ka address (khud bhar jata hai):", True)
        self.entry("conversationurl", tk.StringVar())
        self.label("6. Share link bana kar yahan paste karein. Na ho to khali chhor dein:", True)
        self.entry("shareurl", tk.StringVar())
        self.label("7. Login kiya ho to email ya phone (sirf aap ke computer par rahega):", True)
        self.entry("login_id", tk.StringVar())
        self.btn = tk.Button(self.form, text="CHAT KHATAM, SAVE KARO", bg="#0a5", fg="white", font=("Segoe UI", 11, "bold"), command=self.finish, state="disabled")
        self.btn.pack(fill="x", pady=12)
        self.auto_url = ""

    def finish(self):
        from tkinter import messagebox
        v = {k: x.get().strip() for k, x in self.vars.items()}
        if not self.banner.get():
            return messagebox.showwarning("Ruk jayein", "Pehle batayein ke cookie banner aaya ya nahi (number 1).", parent=self.w)
        if not self.login.get():
            return messagebox.showwarning("Ruk jayein", "Pehle batayein ke login kiya ya nahi (number 2).", parent=self.w)
        who = v.pop("login_id")
        if self.login.get() != "guest":
            v["useremail" if "@" in who or not who else "userphone"] = who
        share = v.get("shareurl", "")
        if share and not (share.startswith("https://") and own_host(share, M.SERVICES[self.svc][2])):
            return messagebox.showwarning("Ruk jayein", "Share link sahi nahi lagta. Dobara copy karein ya khali chhor dein.", parent=self.w)
        miss = [t for k, t in (("title", "title"), ("conversationurl", "chat ka address"), ("shareurl", "share link"), ("useremail", "login wala email ya phone")) if k in v and not v[k]]
        seen = getattr(self, "seen", [])
        miss += [f"{i}. prompt (recording mein nahi mila)" for i in (1, 2, 3) if f"prompt{i}" not in seen]
        if miss and not messagebox.askyesno("Yeh cheezein khali hain", "Yeh nahi mili:\n- " + "\n- ".join(miss) + "\n\nKya phir bhi save karna hai?", parent=self.w):
            return
        self.result = {"consent": self.banner.get(), "login": self.login.get(), **v}
        self.btn.config(state="disabled")
        self.done.set()

    def cancel(self):
        from tkinter import messagebox
        if not self.done.is_set() and not messagebox.askyesno("Band karein?", "Recording abhi save NAHI hui. Band karne se sab zaya ho jayega.\n\nKya waqai band karna hai?", default="no", icon="warning", parent=self.w):
            return
        if self.done.is_set():
            return messagebox.showinfo("Ruk jayein", "Save ho raha hai. Window khud band ho jayegi.", parent=self.w)
        self.result = {"cancelled": True}
        self.done.set()
        self.clicked.set()
        self.w.destroy()

    def share_mode(self, consent):
        for c in self.form.winfo_children():
            c.destroy()
        self.label("Ab shared link nayi window mein khul raha hai.", True)
        if consent == "nobanner":
            self.label("Aap kuch na karein. 30 second baad khud save ho jayega.")
            self.clicked.set()
        else:
            self.label(f"Agar cookie banner aaye to {consent.upper()} dabayein. Login na karein. Phir yeh button dabayein:")
            self.tk.Button(self.form, text="BANNER WALA KAAM HO GAYA", bg="#0a5", fg="white", font=("Segoe UI", 11, "bold"), command=self.clicked.set).pack(fill="x", pady=12)

    def poll(self):
        while not self.q.empty():
            k, v = self.q.get()
            if k == "status":
                self.status.config(text=v)
            elif k == "ready":
                self.btn.config(state="normal")
            elif k == "seen":
                self.seen = v
            elif k == "url" and "conversationurl" in self.vars and self.vars["conversationurl"].get() == self.auto_url:
                self.auto_url = v
                self.vars["conversationurl"].set(v)
            elif k == "share":
                self.share_mode(v)
            elif k == "end":
                return self.w.destroy()
        self.w.after(200, self.poll)


async def chat_job(panel, svc, rec=None, share_rec=None, note=None, after=None):
    say = lambda t: panel.q.put(("status", t))
    first = M.SERVICES[svc][2]
    prompts = {f"prompt{i}": p for i, p in enumerate(M.PROMPTS, 1)}
    with Direct() as direct:
        try:
            c = await asyncio.to_thread(direct.country)
            if c != "RU":
                print(f"STOPPED: country is {c}, not RU. Nothing recorded.")
                return
            r = (rec or Recorder)(direct.port)
            await r.start()
            r.spawn(r.call("Page.navigate", r.page, url=M.SERVICES[svc][1]))
            panel.q.put(("ready", 1))
            mk, seen, pos = M.make_markers(prompts), set(), 0
            while not panel.done.is_set():
                if r.proc.poll() is not None or r.reader.done():
                    print("STOPPED: Chrome was closed before saving. Nothing saved.")
                    return
                if panel.shot.is_set():
                    panel.shot.clear()
                    await r.screenshot(os.path.join(HERE, "banners", f"{svc.lower()}_{datetime.date.today():%Y%m%d}.png"))
                tabs = await r.tabs()
                mine = [t for t in tabs if own_host(t["url"], first)]
                if mine:
                    panel.q.put(("url", mine[0]["url"]))
                es = r.order[pos:max(pos, len(r.order) - 3)]
                pos += len(es)
                for e in es:
                    if own_host(e["url"], first) and e["postData"]:
                        seen |= {h[0] for h in M.find(e["postData"].decode("utf-8", "replace"), mk)}
                for e in list(r.ws.values()):
                    if own_host(e["url"], first):
                        for m in e["frames"]:
                            if m["type"] == "send" and not m.get("ok"):
                                m["ok"] = True
                                seen |= {h[0] for h in M.find(m["data"], mk)}
                panel.q.put(("seen", sorted(seen)))
                say(f"Recording chal rahi hai (RU). Requests: {len(r.order)}. Prompts mile: {len(seen)}/3")
                await asyncio.sleep(1)
            v = panel.result
            if v.get("cancelled"):
                await r.stop()
                print("STOPPED: the window was closed. Nothing saved.")
                return
            say("Save ho raha hai...")
            es = await r.stop()
            c2 = await asyncio.to_thread(direct.country)
            stamp = datetime.date.today().strftime("%Y%m%d")
            account = "guest" if v["login"] == "guest" else "free"
            age = "not applicable" if account == "guest" else v["login"]
            name = f"{svc}-A{M.ACCOUNT[account]}-P1-T1-C{M.CONSENT[v['consent']]}-S2-{stamp}"
            base = os.path.join(M.CAPS, svc, name)
            if os.path.exists(base):
                base += "-extra-" + datetime.datetime.now().strftime("%H%M")
            for p in ("I1", "I2"):
                os.makedirs(os.path.join(base, p))
            info = {"country": c2, "vpn": "no", **{k: v.get(k, "") for k in ("title", "conversationurl", "shareurl", "useremail", "userphone") if k in v}, **prompts}
            with open(os.path.join(base, "I1", "info.val"), "w", encoding="utf-8") as f:
                f.write("# Written by record.py. vpn: this Chrome used the Wi-Fi route directly, not the VPN.\n" + "".join(f"{k}: {x}\n" for k, x in info.items()))
            save_har(os.path.join(base, "I1", svc.lower() + "_chat.har"), es, r.version)
            ft = facts(es, first, info)
            translated = any(urlsplit(e["request"]["url"]).hostname == "translate-pa.googleapis.com" for e in es)
            print("WARNING: page translation was used\n" if translated else "", end="")
            print("SAVED I1", os.path.basename(base), "| country start/end:", c, c2, "|", ft, "| empty fields:", [k for k, x in info.items() if not x])
            notes = [f"recorded with record.py; country {c} at start and {c2} at end; first page {'present' if ft['first_page'] else 'MISSING'}"]
            if v.get("shareurl"):
                panel.q.put(("share", v["consent"]))
                f2, _ = await share_visit(direct, svc, v["shareurl"], os.path.join(base, "I2"), lambda s: say(f"Shared link record ho raha hai... {s} second"), panel.clicked, rec=share_rec)
                print("SAVED I2 |", f2)
                notes.append("I2 shared link recorded right after")
            notes += [note()] if note else []
            log_row(service=svc.lower(), consent=v["consent"], account=account, account_new_or_old=age, banner_seen="no" if v["consent"] == "nobanner" else "yes",
                    share_link_available="yes" if v.get("shareurl") else "no", chrome_version=r.version, problems="; ".join(notes))
        finally:
            if after:
                await after()


def cmd_chat(a):
    panel = Panel(a.service, a.account)

    def run():
        try:
            asyncio.run(chat_job(panel, a.service))
        except Exception as x:
            print(f"ERROR {type(x).__name__} at line {x.__traceback__.tb_lineno}")
        panel.q.put(("end", 1))
    t = threading.Thread(target=run)
    t.start()
    panel.w.mainloop()
    t.join(20)


def cmd_share(a):
    svc = a.folder.split("-")[0]
    base = os.path.join(M.CAPS, svc, a.folder)
    url = M.read_info(os.path.join(base, "I1", "info.val")).get("shareurl", "")
    if not url:
        sys.exit("No share link in I1/info.val")
    with Direct() as d:
        c = d.country()
        if c != "RU":
            sys.exit(f"STOPPED: country is {c}, not RU. Nothing recorded.")
        f, ver = asyncio.run(share_visit(d, svc, url, os.path.join(base, "I2")))
        print("SAVED I2 | country start/end:", c, d.country(), "| Chrome", ver, "|", f)


if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(required=True)
    x = sp.add_parser("chat"); x.add_argument("service", type=str.upper, choices=sorted(M.SERVICES)); x.add_argument("--account", choices=list(M.ACCOUNT), default="free"); x.set_defaults(fn=cmd_chat)
    x = sp.add_parser("share"); x.add_argument("folder"); x.set_defaults(fn=cmd_share)
    a = p.parse_args()
    a.fn(a)
