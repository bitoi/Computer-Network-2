#!/usr/bin/env python3
"""Plot real OMNeT++ event timelines (Gantt charts) for Pure ALOHA and CSMA/CD Linear Bus."""

import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
from matplotlib.lines import Line2D
import numpy as np


ALOHA_TRACE = os.path.join("simulations", "results", "PureAloha_Demo_trace.csv")
CSMA_TRACE = os.path.join("simulations", "results", "CsmaCd_LinearBus_Demo_trace.csv")
OUT_PATH = os.path.join("figures", "event_timeline.png")
NUM_HOSTS = 10
WINDOW_MS = 12.0


def load_trace(path):
    events = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            events.append({
                "t": float(row["time_ms"]),
                "node": int(row["node_id"]),
                "event": row["event"].strip(),
                "tx_id": int(row["tx_id"]),
                "extra": float(row["extra_ms"]),
            })
    return events


def reconstruct_aloha(events):
    """Build interval list (node, start, end, kind, tx_id), gen markers, and channel strip."""
    segs = []
    gens = []
    ch_segs = []

    tx_open = {}      # node -> (start, tx_id)
    wack_open = {}    # node -> (start, tx_id)
    ch_state = "CH_IDLE"
    ch_start = 0.0

    for ev in events:
        t, n, name, tid, extra = ev["t"], ev["node"], ev["event"], ev["tx_id"], ev["extra"]
        if n == -1 and name in ("CH_IDLE", "CH_TX", "CH_COLL"):
            if t > ch_start:
                ch_segs.append((ch_start, t, ch_state))
            ch_state = name
            ch_start = t
            continue

        if name == "GEN":
            gens.append((n, t, "GEN"))
        elif name == "TX_START":
            tx_open[n] = (t, tid)
        elif name in ("TX_END_OK", "TX_END_COLL"):
            if n in tx_open:
                s, open_tid = tx_open.pop(n)
                kind = "TX_OK" if name == "TX_END_OK" else "TX_COLL"
                segs.append((n, s, t, kind, open_tid))
        elif name == "WAIT_ACK":
            wack_open[n] = (t, tid)
        elif name == "ACK_RX":
            if n in wack_open:
                s, open_tid = wack_open.pop(n)
                segs.append((n, s, t, "WAIT_ACK", open_tid))
        elif name == "BACKOFF":
            if n in wack_open:
                s, open_tid = wack_open.pop(n)
                segs.append((n, s, t, "WAIT_ACK", open_tid))
            if extra > 0:
                segs.append((n, t, t + extra, "BACKOFF", tid))
        elif name == "DROP":
            if n in wack_open:
                s, open_tid = wack_open.pop(n)
                segs.append((n, s, t, "WAIT_ACK", open_tid))
            gens.append((n, t, "DROP"))

    t_end = events[-1]["t"] if events else 40.0
    if t_end > ch_start:
        ch_segs.append((ch_start, t_end, ch_state))

    return segs, gens, ch_segs


def reconstruct_csma(events):
    """Build interval list (node, start, end, kind, tx_id), gen markers, and channel strip."""
    segs = []
    gens = []
    ch_segs = []

    tx_open = {}      # node -> (start, tx_id)
    jam_open = {}     # node -> (start, tx_id)
    wait_open = {}    # node -> start
    ch_state = "CH_IDLE"
    ch_start = 0.0

    for ev in events:
        t, n, name, tid, extra = ev["t"], ev["node"], ev["event"], ev["tx_id"], ev["extra"]
        if n == -1 and name in ("CH_IDLE", "CH_TX", "CH_COLL"):
            if t > ch_start:
                ch_segs.append((ch_start, t, ch_state))
            ch_state = name
            ch_start = t
            continue

        if name == "GEN":
            gens.append((n, t, "GEN"))
        elif name == "WAIT_START":
            if n not in wait_open:
                wait_open[n] = t
        elif name == "TX_START":
            if n in wait_open:
                s = wait_open.pop(n)
                if t > s:
                    segs.append((n, s, t, "WAIT_IDLE", tid))
            tx_open[n] = (t, tid)
        elif name == "TX_END_OK":
            if n in tx_open:
                s, open_tid = tx_open.pop(n)
                segs.append((n, s, t, "TX_OK", open_tid))
        elif name == "TX_END_COLL":
            if n in tx_open:
                s, open_tid = tx_open.pop(n)
                segs.append((n, s, t, "TX_COLL", open_tid))
        elif name == "CD_JAM":
            if n in tx_open:
                s, open_tid = tx_open.pop(n)
                segs.append((n, s, t, "TX_COLL", open_tid))
            jam_open[n] = (t, tid)
        elif name == "JAM_END":
            if n in jam_open:
                s, open_tid = jam_open.pop(n)
                segs.append((n, s, t, "JAM", open_tid))
        elif name == "BACKOFF":
            if extra > 0:
                segs.append((n, t, t + extra, "BACKOFF", tid))
        elif name == "DROP":
            gens.append((n, t, "DROP"))

    t_end = events[-1]["t"] if events else 40.0
    if t_end > ch_start:
        ch_segs.append((ch_start, t_end, ch_state))

    return segs, gens, ch_segs


def pick_best_window(segs, win_ms=WINDOW_MS, max_t=40.0):
    """Pick earliest 12 ms window containing both TX_OK and collision/JAM/backoff events."""
    best = (0.0, -1)
    for start in np.arange(0.0, max_t - win_ms + 0.5, 1.0):
        end = start + win_ms
        in_win = [s for s in segs if s[2] > start and s[1] < end]
        n_ok = sum(1 for s in in_win if s[3] == "TX_OK")
        n_coll = sum(1 for s in in_win if s[3] == "TX_COLL")
        n_jam = sum(1 for s in in_win if s[3] == "JAM")
        n_wait = sum(1 for s in in_win if s[3] == "WAIT_IDLE")
        n_bo = sum(1 for s in in_win if s[3] == "BACKOFF")
        if n_ok >= 1 and n_coll >= 2 and n_bo >= 1:
            score = min(n_ok, 5) * 3 + min(n_coll, 6) * 4 + min(n_jam, 6) * 3 + min(n_wait, 6) * 2 + min(n_bo, 4) * 2
            # Prefer earlier windows slightly to keep readability crisp
            score -= start * 0.05
            if score > best[1]:
                best = (float(start), score)
    return best[0], best[0] + win_ms


def draw_panel(ax, segs, gens, ch_segs, t0, t1, y_labels, title, show_cs_legend=False):
    colors = {
        "TX_OK": "#2ecc71",
        "TX_COLL": "#e74c3c",
        "JAM": "#8e0000",
        "WAIT_ACK": "#17becf",
        "WAIT_IDLE": "#3498db",
        "BACKOFF": "#f39c12",
    }
    ch_colors = {
        "CH_IDLE": "#e9ecef",
        "CH_TX": "#2ecc71",
        "CH_COLL": "#e74c3c",
    }

    bar_h = 0.62
    for n, s, e, kind, _tid in segs:
        if e <= t0 or s >= t1:
            continue
        cs = max(s, t0)
        ce = min(e, t1)
        alpha = 0.45 if kind == "BACKOFF" else 0.92
        hatch = "//" if kind == "BACKOFF" else None
        rect = Rectangle(
            (cs, n - bar_h / 2 + 1.2), ce - cs, bar_h,
            facecolor=colors[kind], edgecolor="#222222", linewidth=0.5,
            alpha=alpha, hatch=hatch, zorder=3
        )
        ax.add_patch(rect)

    # Channel strip at y = 0
    for s, e, st in ch_segs:
        if e <= t0 or s >= t1:
            continue
        cs = max(s, t0)
        ce = min(e, t1)
        rect = Rectangle(
            (cs, -0.35), ce - cs, 0.70,
            facecolor=ch_colors[st], edgecolor="none", alpha=0.90, zorder=2
        )
        ax.add_patch(rect)

    # Generation markers
    gx = [t for n, t, k in gens if k == "GEN" and t0 <= t <= t1]
    gy = [n + 1.2 + 0.34 for n, t, k in gens if k == "GEN" and t0 <= t <= t1]
    if gx:
        ax.scatter(gx, gy, marker="v", s=26, color="#111111", zorder=5, linewidths=0.4)

    yticks = [0] + [i + 1.2 for i in range(NUM_HOSTS)]
    ax.set_yticks(yticks)
    ax.set_yticklabels(["Channel"] + y_labels, fontsize=8.8)
    ax.set_xlim(t0, t1)
    ax.set_ylim(-0.6, NUM_HOSTS + 1.1)
    ax.axhline(0.6, color="#555555", linewidth=0.8, linestyle="-")
    ax.grid(True, axis="x", linestyle="--", alpha=0.35, zorder=1)
    ax.set_xlabel("Simulation time t (ms)", fontsize=10)
    ax.set_title(title, fontsize=11.2, fontweight="bold", pad=26)

    legend_items = [
        Patch(facecolor="#2ecc71", edgecolor="#222222", label="TX Success"),
        Patch(facecolor="#e74c3c", edgecolor="#222222", label="TX Collided / Aborted"),
    ]
    if show_cs_legend:
        legend_items.append(Patch(facecolor="#8e0000", edgecolor="#222222", label="JAM (0.20 ms)"))
        legend_items.append(Patch(facecolor="#3498db", edgecolor="#222222", label="WAIT_IDLE (Carrier Sense)"))
        legend_items.append(Patch(facecolor="#f39c12", edgecolor="#222222", alpha=0.45, hatch="//", label="BACKOFF (IEEE 802.3 BEB)"))
    else:
        legend_items.append(Patch(facecolor="#17becf", edgecolor="#222222", label="WAIT_ACK (0.20 ms)"))
        legend_items.append(Patch(facecolor="#f39c12", edgecolor="#222222", alpha=0.45, hatch="//", label="BACKOFF (k * Tf)"))
    legend_items.append(Line2D([0], [0], marker="v", color="w", markerfacecolor="#111111", markersize=6, label="Packet Generated (GEN)"))
    ax.legend(handles=legend_items, loc="lower center", bbox_to_anchor=(0.5, 1.005),
              ncol=len(legend_items), fontsize=7.6, frameon=True, framealpha=0.95)


def print_collision_episode(label, events, t0, t1):
    print(f"\n=== Real Collision Episode: {label} (window [{t0:.1f}, {t1:.1f}] ms) ===")
    # Find first CH_COLL inside [t0, t1]
    coll_times = [ev["t"] for ev in events if ev["event"] == "CH_COLL" and t0 <= ev["t"] <= t1]
    if not coll_times:
        print("  (no CH_COLL inside window)")
        return
    tc = coll_times[0]
    lo, hi = max(0.0, tc - 0.5), tc + 1.6
    print(f"  {'time_ms':>10} | {'actor':>8} | {'event':<12} | {'tx_id':>6} | {'extra':>8}")
    print("  " + "-" * 56)
    for ev in events:
        if lo <= ev["t"] <= hi and ev["event"] in (
            "GEN", "WAIT_START", "TX_START", "CH_TX", "CH_COLL", "CH_IDLE",
            "TX_END_OK", "TX_END_COLL", "WAIT_ACK", "ACK_RX", "CD_JAM", "JAM_END", "BACKOFF", "RETRY"
        ):
            actor = "Channel" if ev["node"] == -1 else f"Host[{ev['node']}]"
            ex = f"{ev['extra']:.3f}" if ev["extra"] > 0 else "-"
            tid = str(ev["tx_id"]) if ev["tx_id"] >= 0 else "-"
            print(f"  {ev['t']:10.4f} | {actor:>8} | {ev['event']:<12} | {tid:>6} | {ex:>8}")


def main():
    if not os.path.exists(ALOHA_TRACE) or not os.path.exists(CSMA_TRACE):
        print("ERROR: Missing demo trace CSV files.", file=sys.stderr)
        sys.exit(1)

    aloha_events = load_trace(ALOHA_TRACE)
    csma_events = load_trace(CSMA_TRACE)

    a_segs, a_gens, a_ch = reconstruct_aloha(aloha_events)
    c_segs, c_gens, c_ch = reconstruct_csma(csma_events)

    a_t0, a_t1 = pick_best_window(a_segs)
    c_t0, c_t1 = pick_best_window(c_segs)

    os.makedirs("figures", exist_ok=True)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.5, 9.2), dpi=300)

    aloha_labels = [f"Host[{i}]" for i in range(NUM_HOSTS)]
    csma_labels = [f"Host[{i}] ({30.0 * i / (NUM_HOSTS - 1):.1f} km)" for i in range(NUM_HOSTS)]

    draw_panel(
        ax1, a_segs, a_gens, a_ch, a_t0, a_t1, aloha_labels,
        f"Pure ALOHA (PureAloha_Demo: 10 nodes, G=0.5, ACK Timeout + BEB)  |  t in [{a_t0:.0f}, {a_t1:.0f}] ms",
        show_cs_legend=False
    )
    draw_panel(
        ax2, c_segs, c_gens, c_ch, c_t0, c_t1, csma_labels,
        f"CSMA/CD Linear Bus (CsmaCd_LinearBus_Demo: 10 nodes on 30 km, G=1.15, IEEE 802.3 BEB)  |  t in [{c_t0:.0f}, {c_t1:.0f}] ms",
        show_cs_legend=True
    )

    fig.tight_layout(h_pad=2.4)
    fig.savefig(OUT_PATH, dpi=300)
    plt.close(fig)

    print(f"Loaded {len(aloha_events)} Pure ALOHA events, {len(csma_events)} CSMA/CD Linear Bus events")
    print(f"Saved: {OUT_PATH}")
    print_collision_episode("PureAloha_Demo", aloha_events, a_t0, a_t1)
    print_collision_episode("CsmaCd_LinearBus_Demo", csma_events, c_t0, c_t1)


if __name__ == "__main__":
    main()
