#!/usr/bin/env python3
"""Parse OMNeT++ .sca files for Backoff-enabled Pure ALOHA, Slotted ALOHA & CSMA/CD."""

from collections import defaultdict
import csv
import glob
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np


RESULTS_DIR = os.path.join("simulations", "results")
FIGURES_DIR = "figures"
N_LIST = [5, 10, 20, 40, 80]
A_LIST = [0.01, 0.05, 0.15, 0.25, 0.40]


def parse_sca_file(path):
    """Extract configname, numHosts, and channel scalar values from an OMNeT++ .sca file."""
    configname = None
    num_hosts = None
    scalars = {}
    attr_re = re.compile(r"^attr\s+configname\s+(\S+)")
    nh_re = re.compile(r"^config\s+\*\.numHosts\s+(\d+)")
    scalar_re = re.compile(r"^scalar\s+\S+\.bus\s+(\S+)\s+([-+eE0-9.]+)")

    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if configname is None:
                m = attr_re.match(line)
                if m:
                    configname = m.group(1)
                    continue
            if num_hosts is None:
                m = nh_re.match(line)
                if m:
                    num_hosts = int(m.group(1))
                    continue
            m = scalar_re.match(line)
            if m:
                scalars[m.group(1)] = float(m.group(2))

    if configname is None or "throughputS" not in scalars or "measuredG" not in scalars:
        return None
    if "numHosts" not in scalars and num_hosts is not None:
        scalars["numHosts"] = float(num_hosts)
    return configname, scalars


def aggregate_runs(sca_files):
    """Group scalar runs by (config, numHosts, normalizedA, targetG) and compute mean/std."""
    grouped = defaultdict(list)
    for path in sca_files:
        parsed = parse_sca_file(path)
        if parsed is None:
            continue
        cfg, sc = parsed
        nh = int(round(sc.get("numHosts", 0)))
        a_val = round(sc.get("normalizedA", 0.0), 4)
        tg = round(sc.get("targetG", 0.0), 4)
        grouped[(cfg, nh, a_val, tg)].append(sc)

    rows = []
    for (cfg, nh, a_val, tg), items in sorted(grouped.items()):
        mg = np.array([x["measuredG"] for x in items], dtype=float)
        ts = np.array([x["throughputS"] for x in items], dtype=float)
        cr = np.array([x["collisionRate"] for x in items], dtype=float)
        ddof = 1 if len(items) > 1 else 0
        delays = [x["meanSuccessDelayMs"] for x in items if "meanSuccessDelayMs" in x and x["meanSuccessDelayMs"] > 0]
        retrans = [x["totalRetransmissions"] for x in items if "totalRetransmissions" in x]
        losses = [x["packetLossRate"] for x in items if "packetLossRate" in x]
        gen_cnt = [x["totalGeneratedFrames"] for x in items if "totalGeneratedFrames" in x]
        drop_cnt = [x["totalDroppedFrames"] for x in items if "totalDroppedFrames" in x]
        q_drop_rate = [x["queueDropRate"] for x in items if "queueDropRate" in x]
        mr_drop_rate = [x["maxRetryDropRate"] for x in items if "maxRetryDropRate" in x]
        rows.append({
            "config": cfg,
            "numHosts": nh,
            "normalizedA": a_val,
            "targetG": tg,
            "measuredG_mean": float(mg.mean()),
            "measuredG_std": float(mg.std(ddof=ddof)),
            "throughputS_mean": float(ts.mean()),
            "throughputS_std": float(ts.std(ddof=ddof)),
            "collisionRate_mean": float(cr.mean()),
            "meanSuccessDelayMs_mean": float(np.mean(delays)) if delays else float("nan"),
            "totalRetransmissions_mean": float(np.mean(retrans)) if retrans else float("nan"),
            "packetLossRate_mean": float(np.mean(losses)) if losses else float("nan"),
            "queueDropRate_mean": float(np.mean(q_drop_rate)) if q_drop_rate else float("nan"),
            "maxRetryDropRate_mean": float(np.mean(mr_drop_rate)) if mr_drop_rate else float("nan"),
            "totalGeneratedFrames_mean": float(np.mean(gen_cnt)) if gen_cnt else float("nan"),
            "totalDroppedFrames_mean": float(np.mean(drop_cnt)) if drop_cnt else float("nan"),
            "repeats": len(items),
        })
    return rows


def sort_by_targetG(pts):
    return sorted(pts, key=lambda r: r["targetG"])


def prepare_raw_SG(pts, order_by="measuredG", g_max=None):
    """Return raw (G_meas, S) points from summary_data.csv with no truncation or averaging."""
    if not pts:
        return np.array([]), np.array([])

    if order_by == "targetG":
        s_pts = sort_by_targetG(pts)
        gx = np.array([p["measuredG_mean"] for p in s_pts])
        sy = np.array([p["throughputS_mean"] for p in s_pts])
        return gx, sy

    s_pts = sorted(pts, key=lambda r: r["measuredG_mean"])
    selected = []
    for p in s_pts:
        g = p["measuredG_mean"]
        s = p["throughputS_mean"]
        if g_max is not None and g > g_max:
            selected.append((g, s))
            break
        selected.append((g, s))

    gx = np.array([x[0] for x in selected])
    sy = np.array([x[1] for x in selected])
    return gx, sy


def plot_S_vs_targetG(pure_pts, slotted_pts, csma_pts, title, out_path, legend_loc="center right", x_max=2.0):
    """Plot throughput S against input new-packet load targetG (widened x-scale up to x_max)."""
    fig, ax = plt.subplots(figsize=(8.6, 5.6), dpi=300)
    curves = {}
    for (name, (label, color, fmt, ms), pts) in zip(
        ("pure", "slotted", "csma"), PROTOCOL_STYLE, (pure_pts, slotted_pts, csma_pts)
    ):
        s_pts = sort_by_targetG(pts)
        gx = np.array([p["targetG"] for p in s_pts])
        sy = np.array([p["throughputS_mean"] for p in s_pts])
        ax.plot(gx, sy, fmt, color=color, linewidth=2.0, markersize=ms, label=label)
        curves[name] = (gx, sy)

    gp, sp = curves["pure"]
    gs, ss = curves["slotted"]
    gc, sc = curves["csma"]
    ip = int(np.argmax(sp))
    is_ = int(np.argmax(ss))
    vis_c = np.where(gc <= x_max)[0]
    ic = int(vis_c[np.argmax(sc[vis_c])]) if len(vis_c) > 0 else int(np.argmax(sc))

    ax.annotate(
        f"Pure Peak = {sp[ip]:.3f}\n(targetG = {gp[ip]:.3f})",
        xy=(gp[ip], sp[ip]),
        xytext=(gp[ip] + 0.25, sp[ip] + 0.03),
        fontsize=8.2, color="#1f77b4",
        arrowprops=dict(arrowstyle="->", color="#1f77b4", lw=0.95),
    )
    ax.annotate(
        f"Slotted Peak = {ss[is_]:.3f}\n(targetG = {gs[is_]:.3f})",
        xy=(gs[is_], ss[is_]),
        xytext=(gs[is_] + 0.30, ss[is_] + 0.025),
        fontsize=8.2, color="#c25900",
        arrowprops=dict(arrowstyle="->", color="#c25900", lw=0.95),
    )
    ax.annotate(
        f"CSMA/CD: S = {sc[ic]:.3f}\n(targetG = {gc[ic]:.2f})",
        xy=(gc[ic], sc[ic]),
        xytext=(max(0.2, gc[ic] - 0.55), sc[ic] + 0.055),
        fontsize=8.2, color="#a61c1c",
        arrowprops=dict(arrowstyle="->", color="#a61c1c", lw=0.95),
    )

    # Compute y headroom from visible values within [0, x_max] (including interpolation at x_max)
    vis_max_s = 0.0
    for gx, sy in curves.values():
        in_range = sy[gx <= x_max]
        if len(in_range) > 0:
            vis_max_s = max(vis_max_s, float(in_range.max()))
        if gx[0] <= x_max <= gx[-1]:
            vis_max_s = max(vis_max_s, float(np.interp(x_max, gx, sy)))

    ax.set_xlabel("Tải gói mới G (targetG)", fontsize=11)
    ax.set_ylabel("S (throughput per frame time)", fontsize=11)
    ax.set_title(title, fontsize=10.8)
    ax.set_xlim(0, x_max)
    ax.set_xticks(np.arange(0.0, x_max + 0.01, 0.25))
    ax.set_ylim(-0.02, max(0.84, vis_max_s + 0.14))
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc=legend_loc, frameon=True, fontsize=9.0)
    fig.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def filter_curve(rows, config, num_hosts=None):
    pts = [
        r for r in rows
        if r["config"] == config and (num_hosts is None or r["numHosts"] == num_hosts)
    ]
    pts.sort(key=lambda r: r["measuredG_mean"])
    return pts


def filter_curve_by_a(rows, config, a_val):
    pts = [
        r for r in rows
        if r["config"] == config and abs(r["normalizedA"] - a_val) < 1e-4
    ]
    pts.sort(key=lambda r: r["targetG"])
    return pts


def write_summary_csv(rows, out_path):
    fieldnames = [
        "config", "numHosts", "normalizedA", "targetG",
        "measuredG_mean", "measuredG_std",
        "throughputS_mean", "throughputS_std",
        "collisionRate_mean",
        "meanSuccessDelayMs_mean",
        "totalRetransmissions_mean",
        "packetLossRate_mean",
        "queueDropRate_mean",
        "maxRetryDropRate_mean",
        "totalGeneratedFrames_mean",
        "totalDroppedFrames_mean",
        "repeats",
    ]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def plot_compare_A_vs_targetG(csma_a, out_path):
    """Single-axes S vs. targetG chart comparing CSMA/CD across normalized propagation delay a."""
    fig, ax = plt.subplots(figsize=(8.6, 5.6), dpi=300)
    colors = {0.01: "#e67e22", 0.05: "#2ca02c", 0.15: "#1f77b4", 0.25: "#9467bd", 0.40: "#d62728"}
    markers = {0.01: "D", 0.05: "s", 0.15: "o", 0.25: "^", 0.40: "v"}

    max_s = 0.85
    for a in A_LIST:
        pts = sort_by_targetG(csma_a.get(a, []))
        if not pts:
            continue
        gx = np.array([p["targetG"] for p in pts])
        sy = np.array([p["throughputS_mean"] for p in pts])
        max_s = max(max_s, float(sy.max()))
        label = f"a = {a:.2f} (τ_max = {int(round(a * 1000))} µs, L = {int(round(a * 200))} km)"
        ax.plot(
            gx, sy,
            f"-{markers[a]}", color=colors[a], linewidth=2.0, markersize=4.9,
            label=label,
        )

    ax.set_xlabel("Tải gói mới G (targetG)", fontsize=11)
    ax.set_ylabel("S (throughput per frame time)", fontsize=11)
    ax.set_title(
        "CSMA/CD Linear Bus — Thông lượng S theo tải gói mới G khi thay đổi a\n(N = 80, FIFO = 10, JAM = 3.2 µs, IFG = 9.6 µs, BEB)",
        fontsize=10.4, fontweight="bold",
    )
    ax.set_xlim(0, 2.0)
    ax.set_xticks(np.arange(0.0, 2.01, 0.25))
    ax.set_ylim(-0.02, max(0.96, max_s + 0.10))
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="lower right", frameon=True, fontsize=8.8)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def plot_unified_3protocols(pure_pts, slotted_pts, csma_pts, title, out_path, xlim=(0, 6.6), ylim=(0, 0.86), legend_loc="upper right"):
    """Single-axes S vs. G chart showing 100% real table values for Pure ALOHA, Slotted ALOHA, and CSMA/CD."""
    fig, ax = plt.subplots(figsize=(8.6, 5.8), dpi=300)

    gp, sp = prepare_raw_SG(pure_pts, order_by="measuredG", g_max=xlim[1])
    gs, ss = prepare_raw_SG(slotted_pts, order_by="measuredG", g_max=xlim[1])
    gc, sc = prepare_raw_SG(csma_pts, order_by="targetG")

    curves_spec = [
        (gp, sp, "-o", "#1f77b4", 2.0, 4.6, "Pure ALOHA (ACK Timeout + BEB)"),
        (gs, ss, "-^", "#ff7f0e", 2.0, 5.0, "Slotted ALOHA (ACK Timeout + BEB)"),
        (gc, sc, "-s", "#d62728", 2.1, 4.8, "CSMA/CD Linear Bus (IEEE 802.3 BEB, IFG = 96 µs)"),
    ]
    for gx, sy, fmt, color, lw, ms, label in curves_spec:
        if len(gx) == 0:
            continue
        ax.plot(gx, sy, fmt, color=color, linewidth=lw, markersize=ms, label=label)

    ip = int(np.argmax(sp))
    is_ = int(np.argmax(ss))
    ic = int(np.argmax(sc))

    pure_dx = 0.08 if xlim[1] <= 3.0 else 0.14
    slotted_dx = 0.22 if xlim[1] <= 3.0 else 0.55
    csma_dx = -0.68 if xlim[1] <= 3.0 else -1.10

    ax.annotate(
        f"Pure Peak = {sp[ip]:.3f}\n(G = {gp[ip]:.2f})",
        xy=(gp[ip], sp[ip]),
        xytext=(gp[ip] + pure_dx, sp[ip] + 0.052),
        fontsize=8.2, color="#1f77b4",
        arrowprops=dict(arrowstyle="->", color="#1f77b4", lw=0.95),
    )
    ax.annotate(
        f"Slotted Peak = {ss[is_]:.3f}\n(G = {gs[is_]:.2f})",
        xy=(gs[is_], ss[is_]),
        xytext=(gs[is_] + slotted_dx, ss[is_] + 0.055),
        fontsize=8.2, color="#c25900",
        arrowprops=dict(arrowstyle="->", color="#c25900", lw=0.95),
    )
    ax.annotate(
        f"CSMA/CD Peak = {sc[ic]:.3f}\n(G = {gc[ic]:.2f})",
        xy=(gc[ic], sc[ic]),
        xytext=(max(0.12, gc[ic] + csma_dx), sc[ic] + 0.048),
        fontsize=8.2, color="#a61c1c",
        arrowprops=dict(arrowstyle="->", color="#a61c1c", lw=0.95),
    )

    ax.set_xlabel("G (measured attempts rate, incl. retransmissions)", fontsize=11)
    ax.set_ylabel("S (throughput per frame time)", fontsize=11)
    ax.set_title(title, fontsize=11.0)
    ax.set_xlim(*xlim)
    ax.set_ylim(-0.02, ylim[1])
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc=legend_loc, frameon=True, fontsize=8.8)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def plot_compare_N_3protocols(pure_n, slotted_n, csma_n, out_path):
    """1x3 multi-N comparison across N in {5, 10, 20, 40, 80} using 100% real table values."""
    fig, axes = plt.subplots(1, 3, figsize=(15.8, 5.3), dpi=300)
    colors = {5: "#e67e22", 10: "#2ca02c", 20: "#1f77b4", 40: "#9467bd", 80: "#d62728"}
    markers = {5: "D", 10: "s", 20: "o", 40: "^", 80: "v"}

    csma_max_s = max((p["throughputS_mean"] for n in N_LIST for p in csma_n.get(n, [])), default=0.95)
    panels = [
        (axes[0], pure_n, "Pure ALOHA (FIFO=10, ACK + BEB)", (0, 6.6), (-0.01, 0.28), "upper right", "measuredG"),
        (axes[1], slotted_n, "Slotted ALOHA (FIFO=10, ACK + BEB)", (0, 6.6), (-0.01, 0.47), "upper right", "measuredG"),
        (axes[2], csma_n, "CSMA/CD Linear Bus (FIFO=10, BEB)", (0, 2.8), (-0.02, max(1.06, csma_max_s + 0.12)), "lower right", "targetG"),
    ]

    for ax, data_map, subtitle, xlim, ylim, leg_loc, order_by in panels:
        for n in N_LIST:
            pts = data_map.get(n, [])
            if pts:
                g_max = xlim[1] if order_by == "measuredG" else None
                gx, sy = prepare_raw_SG(pts, order_by=order_by, g_max=g_max)
                if len(gx) > 0:
                    ax.plot(
                        gx, sy,
                        f"-{markers[n]}", color=colors[n], linewidth=1.8, markersize=4.4,
                        label=f"N = {n}",
                    )
        ax.set_title(subtitle, fontsize=11, fontweight="bold")
        ax.set_xlabel("G (measured attempts rate, incl. retransmissions)", fontsize=9.8)
        ax.set_ylabel("S (throughput per frame time)", fontsize=9.8)
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend(loc=leg_loc, fontsize=8.6, frameon=True)

    fig.suptitle(
        r"Scalability Comparison Across Number of Nodes ($N \in \{5, 10, 20, 40, 80\}$) — FIFO=10, Backoff ON",
        fontsize=12.2,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def plot_compare_N_vs_targetG(pure_n, slotted_n, csma_n, out_path):
    """1x3 multi-N comparison across N in {5, 10, 20, 40, 80} plotted vs. input new-packet load targetG."""
    fig, axes = plt.subplots(1, 3, figsize=(15.8, 5.3), dpi=300)
    colors = {5: "#e67e22", 10: "#2ca02c", 20: "#1f77b4", 40: "#9467bd", 80: "#d62728"}
    markers = {5: "D", 10: "s", 20: "o", 40: "^", 80: "v"}

    x_max = 2.0
    panels = [
        (axes[0], pure_n, "Pure ALOHA (FIFO=10, ACK + BEB)", (0, x_max), (-0.01, 0.28), "center right"),
        (axes[1], slotted_n, "Slotted ALOHA (FIFO=10, ACK + BEB)", (0, x_max), (-0.01, 0.47), "center right"),
        (axes[2], csma_n, "CSMA/CD Linear Bus (FIFO=10, BEB)", (0, x_max), (-0.02, 0.96), "lower right"),
    ]

    for ax, data_map, subtitle, xlim, ylim, leg_loc in panels:
        for n in N_LIST:
            pts = sort_by_targetG(data_map.get(n, []))
            if pts:
                gx = np.array([p["targetG"] for p in pts])
                sy = np.array([p["throughputS_mean"] for p in pts])
                ax.plot(
                    gx, sy,
                    f"-{markers[n]}", color=colors[n], linewidth=1.8, markersize=4.4,
                    label=f"N = {n}",
                )
        ax.set_title(subtitle, fontsize=11, fontweight="bold")
        ax.set_xlabel("Tải gói mới G (targetG)", fontsize=9.8)
        ax.set_ylabel("S (throughput per frame time)", fontsize=9.8)
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend(
            loc=leg_loc,
            fontsize=8.3 if "Slotted" in subtitle else 8.6,
            ncol=2 if "Slotted" in subtitle else 1,
            frameon=True,
        )

    fig.suptitle(
        r"Throughput (S) vs. New-Packet Load (targetG) Across $N \in \{5, 10, 20, 40, 80\}$ — FIFO=10, Backoff ON",
        fontsize=12.2,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


PROTOCOL_STYLE = [
    ("Pure ALOHA (ACK Timeout + BEB)", "#1f77b4", "-o", 4.8),
    ("Slotted ALOHA (ACK Timeout + BEB)", "#ff7f0e", "-^", 5.2),
    ("CSMA/CD Linear Bus (IEEE 802.3 BEB, 30 km)", "#d62728", "-s", 4.9),
]


def _draw_collision_rate(ax, curves, title_fs=11.0):
    for (label, color, fmt, ms), pts in zip(PROTOCOL_STYLE, curves):
        s_pts = sort_by_targetG(pts)
        gx = np.array([p["targetG"] for p in s_pts])
        cy = np.array([p["collisionRate_mean"] * 100.0 for p in s_pts])
        ax.plot(gx, cy, fmt, color=color, linewidth=2.0, markersize=ms, label=label)
    ax.set_xlabel("Tải gói mới G (targetG)", fontsize=10.2)
    ax.set_ylabel("Tỉ lệ lượt phát va chạm (%)", fontsize=10.2)
    ax.set_title("Tỉ lệ lượt phát va chạm (%) vs. Tải gói mới G", fontsize=title_fs, fontweight="bold")
    ax.set_xlim(0, 5.15)
    ax.set_ylim(-2, 105)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="lower right", fontsize=8.4, frameon=True)


def _draw_delay_vs_G(ax, curves, title_fs=11.0):
    max_d = 100.0
    for (label, color, fmt, ms), pts in zip(PROTOCOL_STYLE, curves):
        s_pts = [
            p for p in sort_by_targetG(pts)
            if not np.isnan(p["meanSuccessDelayMs_mean"])
            and p["meanSuccessDelayMs_mean"] > 0
            and p["throughputS_mean"] >= 0.001
        ]
        if not s_pts:
            continue
        gx = np.array([p["targetG"] for p in s_pts])
        dy = np.array([p["meanSuccessDelayMs_mean"] for p in s_pts])
        max_d = max(max_d, float(dy.max()))
        ax.plot(gx, dy, fmt, color=color, linewidth=2.0, markersize=ms, label=label)
    ax.set_yscale("log")
    ax.set_xlabel("Tải gói mới G (targetG)", fontsize=10.2)
    ax.set_ylabel("Độ trễ khung thành công (ms, thang log)", fontsize=10.2)
    ax.set_title("Độ trễ khung thành công (ms, thang log) vs. Tải gói mới G", fontsize=title_fs, fontweight="bold")
    ax.set_xlim(0, 5.15)
    ax.set_ylim(0.8, max(120.0, max_d * 1.8))
    ax.grid(True, which="both", linestyle="--", alpha=0.30)
    ax.legend(loc="lower right", fontsize=8.2, frameon=True)


def _draw_retransmissions(ax, curves, title_fs=11.0):
    max_r = 1000.0
    for (label, color, fmt, ms), pts in zip(PROTOCOL_STYLE, curves):
        s_pts = [p for p in sort_by_targetG(pts) if not np.isnan(p["totalRetransmissions_mean"])]
        if not s_pts:
            continue
        gx = np.array([p["targetG"] for p in s_pts])
        ry = np.array([p["totalRetransmissions_mean"] for p in s_pts])
        max_r = max(max_r, float(ry.max()))
        ax.plot(gx, ry, fmt, color=color, linewidth=2.0, markersize=ms, label=label)
    ax.set_xlabel("Tải gói mới G (targetG)", fontsize=10.2)
    ax.set_ylabel("Số lượt truyền lại (trong 5 s)", fontsize=10.2)
    ax.set_title("Số lượt truyền lại trong 5 s vs. Tải gói mới G", fontsize=title_fs, fontweight="bold")
    ax.set_xlim(0, 5.15)
    ax.set_ylim(bottom=-0.03 * max_r)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _pos: f"{int(x):,}"))
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="center right", fontsize=8.4, frameon=True)


def _draw_packet_loss(ax, curves, title_fs=11.0):
    for (label, color, fmt, ms), pts in zip(PROTOCOL_STYLE, curves):
        s_pts = [p for p in sort_by_targetG(pts) if not np.isnan(p["packetLossRate_mean"])]
        if not s_pts:
            continue
        gx = np.array([p["targetG"] for p in s_pts])
        ly = np.array([p["packetLossRate_mean"] * 100.0 for p in s_pts])
        ax.plot(gx, ly, fmt, color=color, linewidth=2.0, markersize=ms, label=label)
    ax.set_xlabel("Tải gói mới G (targetG)", fontsize=10.2)
    ax.set_ylabel("Tỉ lệ mất gói (%)", fontsize=10.2)
    ax.set_title("Tỉ lệ mất gói (%) vs. Tải gói mới G", fontsize=title_fs, fontweight="bold")
    ax.set_xlim(0, 5.15)
    ax.set_ylim(-2, 105)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="center right", fontsize=8.4, frameon=True)


def plot_four_metrics(pure_main, slotted_main, csma_main, out_dir):
    curves = (pure_main, slotted_main, csma_main)

    stale_delay_s = os.path.join(out_dir, "metric2_delay_vs_S.png")
    if os.path.exists(stale_delay_s):
        os.remove(stale_delay_s)

    specs = [
        ("metric1_collision_rate_vs_G.png", _draw_collision_rate),
        ("metric2_delay_vs_G.png", _draw_delay_vs_G),
        ("metric3_retransmissions_vs_G.png", _draw_retransmissions),
        ("metric4_packet_loss_vs_G.png", _draw_packet_loss),
    ]
    saved = []
    for fname, drawer in specs:
        fig, ax = plt.subplots(figsize=(8.6, 5.6), dpi=300)
        drawer(ax, curves, title_fs=11.5)
        fig.tight_layout()
        fpath = os.path.join(out_dir, fname)
        fig.savefig(fpath, dpi=300)
        plt.close(fig)
        saved.append(fpath)

    # Combined 2x2 dashboard
    fig, axes = plt.subplots(2, 2, figsize=(14.4, 10.2), dpi=300)
    _draw_collision_rate(axes[0, 0], curves, title_fs=11.0)
    _draw_delay_vs_G(axes[0, 1], curves, title_fs=11.0)
    _draw_retransmissions(axes[1, 0], curves, title_fs=11.0)
    _draw_packet_loss(axes[1, 1], curves, title_fs=11.0)
    fig.suptitle(
        "Đánh giá hiệu năng 3 giao thức (N = 80, FIFO = 10, Backoff ON, OMNeT++ 6.4.0)",
        fontsize=13.2, fontweight="bold"
    )
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    dash_path = os.path.join(out_dir, "metrics_4panel.png")
    fig.savefig(dash_path, dpi=300)
    plt.close(fig)
    saved.append(dash_path)
    return saved


def fmt_peak(pts):
    if not pts:
        return "-"
    pk = max(pts, key=lambda p: p["throughputS_mean"])
    mg = max(p["measuredG_mean"] for p in pts)
    return f"{pk['throughputS_mean']:.3f} | {mg:.2f}"


def main():
    os.makedirs(FIGURES_DIR, exist_ok=True)
    # Remove stale charts from earlier no-backoff workflow
    for stale in (
        "throughput_validation.png",
        "throughput_backoff_comparison.png",
        "throughput_linear_bus_comparison.png",
    ):
        stale_path = os.path.join(FIGURES_DIR, stale)
        if os.path.exists(stale_path):
            os.remove(stale_path)

    sca_files = sorted(glob.glob(os.path.join(RESULTS_DIR, "*.sca")))
    if not sca_files:
        print(f"ERROR: No .sca files found in {RESULTS_DIR}", file=sys.stderr)
        sys.exit(1)

    rows = aggregate_runs(sca_files)
    csv_path = os.path.join(FIGURES_DIR, "summary_data.csv")
    write_summary_csv(rows, csv_path)

    pure_main = filter_curve(rows, "PureAloha_Main", num_hosts=80)
    slotted_main = filter_curve(rows, "SlottedAloha_Main", num_hosts=80)
    csma_main = filter_curve(rows, "CsmaCd_Main", num_hosts=80)

    if not pure_main or not slotted_main or not csma_main:
        print("ERROR: Missing main 3-protocol sweep data (PureAloha_Main / SlottedAloha_Main / CsmaCd_Main).", file=sys.stderr)
        sys.exit(1)

    pure_n = {n: filter_curve(rows, "PureAloha_CompareN", num_hosts=n) for n in (5, 10, 20, 40)}
    slotted_n = {n: filter_curve(rows, "SlottedAloha_CompareN", num_hosts=n) for n in (5, 10, 20, 40)}
    csma_n = {n: filter_curve(rows, "CsmaCd_CompareN", num_hosts=n) for n in (5, 10, 20, 40)}
    pure_n[80] = pure_main
    slotted_n[80] = slotted_main
    csma_n[80] = csma_main

    main_fig = os.path.join(FIGURES_DIR, "throughput_S_vs_G.png")
    tg_fig = os.path.join(FIGURES_DIR, "throughput_S_vs_targetG.png")
    cmpn_fig = os.path.join(FIGURES_DIR, "throughput_compare_N.png")
    cmpn_tg_fig = os.path.join(FIGURES_DIR, "throughput_compare_N_vs_targetG.png")
    cmpa_tg_fig = os.path.join(FIGURES_DIR, "throughput_compare_A_vs_targetG.png")
    n10_fig = os.path.join(FIGURES_DIR, "throughput_10nodes.png")
    n10_tg_fig = os.path.join(FIGURES_DIR, "throughput_10nodes_vs_targetG.png")

    csma_a = {a: filter_curve_by_a(rows, "CsmaCd_CompareA", a) for a in A_LIST}
    has_compare_a = any(csma_a.values())
    if has_compare_a:
        plot_compare_A_vs_targetG(csma_a, cmpa_tg_fig)

    max_s_main = max(p["throughputS_mean"] for p in pure_main + slotted_main + csma_main)
    plot_unified_3protocols(
        pure_main, slotted_main, csma_main,
        "Throughput (S) vs. Offered Load (G) — FIFO = 10, IFG = 96 µs, Backoff ON (N = 80)",
        main_fig, xlim=(0, 6.6), ylim=(0, max(0.86, max_s_main + 0.14)), legend_loc="upper right",
    )
    plot_S_vs_targetG(
        pure_main, slotted_main, csma_main,
        "Throughput (S) vs. New-Packet Load (targetG) — FIFO = 10, IFG = 96 µs, Backoff ON (N = 80)",
        tg_fig, legend_loc="center right",
    )
    plot_compare_N_3protocols(pure_n, slotted_n, csma_n, cmpn_fig)
    plot_compare_N_vs_targetG(pure_n, slotted_n, csma_n, cmpn_tg_fig)
    if pure_n[10] and slotted_n[10] and csma_n[10]:
        max_s_10 = max(p["throughputS_mean"] for p in pure_n[10] + slotted_n[10] + csma_n[10])
        plot_unified_3protocols(
            pure_n[10], slotted_n[10], csma_n[10],
            "Throughput (S) vs. Offered Load (G) — FIFO = 10, IFG = 96 µs, Backoff ON (N = 10)",
            n10_fig, xlim=(0, 2.55), ylim=(0, max(1.10, max_s_10 + 0.16)), legend_loc="upper right",
        )
        plot_S_vs_targetG(
            pure_n[10], slotted_n[10], csma_n[10],
            "Throughput (S) vs. New-Packet Load (targetG) — FIFO = 10, IFG = 96 µs, Backoff ON (N = 10)",
            n10_tg_fig, legend_loc="center right",
        )

    has_new_metrics = any(not np.isnan(p["totalRetransmissions_mean"]) for p in pure_main)
    saved_metrics = []
    if has_new_metrics:
        saved_metrics = plot_four_metrics(pure_main, slotted_main, csma_main, FIGURES_DIR)

    print(f"Parsed {len(sca_files)} .sca files -> {csv_path}")
    print(f"Saved: {main_fig}")
    print(f"Saved: {tg_fig}")
    print(f"Saved: {cmpn_fig}")
    print(f"Saved: {cmpn_tg_fig}")
    if has_compare_a:
        print(f"Saved: {cmpa_tg_fig}")
    if os.path.exists(n10_fig):
        print(f"Saved: {n10_fig}")
    if os.path.exists(n10_tg_fig):
        print(f"Saved: {n10_tg_fig}")
    for mp in saved_metrics:
        print(f"Saved: {mp}")

    if has_new_metrics:
        print("\n=== 4 Performance Metrics Summary (N = 80, Backoff ON, T_meas = 5.0 s) ===")
        for label, pts in (
            ("Pure ALOHA (ACK+BEB)", pure_main),
            ("Slotted ALOHA (ACK+BEB)", slotted_main),
            ("CSMA/CD Linear Bus (BEB)", csma_main),
        ):
            print(f"\n  [{label}]")
            print(f"  {'targetG':>8} | {'G_meas':>7} | {'S':>7} | {'Coll%':>7} | {'Delay_ms':>9} | {'Retrans':>8} | {'Loss%':>7} | {'QDrop%':>7} | {'MRDrop%':>7}")
            print("  " + "-" * 88)
            for p in sort_by_targetG(pts):
                d_str = f"{p['meanSuccessDelayMs_mean']:9.2f}" if not np.isnan(p["meanSuccessDelayMs_mean"]) else f"{'N/A':>9}"
                r_str = f"{p['totalRetransmissions_mean']:8.0f}" if not np.isnan(p["totalRetransmissions_mean"]) else f"{'N/A':>8}"
                l_str = f"{p['packetLossRate_mean']*100.0:7.2f}" if not np.isnan(p["packetLossRate_mean"]) else f"{'N/A':>7}"
                q_str = f"{p['queueDropRate_mean']*100.0:7.2f}" if not np.isnan(p["queueDropRate_mean"]) else f"{'N/A':>7}"
                mr_str = f"{p['maxRetryDropRate_mean']*100.0:7.2f}" if not np.isnan(p["maxRetryDropRate_mean"]) else f"{'N/A':>7}"
                print(
                    f"  {p['targetG']:8.3f} | {p['measuredG_mean']:7.3f} | {p['throughputS_mean']:7.4f} | "
                    f"{p['collisionRate_mean']*100.0:7.2f} | {d_str} | {r_str} | {l_str} | {q_str} | {mr_str}"
                )

    print("\n=== Main 3-Protocol Comparison (N = 80, Backoff ON) ===")
    for label, pts in (
        ("Pure ALOHA (ACK+BEB)", pure_main),
        ("Slotted ALOHA (ACK+BEB)", slotted_main),
        ("CSMA/CD Linear Bus (BEB)", csma_main),
    ):
        pk = max(pts, key=lambda p: p["throughputS_mean"])
        mg = max(p["measuredG_mean"] for p in pts)
        print(f"  {label:<26}: peak S = {pk['throughputS_mean']:.4f} at G = {pk['measuredG_mean']:.3f} | max G = {mg:.3f}")

    print("\n=== Multi-N Comparison Summary (peak S | max measured G, Backoff ON) ===")
    print(f"  {'N':>3} | {'Pure ALOHA':>14} | {'Slotted ALOHA':>14} | {'CSMA/CD Bus':>14}")
    print("  " + "-" * 56)
    for n in N_LIST:
        print(f"  {n:3d} | {fmt_peak(pure_n[n]):>14} | {fmt_peak(slotted_n[n]):>14} | {fmt_peak(csma_n[n]):>14}")

    if has_compare_a:
        print("\n=== CSMA/CD Propagation-Delay Ratio (a) Comparison Summary (N = 80, FIFO = 10, BEB) ===")
        probe_gs = [0.55, 0.95, 1.40, 2.00]
        header = f"  {'a':>5} | {'tau_max':>8} | {'L (km)':>6} | " + " | ".join(f"S(G={g:.2f})" for g in probe_gs)
        print(header)
        print("  " + "-" * (len(header) - 2))
        for a in A_LIST:
            pts_map = {round(p["targetG"], 2): p["throughputS_mean"] for p in csma_a.get(a, [])}
            vals = " | ".join(f"{pts_map.get(g, float('nan')):9.4f}" for g in probe_gs)
            print(f"  {a:5.2f} | {int(round(a*1000)):5d} µs | {int(round(a*200)):6d} | {vals}")

    # Validation checks
    errors = []
    if has_compare_a and all(csma_a.get(a) for a in A_LIST):
        s_at_2 = [
            {round(p["targetG"], 2): p["throughputS_mean"] for p in csma_a[a]}.get(2.00)
            for a in A_LIST
        ]
        if all(v is not None for v in s_at_2):
            for i in range(len(A_LIST) - 1):
                if not (s_at_2[i] > s_at_2[i + 1]):
                    errors.append(
                        f"CompareA ranking failed at G=2.00: S(a={A_LIST[i]:.2f})={s_at_2[i]:.4f} "
                        f"<= S(a={A_LIST[i + 1]:.2f})={s_at_2[i + 1]:.4f}"
                    )
    for n in N_LIST:
        if not (pure_n[n] and slotted_n[n] and csma_n[n]):
            errors.append(f"Missing data for N={n}")
            continue
        pp = max(p["throughputS_mean"] for p in pure_n[n])
        sp = max(p["throughputS_mean"] for p in slotted_n[n])
        cp = max(p["throughputS_mean"] for p in csma_n[n])
        if not (cp > sp > pp):
            errors.append(f"Ranking failed for N={n}: CSMA={cp:.4f}, Slotted={sp:.4f}, Pure={pp:.4f}")
    p80 = max(p["throughputS_mean"] for p in pure_main)
    s80 = max(p["throughputS_mean"] for p in slotted_main)
    if s80 < 1.5 * p80:
        errors.append(f"Slotted ALOHA peak ({s80:.4f}) < 1.5x Pure ALOHA peak ({p80:.4f}) at N=80")

    if errors:
        print("\nVALIDATION ERRORS:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        sys.exit(1)

    print("\nALL VALIDATION CHECKS PASSED.")


if __name__ == "__main__":
    main()
