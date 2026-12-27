#!/usr/bin/env python3
"""Writes answered.csv: for each request that carried chat or user data, did the other side answer?

    python answers.py

A browser can send a request to a host that never replies, for example because the network blocks it.
measure.py counts such requests too, so this table separates the two cases. The last rows per recording
(data_type "any request") list hosts that answered nothing at all. Prints and writes no values or links.
"""
import collections, csv, glob, json, os, sys
from urllib.parse import urlsplit
sys.dont_write_bytecode = True
import measure as M

third = {(r["service"], r["host"]) for r in csv.DictReader(open(os.path.join(M.HERE, "results", "third_parties.csv"), encoding="utf-8-sig"))}
rows = []
for base in sorted(glob.glob(os.path.join(M.CAPS, "*", "*"))):
    name = os.path.basename(base)
    if not M.NAME_RE.fullmatch(name):
        continue
    svc, acc, date = name.split("-")[0], M.ACCOUNT_NAME[name.split("-")[1][1]], name.split("-")[-1]
    markers = M.make_markers(M.read_info(os.path.join(base, "I1", "info.val")))
    for ph, text in (("I1", "Chat"), ("I2", "Shared link opened")):
        n = collections.defaultdict(lambda: [0, 0])
        for har in glob.glob(os.path.join(base, ph, "*.har")):
            for e in json.load(open(har, encoding="utf-8-sig"))["log"]["entries"]:
                h = urlsplit(e["request"]["url"]).hostname
                if (svc, h) not in third:
                    continue
                ok = e["response"]["status"] > 0
                n[(h, "any request")][ok] += 1
                for t in {x[1] for x in M.entry_hits(e, markers)}:
                    n[(h, t)][ok] += 1
        for (h, t), (no, yes) in sorted(n.items(), key=lambda x: (x[0][1] == "any request", x[0])):
            if t != "any request" or not yes:
                rows.append([svc, acc, text, date, h, t, yes, no])
with open(os.path.join(M.HERE, "answered.csv"), "w", encoding="utf-8-sig", newline="") as f:
    csv.writer(f).writerows([["service", "account", "phase", "date", "host", "data_type", "requests_answered", "requests_not_answered"], *rows])
print(len(rows), "rows in answered.csv")
