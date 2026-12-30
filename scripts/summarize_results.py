#!/usr/bin/env python3
"""Tổng hợp simulations/results_beb10_4/*.sca thành ba tệp CSV dùng cho báo cáo.

Chạy từ thư mục gốc dự án:  python scripts/summarize_results.py
Ghi : figures/beb10_4_summary.csv, figures/beb10_4_stability.csv, figures/beb10_4_theory.csv
Dừng và báo lỗi nếu thiếu tệp, trùng tệp hoặc gói đến của ba giao thức không giống nhau.
"""
import csv
import glob
import os
import re
import statistics as st
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

SRC = os.path.join("simulations", "results_beb10_4")
KEYS = ("throughputS", "collisionRate", "meanSuccessDelayMs", "totalRetransmissions", "packetLossRate", "measuredG",
        "jainFairness", "totalAttempts", "totalSuccess", "totalCollisions", "totalGeneratedFrames",
        "totalMeasuredSuccess", "totalQueueDrops", "totalMaxRetryDrops", "hostSuccessMin", "hostSuccessMax")
EXPECT = {"PureAloha_Main": 24, "SlottedAloha_Main": 24, "CsmaCd_Main": 24, "PureAloha_CompareN": 96,
          "SlottedAloha_CompareN": 96, "CsmaCd_CompareN": 96, "CsmaCd_CompareA": 96, "CsmaCd_CompareBEB": 96,
          "CsmaCd_TheoryRefA": 6, "CsmaCd_Stability": 6}
SCALAR = re.compile(r"^scalar \S+\.bus (\S+) (\S+)", re.M)


def read(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    d = {k: float(v) for k, v in SCALAR.findall(text)}
    name = os.path.basename(path)[:-4]
    d["config"], d["seed"] = name.split("-")[0], int(re.search(r"r(\d+)$", name)[1])
    cap = re.search(r"-B=(\d+)", name)
    d["bebCap"] = int(cap[1]) if cap else (4 if "Aloha" in name else 10)
    d["retxShare"] = d["totalRetransmissions"] / d["totalAttempts"] if d["totalAttempts"] else 0.0
    return d


def main():
    paths = [p for p in glob.glob(os.path.join(SRC, "*.sca")) if "_Demo" not in p]
    with ProcessPoolExecutor(6) as ex:
        runs = list(ex.map(read, paths, chunksize=100))
    groups = defaultdict(list)
    for d in runs:
        groups[d["config"], int(d["numHosts"]), round(d["normalizedA"], 4), d["bebCap"], d["targetG"],
               round(d["measureDuration"])].append(d)
    for cfg, n in EXPECT.items():
        got = [v for k, v in groups.items() if k[0] == cfg]
        if len(got) != n or any(sorted(d["seed"] for d in v) != list(range(10)) for v in got):
            sys.exit(f"Thiếu hoặc thừa số liệu: {cfg} có {len(got)}/{n} bộ tham số")
    if len(runs) != 10 * sum(EXPECT.values()):
        sys.exit("Có cấu hình lạ trong thư mục kết quả")
    arrivals = defaultdict(set)
    for d in runs:
        if d["config"] != "CsmaCd_TheoryRefA" and d["config"] != "CsmaCd_Stability":
            arrivals[d["numHosts"], d["targetG"], d["seed"]].add(d["totalGeneratedFrames"])
    if any(len(v) != 1 for v in arrivals.values()):
        sys.exit("Số gói đến không giống nhau giữa các kịch bản cùng N, G và seed")

    keys = KEYS + ("retxShare",)
    rows = []
    for (cfg, n, a, cap, g, dur), v in sorted(groups.items()):
        r = {"config": cfg, "numHosts": n, "normalizedA": a, "bebCap": cap, "targetG": g, "window_s": dur, "repeats": len(v)}
        for k in keys:
            x = [d[k] for d in v]
            if k == "meanSuccessDelayMs":   # -1 nghĩa là lượt chạy không có khung thành công nào
                x = [t for t in x if t >= 0]
            r[k + "_mean"] = st.mean(x) if x else ""
            r[k + "_std"] = st.stdev(x) if len(x) > 1 else ("" if not x else 0.0)
        r["totalSuccess_all"] = sum(d["totalMeasuredSuccess"] for d in v)
        rows.append(r)

    def write(name, sel):
        with open(os.path.join("figures", name), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(sel)
        print(name, len(sel), "bộ tham số")

    write("beb10_4_summary.csv", [r for r in rows if r["config"] not in ("CsmaCd_TheoryRefA", "CsmaCd_Stability")])
    write("beb10_4_stability.csv", [r for r in rows if r["config"] == "CsmaCd_Stability"])
    write("beb10_4_theory.csv", [r for r in rows if r["config"] == "CsmaCd_TheoryRefA"])
    print(len(runs), "lượt chạy, đủ 10 seed cho mọi bộ tham số; gói đến giống nhau ở mọi kịch bản cùng N, G, seed")


if __name__ == "__main__":
    main()
