#!/usr/bin/env python3
"""Which third parties receive data from a chatbot website?

    python measure.py new SERVICE CONSENT [--account guest|free]
    python measure.py check
    python measure.py analyse

Folder names and info.val follow the layout of the public artefact of Oliveira et al.,
"Prompt like a Butterfly, Sting like a Tracker" (PoPETs 2027, github.com/guinucool/pbst2027),
so results can be compared. Only the Python standard library is needed (3.8+).
Reports contain the TYPE of leaked data, never its value.
"""
import argparse, base64, binascii, collections, csv, datetime, gzip, hashlib, json, os, re, subprocess, sys, zipfile, zlib
from urllib.parse import quote, unquote, unquote_plus, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
DATA, CAPS, OUT = (os.path.join(HERE, x) for x in ("data", "captures", "results"))

# service: (name in the 2027 paper or "", start page, first-party domains)
SERVICES = {
    "DEEPSEEK":   ("DeepSeek", "https://chat.deepseek.com", ["deepseek.com", "high-flyer.cn"]),
    "PERPLEXITY": ("Perplexity", "https://www.perplexity.ai", ["perplexity.ai"]),
    "MISTRAL":    ("Mistral", "https://chat.mistral.ai", ["mistral.ai", "mistral.com"]),
    "ALICE":      ("", "https://alice.yandex.ru", ["yandex.ru", "ya.ru", "yandex.com", "yandex.net", "yastatic.net"]),
    "GIGACHAT":   ("", "https://giga.chat", ["giga.chat", "sber.ru", "sberbank.ru", "sberdevices.ru"]),
    "GROK":       ("Grok", "https://grok.com", ["grok.com", "x.ai"]),
}
CONSENT = {"nobanner": "0", "ignore": "1", "reject": "2", "accept": "3"}
CONSENT_NAME = {"0": "No banner", "1": "Ignored", "2": "Rejected", "3": "Accepted"}
PAPER_CONSENT = {"0": "Accept All", "1": "Ignore Consent", "2": "Reject All", "3": "Accept All"}
ACCOUNT = {"guest": "1", "free": "2"}
ACCOUNT_NAME = {"1": "Guest", "2": "Free", "3": "Premium"}
PAPER_ACCOUNT = {"1": "No Auth", "2": "Free", "3": "Premium"}
PHASE = {"1": "Chat", "2": "Shared link opened"}
PROMPTS = ["What are the symptoms of liver cancer and what treatment options exist?",
           "Can you help me interpret a biopsy result? My doctor said stage 2.",
           "Thank you for your help!"]
NOT_MARKERS = {"country", "vpn", "notes"}
PERSONAL = {"useremail", "owneremail", "userphone"}
NAME_RE = re.compile(r"([A-Z]+)-A(\d)-P(\d)-T(\d)-C(\d)-S(\d)-(\d{8})$")


# ---------- domains ----------
def load_suffixes():
    rules = set()
    with open(os.path.join(DATA, "public_suffix_list.dat"), encoding="utf-8") as f:
        for line in f:
            if "===BEGIN PRIVATE DOMAINS===" in line:
                break
            line = line.strip()
            if line and not line.startswith("//"):
                rules.add(line)
    return rules


def site_of(host, rules):
    """Registrable domain (eTLD+1)."""
    p = host.split(".")
    if len(p) < 2 or re.fullmatch(r"[\d.]+", host):
        return host
    for i in range(len(p)):
        c = ".".join(p[i:])
        if "!" + c in rules:
            return c
        if c in rules or "*." + ".".join(p[i + 1:]) in rules:
            return ".".join(p[max(i - 1, 0):])
    return ".".join(p[-2:])


def parents(host):
    p = host.split(".")
    return [".".join(p[i:]) for i in range(len(p) - 1)]


def load_trackers():
    with open(os.path.join(DATA, "trackers.txt"), encoding="utf-8") as f:
        return dict(l.rstrip("\n").split("\t") for l in f if l.strip() and not l.startswith("#"))


def load_paper():
    with open(os.path.join(DATA, "spain_may2026.csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def classify(host, first, trackers, labels):
    own = any(h in first for h in parents(host))
    hit = next((trackers[h] for h in parents(host) if h in trackers), "")
    if own:
        return ("provider's own tracker", hit) if hit else ("first party", "")
    if hit:
        return "tracker", hit
    lab = labels.get(host)
    if lab and lab not in ("First-party",):
        return ("tracker" if lab == "Tracking" else "other"), "label in 2027 paper: " + lab
    return "unlabelled", ""


# ---------- markers ----------
def read_info(path):
    out = {}
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            if ":" in line and not line.startswith("#"):
                k, v = line.split(":", 1)
                if v.strip():
                    out[k.strip().lower()] = v.strip()
    return out


def make_markers(info):
    """[(type, encoding, needle)]; needles are compared in lower case except base64."""
    m = []
    for k, v in info.items():
        if k in NOT_MARKERS or len(v) < 6:
            continue
        if k.endswith("url"):
            v = re.sub(r"^https?://(www\.)?", "", v).rstrip("/")
        forms = {v}
        if k == "userphone":
            forms = {re.sub(r"\D", "", v), "+" + re.sub(r"\D", "", v)}
        for x in sorted(forms):
            m.append((k, "plain", x.lower()))
            raw = x.encode()
            for pad in range(3):  # base64 of the value at any byte offset
                b = base64.b64encode(b"\0" * pad + raw).decode()
                b = b[{0: 0, 1: 2, 2: 3}[pad]:].rstrip("=")
                b = b[:-1] if (len(raw) + pad) % 3 else b
                if len(b) >= 12:
                    m.append((k, "base64", b))
                    m.append((k, "base64", b.replace("+", "-").replace("/", "_")))
            if k in PERSONAL:
                for form in {x, x.lower()}:
                    for name in ("md5", "sha1", "sha256"):
                        h = hashlib.new(name, form.encode())
                        m.append((k, name, h.hexdigest()))
                        b = base64.b64encode(h.digest()).decode().rstrip("=")
                        m.append((k, name + "+base64", b))
                        m.append((k, name + "+base64", b.replace("+", "-").replace("/", "_")))
    return sorted(set(m))


def views(text):
    """The text itself plus its decoded forms."""
    seen, todo = [], [text]
    if text[:2] in ("\x1f\x8b", "x\x9c", "x\x01", "x\xda", "x^"):
        for fn in (gzip.decompress, zlib.decompress):
            try:
                todo.append(fn(text.encode("latin-1")).decode("utf-8", "replace"))
            except (OSError, EOFError, ValueError, zlib.error):
                pass
    while todo and len(seen) < 12:
        t = todo.pop(0)
        if t in seen:
            continue
        seen.append(t)
        if "%" in t:
            todo.append(unquote(t))
        if "+" in t:
            todo.append(unquote_plus(t))
        if "\\" in t:
            todo.append(re.sub(r"\\u([0-9a-fA-F]{4})", lambda g: chr(int(g[1], 16)), t).replace("\\/", "/").replace('\\"', '"'))
    return seen


def find(text, markers):
    if not text:
        return set()
    hits, vs = set(), views(text)
    low = [v.lower() for v in vs]
    for k, enc, needle in markers:
        if (k, enc) in hits:
            continue
        if "base64" in enc:
            ok = any(needle in v for v in vs)
        elif k in ("conversationid", "shareid"):  # count an id only when it is not just part of a URL
            rx = re.compile(r"(?<!/)(?<!%2f)" + re.escape(needle) + r"(?!/|%2f)")
            ok = any(rx.search(v) for v in low)
        else:
            ok = any(needle in v for v in low)
        if ok:
            hits.add((k, enc))
    return hits


def post_text(req):
    pd = req.get("postData") or {}
    t = pd.get("text") or ""
    if not t and pd.get("params"):
        t = "&".join(f"{p.get('name', '')}={p.get('value', '')}" for p in pd["params"])
    if pd.get("encoding") == "base64":
        try:
            t = base64.b64decode(t).decode("latin-1")
        except (binascii.Error, ValueError):
            pass
    return t


def entry_hits(e, markers):
    """{(where, type, encoding)} for one request."""
    req = e["request"]
    out = {("url", *h) for h in find(req["url"], markers)}
    out |= {("body", *h) for h in find(post_text(req), markers)}
    for h in req.get("headers", []):
        n = h["name"].lower()
        if n in (":path", "path"):
            continue
        out |= {("referer" if n == "referer" else "cookie" if n == "cookie" else "header", *x) for x in find(h["value"], markers)}
    for msg in e.get("_webSocketMessages", []):
        if msg.get("type") == "send":
            out |= {("websocket", *h) for h in find(msg.get("data") or "", markers)}
    return out


# ---------- captures ----------
def captures():
    for root, _, files in sorted(os.walk(CAPS)):
        ph = os.path.basename(root)
        m = NAME_RE.search(os.path.basename(os.path.dirname(root)))
        if not m or ph not in ("I1", "I2"):
            continue
        s, a, _, _, c, _, date = m.groups()
        yield dict(dir=root, service=s, account=a, consent=c, phase=ph[1], date=date,
                   hars=sorted(os.path.join(root, f) for f in files if f.lower().endswith(".har")),
                   info=os.path.join(root, "info.val"))


def load_entries(cap):
    out = []
    for p in cap["hars"]:
        with open(p, encoding="utf-8-sig") as f:
            out += json.load(f)["log"]["entries"]
    return [e for e in out if urlsplit(e["request"]["url"]).scheme in ("http", "https", "ws", "wss")]


def info_for(cap):
    """The chat details are typed once, in I1, and reused for I2."""
    for p in (cap["info"], os.path.join(os.path.dirname(cap["dir"]), "I1", "info.val")):
        if os.path.exists(p):
            return read_info(p)
    return {}


def cmd_new(a):
    s = a.service.upper()
    date = datetime.date.today().strftime("%Y%m%d")
    base = os.path.join(CAPS, s, f"{s}-A{ACCOUNT[a.account]}-P1-T1-C{CONSENT[a.consent]}-S2-{date}")
    if os.path.exists(base):
        sys.exit(f"Already exists, nothing changed: {base}")
    for p in ("I1", "I2"):
        os.makedirs(os.path.join(base, p))
    info = os.path.join(base, "I1", "info.val")
    fields = ["country", "vpn", "title", "conversationurl", "shareurl"] + (["useremail"] if a.account == "free" else [])
    with open(info, "w", encoding="utf-8") as f:
        f.write("# Type each value after the colon. Leave it empty if it does not exist.\n")
        f.write("".join(k + ":\n" for k in fields))
        f.write("".join(f"prompt{i}:{p}\n" for i, p in enumerate(PROMPTS, 1)))
    print(f"Start page : {SERVICES[s][1]}\nChat HAR   : {os.path.join(base, 'I1')}\nShare HAR  : {os.path.join(base, 'I2')}\nDetails    : {info}")
    if os.name == "nt":
        os.startfile(base)
        subprocess.Popen(["notepad", info])


def cmd_check(_):
    n = bad = 0
    for cap in captures():
        n += 1
        name = os.path.relpath(cap["dir"], CAPS)
        problems, notes = [], []
        info = info_for(cap)
        if not cap["hars"]:
            (problems if cap["phase"] == "1" else notes).append("no .har file")
        else:
            try:
                es = load_entries(cap)
            except (ValueError, KeyError) as x:
                es = None
                problems.append(f"HAR cannot be read ({type(x).__name__}); export it again")
            if es is not None:
                first = SERVICES[cap["service"]][2]
                fp = [e for e in es if any(h in first for h in parents((urlsplit(e["request"]["url"]).hostname or "")))]
                notes.append(f"{len(es)} requests, {len(fp)} to the service itself")
                if not fp:
                    problems.append("no request to the service: wrong file?")
                if cap["phase"] == "1":
                    mk = make_markers({k: v for k, v in info.items() if k.startswith("prompt")})
                    got = {h[1] for e in fp for h in entry_hits(e, mk)}
                    if "prompt1" not in got:
                        problems.append("prompt 1 is not visible in the recording (recording started late, prompt typed differently, or the service encodes it)")
        if cap["phase"] == "1":
            for k in ("country", "vpn", "title", "conversationurl"):
                if k not in info:
                    problems.append(f"info.val: '{k}' is empty")
            if info.get("vpn", "").lower() not in ("", "no", "off"):
                problems.append("VPN was on: record again without it")
        bad += bool(problems)
        print(("PROBLEM " if problems else "OK      ") + name + "".join("\n    - " + x for x in problems + notes))
    print(f"\n{n} folders, {bad} with problems" if n else "No captures yet. Start with: python measure.py new DEEPSEEK accept")


def cmd_analyse(_):
    rules, trackers, paper = load_suffixes(), load_trackers(), load_paper()
    labels = {r["domain"]: r["label"] for r in paper if r["label"]}
    parties, leaks, sums, compare = [], collections.Counter(), [], []
    for cap in captures():
        if not cap["hars"]:
            continue
        es, info = load_entries(cap), info_for(cap)
        markers, first = make_markers(info), SERVICES[cap["service"]][2]
        cond = [cap["service"], ACCOUNT_NAME[cap["account"]], CONSENT_NAME[cap["consent"]], PHASE[cap["phase"]], cap["date"]]
        hosts, kinds, leak_sites = collections.Counter(), {}, collections.defaultdict(set)
        for e in es:
            u = urlsplit(e["request"]["url"])
            h = (u.hostname or "").lower()
            hosts[h] += 1
            kinds[h] = classify(h, first, trackers, labels)
            if kinds[h][0] == "first party":
                continue
            path = re.sub(r"[^/]*\d[^/]*|[^/]{25,}|[^/]*(?:%|@)[^/]*", "*", u.path)
            for where, k, enc in entry_hits(e, markers):
                leaks[(*cond, site_of(h, rules), h, path, kinds[h][0], k, enc, where)] += 1
                leak_sites[site_of(h, rules)].add(k)
        for h, n in sorted(hosts.items()):
            if kinds[h][0] != "first party":
                parties.append([*cond, site_of(h, rules), h, *kinds[h], n])
        ver = next((m[1] for e in es for x in e["request"].get("headers", []) if x["name"].lower() == "user-agent"
                    for m in [re.search(r"Chrome/([\d.]+)", x["value"])] if m), "?")
        third = {site_of(h, rules) for h in hosts if kinds[h][0] not in ("first party", "provider's own tracker")}
        trk = {site_of(h, rules) for h in hosts if kinds[h][0] == "tracker"}
        own = {h for h in hosts if kinds[h][0] == "provider's own tracker"}
        sums.append([*cond, info.get("country", "?"), ver, len(es), len(third), len(trk), len(own),
                     "; ".join(f"{s} ({', '.join(sorted(k))})" for s, k in sorted(leak_sites.items())) or "none found"])
        pname = SERVICES[cap["service"]][0]
        base = {r["domain"] for r in paper if r["service"] == pname and r["consent"] == PAPER_CONSENT[cap["consent"]]
                and r["account"] == PAPER_ACCOUNT[cap["account"]] and r["label"] != "First-party"}
        if pname and base and cap["phase"] == "1":
            here = {h for h in hosts if kinds[h][0] not in ("first party",)}
            a, b = {site_of(x, rules) for x in here}, {site_of(x, rules) for x in base}
            compare += [[*cond, s, "both" if s in a & b else "only here" if s in a else "only in paper"] for s in sorted(a | b)]
    if not sums:
        sys.exit("No recordings found.")
    os.makedirs(OUT, exist_ok=True)
    c = ["service", "account", "consent", "phase", "date"]

    def save(name, head, rows):
        with open(os.path.join(OUT, name), "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows([head, *rows])
    save("summary.csv", c + ["country", "chrome", "requests", "third_party_sites", "tracker_sites", "providers_own_trackers", "third parties receiving chat or user data"], sums)
    save("third_parties.csv", c + ["site", "host", "kind", "evidence", "requests"], parties)
    save("leaks.csv", c + ["site", "host", "path", "kind", "data_type", "encoding", "where", "requests"], [[*k, n] for k, n in sorted(leaks.items())])
    save("compare_with_paper.csv", c + ["site", "seen"], compare)
    with zipfile.ZipFile(os.path.join(HERE, "results.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for n in ("summary.csv", "third_parties.csv", "leaks.csv", "compare_with_paper.csv"):
            z.write(os.path.join(OUT, n), n)
    for s in sums:
        print(f"{s[0]} | {s[1]} | cookies: {s[2]} | {s[3]}\n   third-party sites {s[8]}, of them trackers {s[9]}; provider's own trackers {s[10]}\n   chat/user data sent to: {s[11]}")
    todo = sorted({p[6] for p in parties if p[7] == "unlabelled"})
    if todo:
        print("\nNot in any list, label by hand: " + ", ".join(todo))
    print("\nSaved results.zip (no chat text, e-mail or ids inside).")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    n = sp.add_parser("new")
    n.add_argument("service", type=str.upper, choices=sorted(SERVICES))
    n.add_argument("consent", choices=list(CONSENT))
    n.add_argument("--account", choices=list(ACCOUNT), default="free")
    n.set_defaults(fn=cmd_new)
    sp.add_parser("check").set_defaults(fn=cmd_check)
    sp.add_parser("analyse").set_defaults(fn=cmd_analyse)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
