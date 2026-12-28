#!/usr/bin/env python3
"""Writes all_tests/: every request of every recording, without private content.

    python export_tests.py

For each recording it keeps the time, method, host, kind of host, resource type, reply status and the
types of data found. It leaves out links, paths, cookies, headers, request bodies and page text, because
these can contain account data. DATA.md explains the columns.
"""
import collections, concurrent.futures, csv, datetime, glob, json, os, re, shutil, sys
from urllib.parse import urlsplit
sys.dont_write_bytecode = True
import language_test as L
M = L.M
OUT = os.path.join(M.HERE, "all_tests")
NAMES = {"prompt1": "prompt 1", "prompt2": "prompt 2", "prompt3": "prompt 3", "title": "chat title", "conversationurl": "chat link", 
         "shareurl": "shared link", "useremail": "e-mail", "userphone": "phone"}


# Folder names say when a recording was made; round 2 of DeepSeek was made on the same day as round 1 of the others.
ROUND2_EARLY = "DEEPSEEK-A2-P1-T1-C0-S2-20261226"
# Named as guest recordings at first, but made with a login (see run_log.csv).
LOGGED_IN = {"ALICE-A1-P1-T1-C0-S2-20261224-incomplete", "GIGACHAT-A1-P1-T1-C0-S2-20261226-translated"}


def describe(folder, name):
    """(part of the study, service, account, prompt language, date, note) from the folder name."""
    svc, acc, lang, rep, date, rest = re.match(r"([A-Z]+)-A(\d)-P(\d)-T(\d+)-C\d-S\d-(\d{8})(.*)$", name).groups()
    if rest:
        part, note = "not used", rest.strip("-")
    elif folder == "captures_language":
        part, note = ("language test", f"chat {int(rep)} of 3") if int(rep) else ("not used", "trial run")
    else:
        part, note = "round 2" if date >= "20261227" or name == ROUND2_EARLY else "round 1", ""
    return part, svc, "Free" if name in LOGGED_IN else M.ACCOUNT_NAME[acc], L.LANG[lang], date, note


def one(base):
    """Writes the tables of one recording and returns its rows for recordings.csv."""
    rules, trackers, labels = M.load_suffixes(), M.load_trackers(), {r["domain"]: r["label"] for r in M.load_paper() if r["label"]}
    name, folder = os.path.basename(base), os.path.basename(os.path.dirname(os.path.dirname(base)))
    part, svc, account, lang, date, note = describe(folder, name)
    info_path = os.path.join(base, "I1", "info.val")
    info = M.read_info(info_path) if os.path.exists(info_path) else {}
    markers, prompts, rows = M.make_markers(info), {k: v for k, v in info.items() if k.startswith("prompt")}, []
    when = lambda e: datetime.datetime.fromisoformat(e["startedDateTime"].replace("Z", "+00:00"))
    for ph in ("1", "2"):
        es = []
        for har in sorted(glob.glob(os.path.join(base, "I" + ph, "*.har"))):
            es += json.load(open(har, encoding="utf-8-sig"))["log"]["entries"]
        es = sorted((e for e in es if urlsplit(e["request"]["url"]).scheme in ("http", "https", "ws", "wss")), key=lambda e: e["startedDateTime"])
        if not es:
            continue
        start, out, outside, trk, sent = when(es[0]), [], set(), set(), collections.defaultdict(lambda: collections.defaultdict(bool))
        for e in es:
            h = (urlsplit(e["request"]["url"]).hostname or "").lower()
            kind, status = M.classify(h, M.SERVICES[svc][2], trackers, labels)[0], e["response"].get("status", 0)
            found = sorted({NAMES[k.replace(" (first part)", "")] for k, _ in L.hits(e, markers, prompts)})
            if kind not in ("first party", "provider's own tracker"):
                outside.add(M.site_of(h, rules))
                if kind == "tracker":
                    trk.add(M.site_of(h, rules))
            if kind != "first party":
                for f in found:
                    sent[f][h] |= status > 0
            out.append([round((when(e) - start).total_seconds(), 2), e["request"]["method"], h, kind, e.get("_resourceType", ""), status, "; ".join(found)])
        file = f"{svc.lower()}/{name}_{'chat' if ph == '1' else 'shared_link'}.csv"
        with open(os.path.join(OUT, file), "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows([["seconds", "method", "host", "kind", "resource_type", "reply_status", "data_found"], *out])
        text = "; ".join(f"{k}: {', '.join(h + ('' if ok else ' (no reply)') for h, ok in sorted(v.items()))}" for k, v in sorted(sent.items()))
        rows.append([part, svc, account, lang, date, M.PHASE[ph], note, len(es), len({r[2] for r in out}), len(outside), len(trk), text or "none found", file])
    return rows


def main():
    bases = [b for f in ("captures", "captures_language") for b in glob.glob(os.path.join(M.HERE, f, "*", "*"))]
    shutil.rmtree(OUT, ignore_errors=True)
    for b in bases:
        os.makedirs(os.path.join(OUT, os.path.basename(os.path.dirname(b)).lower()), exist_ok=True)
    with concurrent.futures.ProcessPoolExecutor(4) as pool:
        rows = [r for rs in pool.map(one, bases) for r in rs]
    order = ["round 1", "round 2", "language test", "not used"]
    rows.sort(key=lambda r: (order.index(r[0]), r[1], r[2], r[3], r[12]))
    with open(os.path.join(OUT, "recordings.csv"), "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([["part", "service", "account", "prompt_language", "date", "phase", "note", "requests", "hosts", "third_party_sites", "tracker_sites", "data found outside the service's own hosts", "file"], *rows])
    n = collections.Counter()
    for r in rows:
        n[r[0]] += r[7]
    print(len(rows), "files,", sum(n.values()), "requests:", dict(n))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
