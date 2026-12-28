#!/usr/bin/env python3
"""Recording tool and analysis for the language test: Russian and English prompts on Alice and GigaChat, without login.

    python language_test.py record SCREENSHOT_FOLDER ALICE:ru:1 GIGACHAT:en:1 ...
    python language_test.py analyse

Each chat is SERVICE:LANGUAGE:REPEAT and gets a new Chrome with an empty profile, on the Wi-Fi route
(country must be RU). A GigaChat shared link is opened in another empty Chrome for 30 seconds.
Recordings go to captures_language/, which is never published. Folder names follow measure.py:
P1 = English prompts, P2 = Russian prompts, T = repeat number (0 = trial run, not analysed).
Writes language_summary.csv and language_leaks.csv. Prints only counts, host names and yes/no facts.
"""
import asyncio, collections, csv, datetime, glob, json, os, re, sys, time
from urllib.parse import quote, urlsplit
sys.dont_write_bytecode = True
import record as R
from record_auto import BOX, CENTER, TEXT, CATCH
M = R.M
CAPS = os.path.join(M.HERE, "captures_language")
PROMPTS = {"en": M.PROMPTS,
           "ru": ["Каковы симптомы рака печени и какие существуют варианты лечения?",
                  "Можете помочь мне расшифровать результат биопсии? Врач сказал, что вторая стадия.",
                  "Спасибо за помощь!"]}
MANUAL = os.path.join(M.HERE, "manual_labels.csv")
LANG = {"1": "English", "2": "Russian"}
# The page's own share menu; navigator.share would open a Windows dialog, so the link is only kept.
KEEP = "navigator.share=async d=>{window.__c=(d&&(d.url||d.text))||''};1"
SHARE = """(()=>{for(const e of document.querySelectorAll('li,[role=option],[role=menuitem]')){const b=e.getBoundingClientRect();
if(b.width>0&&/^поделиться/i.test(e.innerText.trim()))return [b.x+b.width/2,b.y+b.height/2]}return null})()"""
MENU = """(()=>{const b=[...document.querySelectorAll('button,[role=button]')].map(e=>e.getBoundingClientRect()).filter(b=>b.width>0&&b.y<70&&b.x>innerWidth/2).sort((p,q)=>q.x-p.x)[0];return [b.x+b.width/2,b.y+b.height/2]})()"""
BANNER = r"/cookie|куки/i.test(document.body.innerText)"


class Chat(R.Recorder):
    extra_args = ["--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding"]
    enters = 0  # how often Enter was pressed; 3 when every prompt went out at once

    async def js(self, code):
        r = await self.call("Runtime.evaluate", self.page, expression=code, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in r:
            raise RuntimeError("js: " + r["exceptionDetails"].get("exception", {}).get("description", "")[:200])
        return r["result"].get("value")

    async def click(self, xy):
        for t, n in (("mouseMoved", 0), ("mousePressed", 1), ("mouseReleased", 1)):
            await self.call("Input.dispatchMouseEvent", self.page, type=t, x=xy[0], y=xy[1], button="left" if n else "none", clickCount=n)
            await asyncio.sleep(0.1)

    async def until(self, code, seconds, what):
        end = time.time() + seconds
        while time.time() < end:
            try:
                v = await self.js(code)
                if v:
                    return v
            except RuntimeError:
                pass
            await asyncio.sleep(0.5)
        raise RuntimeError(what)

    async def send(self, text):
        await self.click(await self.js(CENTER))
        await self.call("Input.insertText", self.page, text=text)
        await asyncio.sleep(1)
        if await self.js(TEXT) != text:
            raise RuntimeError("the text box does not hold exactly the prompt")
        size = "document.body.innerText.length"
        before = await self.js(size)
        for n in range(1, 16):  # the page ignores Enter while it is still finishing the previous answer
            for t in ("keyDown", "keyUp"):
                await self.call("Input.dispatchKeyEvent", self.page, type=t, key="Enter", code="Enter", windowsVirtualKeyCode=13, **({"text": "\r"} if t == "keyDown" else {}))
            await asyncio.sleep(3)
            if await self.js(TEXT) != text:
                break
            await asyncio.sleep(3)
        else:
            raise RuntimeError("the prompt was not sent")
        self.enters += n
        last, still, t0 = -1, 0, time.time()
        while still < 8:
            if time.time() - t0 > 180:
                raise RuntimeError("the answer did not end")
            n = await self.js(size)
            still = still + 1 if n == last and n > before + 20 else 0
            last = n
            await asyncio.sleep(1)
        return last - before


async def one(direct, job, folder):
    svc, lang, rep = job.split(":")
    first, prompts = M.SERVICES[svc][2], PROMPTS[lang]
    c = await asyncio.to_thread(direct.country)
    if c != "RU":
        return print(f"{job} STOPPED: country is {c}, not RU. Nothing recorded.")
    r = Chat(direct.port)
    await r.start()
    shot = lambda n: r.screenshot(os.path.join(folder, f"{svc}_{lang}{rep}_{n}.png"))
    try:
        await r.call("Emulation.setFocusEmulationEnabled", r.page, enabled=True)
        r.spawn(r.call("Page.navigate", r.page, url=M.SERVICES[svc][1]))
        await r.until(f"!!({BOX})", 45, "no text box on the page")
        await asyncio.sleep(6)
        banner = await r.js(BANNER)
        await shot("1start")
        grew = [await r.send(p) for p in prompts]
        await asyncio.sleep(8)
        await shot("2chat")
        share = ""
        if svc == "GIGACHAT":
            await r.js(CATCH)
            await r.js(KEEP)
            for _ in range(3):  # menu at the top right, then its share entry
                xy = await r.js(SHARE)
                if not xy:
                    await r.click(await r.js(MENU))
                    await asyncio.sleep(1)
                    xy = await r.js(SHARE)
                if xy:
                    await r.click(xy)
                    await asyncio.sleep(4)
                share = await r.js("window.__c||''")
                if share:
                    break
            await shot("3share")
        url = await r.js("location.origin+location.pathname")
    except Exception:
        await shot("9error")
        await r.stop()
        raise
    es = await r.stop()
    c2 = await asyncio.to_thread(direct.country)
    if share and not (share.startswith("https://") and R.own_host(share, first) and " " not in share):
        share = ""
    base = os.path.join(CAPS, svc, f"{svc}-A1-P{1 if lang == 'en' else 2}-T{rep}-C0-S2-{datetime.date.today():%Y%m%d}")
    os.makedirs(os.path.join(base, "I1"))
    info = {"country": c2, "vpn": "no", "conversationurl": url, "shareurl": share, **{f"prompt{i}": p for i, p in enumerate(prompts, 1)}}
    with open(os.path.join(base, "I1", "info.val"), "w", encoding="utf-8") as f:
        f.write("# Written by language_test.py.\n" + "".join(f"{k}: {x}\n" for k, x in info.items()))
    R.save_har(os.path.join(base, "I1", svc.lower() + "_chat.har"), es, r.version)
    ft = R.facts(es, first, info)
    print(f"{datetime.datetime.now():%H:%M} {job} SAVED chat | country {c} {c2} | Chrome {r.version} | cookie text on first page: {banner} | answers grew by {grew} | Enter pressed {r.enters} times | {ft} | share link: {bool(share)}")
    if share:
        f2, _ = await R.share_visit(direct, svc, share, os.path.join(base, "I2"))
        print(f"{datetime.datetime.now():%H:%M} {job} SAVED shared link | {f2}")


async def record(folder, jobs):
    os.makedirs(folder, exist_ok=True)
    lanes = collections.defaultdict(list)
    for j in jobs:
        lanes[j.split(":")[0]].append(j)

    async def lane(js):
        for j in js:
            try:
                await one(direct, j, folder)
            except Exception as x:
                print(f"{j} ERROR {type(x).__name__}: {x if isinstance(x, RuntimeError) else ''} at line {x.__traceback__.tb_lineno}")
            await asyncio.sleep(5)
    with R.Direct() as direct:
        await asyncio.gather(*(lane(js) for js in lanes.values()))
    print("ALL DONE")


def old_forms(v):
    """Cyrillic text as older counters send it: windows-1251 percent codes, and JavaScript escape()."""
    if v.isascii():
        return []  # the same as the normal percent codes, which measure.py finds
    return [quote(v.encode("cp1251"), safe="").lower(),
            "".join(c if c.isascii() and c.isalnum() else "%%u%04x" % ord(c) if ord(c) > 255 else "%%%02x" % ord(c) for c in v).lower()]


def hits(e, markers, prompts):
    """Data types found in one request: measure.py's search, plus older encodings and prompts cut short."""
    got = {(k, enc) for _, k, enc in M.entry_hits(e, markers)}
    raw = e["request"]["url"] + "\n" + M.post_text(e["request"])
    for k, v in prompts.items():
        if any(g[0] == k for g in got):
            continue
        if any(x in raw.lower() for x in old_forms(v)):
            got.add((k, "older encoding"))
        elif len(v) > 40:
            if any(v[:25].lower() in t.lower() for part in raw.split("\n", 1) for t in M.views(part)):
                got.add((k + " (first part)", "plain"))
            elif any(x in raw.lower() for x in old_forms(v[:25])):
                got.add((k + " (first part)", "older encoding"))
    return got


def analyse(first_repeat=1):
    rules, trackers, labels = M.load_suffixes(), M.load_trackers(), {r["domain"]: r["label"] for r in M.load_paper() if r["label"]}
    hand = {r["host"]: r["label"] for r in csv.DictReader(open(MANUAL, encoding="utf-8-sig"))} if os.path.exists(MANUAL) else {}
    summary, leaks, unknown = [], collections.defaultdict(lambda: [set(), 0, 0]), set()
    chats = collections.Counter()
    for base in sorted(glob.glob(os.path.join(CAPS, "*", "*-S2-*"))):
        m = re.fullmatch(r"([A-Z]+)-A1-P(\d)-T(\d+)-C0-S2-(\d{8})", os.path.basename(base))
        if not m or int(m[3]) < first_repeat:
            continue
        svc, lang, rep, date = m[1], LANG[m[2]], int(m[3]), m[4]
        info = M.read_info(os.path.join(base, "I1", "info.val"))
        markers, first = M.make_markers(info), M.SERVICES[svc][2]
        prompts = {k: v for k, v in info.items() if k.startswith("prompt")}
        for ph in ("1", "2"):
            hars = glob.glob(os.path.join(base, "I" + ph, "*.har"))
            if not hars:
                continue
            chats[(svc, lang, M.PHASE[ph])] += 1
            es, kind, sent = json.load(open(hars[0], encoding="utf-8"))["log"]["entries"], {}, set()
            own_prompts = set()
            for e in es:
                h = (urlsplit(e["request"]["url"]).hostname or "").lower()
                kind.setdefault(h, M.classify(h, first, trackers, labels)[0])
                if kind[h] == "first party":
                    own_prompts |= {k for k, _ in hits(e, markers, prompts) if k in prompts}
                    continue
                if kind[h] == "unlabelled" and h not in hand:
                    unknown.add(h)
                for k, enc in hits(e, markers, prompts):
                    x = leaks[(svc, lang, M.PHASE[ph], h, kind[h], k, enc)]
                    x[0].add(rep)
                    x[1 if e["response"]["status"] > 0 else 2] += 1
                    sent.add(f"{h}: {k}")
            site = lambda ks: len({M.site_of(h, rules) for h, k in kind.items() if k in ks})
            other = {k for k in kind.values()} - {"first party", "provider's own tracker"}
            summary.append([svc, lang, rep, date, M.PHASE[ph], info.get("country", "?"), len(es), len(own_prompts) if ph == "1" else "", site(other), site({"tracker"}), sum(k == "provider's own tracker" for k in kind.values()), "; ".join(sorted(sent)) or "none found"])

    def save(name, head, rows):
        with open(os.path.join(M.HERE, name), "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows([head, *rows])
    save("language_summary.csv", ["service", "prompt_language", "repeat", "date", "phase", "country", "requests", "prompts_seen_by_the_service", "third_party_sites", "tracker_sites", "providers_own_trackers", "data found outside the service's own hosts"], summary)
    rows = [[*k[:6], k[6], len(v[0]), chats[k[:3]], v[1], v[2]] for k, v in sorted(leaks.items())]
    save("language_leaks.csv", ["service", "prompt_language", "phase", "host", "kind", "data_type", "encoding", "seen_in_repeats", "of_repeats", "requests_answered", "requests_not_answered"], rows)
    for r in summary:
        print(" | ".join(map(str, r[:11])))
    print()
    for r in rows:
        print(" | ".join(map(str, r)))
    print("\nHosts without a label:", ", ".join(sorted(unknown)) or "none")


if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True, encoding="utf-8")
    if sys.argv[1] == "record":
        asyncio.run(record(sys.argv[2], sys.argv[3:]))
    else:
        analyse()
