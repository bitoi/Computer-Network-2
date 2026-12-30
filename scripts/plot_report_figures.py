#!/usr/bin/env python3
"""Vẽ các hình Chương 4 của báo cáo từ số liệu đã lưu (không chạy mô phỏng).

Chạy từ thư mục gốc dự án:  python scripts/plot_report_figures.py
Đọc : figures/beb10_4_*.csv do scripts/summarize_results.py tạo ra
Ghi : doc/latex/assets/fig_4_*.pdf, đúng khổ in nên cỡ chữ trong hình là cỡ chữ trên giấy.
"""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter
import numpy as np

OUT = os.path.join("doc", "latex", "assets")
CM = 1 / 2.54
WIDTH = 16.5 * CM          # \textwidth của báo cáo
MIN_FRAMES = 100           # số khung thành công tối thiểu để vẽ một điểm độ trễ

plt.rcParams.update({
    "font.family": "Times New Roman", "mathtext.fontset": "stix",
    "font.size": 10, "axes.titlesize": 10.5, "axes.labelsize": 10,
    "xtick.labelsize": 9.5, "ytick.labelsize": 9.5, "legend.fontsize": 10,
    "lines.linewidth": 1.4, "lines.markersize": 4.6, "axes.linewidth": 0.7,
    "axes.grid": True, "grid.linestyle": "--", "grid.linewidth": 0.4, "grid.alpha": 0.5,
    "errorbar.capsize": 1.8, "pdf.fonttype": 42,
})


def vn(x, _pos=None):
    """Số kiểu Việt Nam: dấu phẩy thập phân, dấu chấm hàng nghìn."""
    s = f"{x:,.0f}" if abs(x) >= 1000 else f"{x:g}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def read_csv(name):
    rows = []
    with open(os.path.join("figures", name), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            for k, v in r.items():
                try:
                    r[k] = float(v)
                except ValueError:
                    r[k] = float("nan") if v == "" else v
            rows.append(r)
    return rows


ROWS = read_csv("beb10_4_summary.csv")


def curve(cfg, n=None, a=None, cap=None):
    pts = [r for r in ROWS if r["config"] == cfg and (n is None or r["numHosts"] == n)
           and (a is None or abs(r["normalizedA"] - a) < 1e-6)
           and (cap is None or r["bebCap"] == cap)]
    return sorted(pts, key=lambda r: r["targetG"])


METRICS = {
    "S": ("throughputS", 1, "Thông lượng chuẩn hóa $S$"),
    "coll": ("collisionRate", 100, "Tỷ lệ lượt phát va chạm (%)"),
    "delay": ("meanSuccessDelayMs", 1, "Độ trễ khung thành công (ms)"),
    "retx": ("totalRetransmissions", 1, "Số lượt truyền lại trong 5 s"),
    "loss": ("packetLossRate", 100, "Tỷ lệ mất gói (%)"),
}


MARK_GAP = 0.075          # khoảng cách tối thiểu giữa hai ký hiệu, theo phần chiều rộng trục


def thin(x, lo, hi, log, start=0.0):
    """Chọn các điểm được vẽ ký hiệu; đường nối vẫn đi qua mọi điểm số liệu."""
    pos = [(np.log(v / lo) / np.log(hi / lo)) if log else (v - lo) / (hi - lo) for v in x]
    keep = []
    for i, q in enumerate(pos):
        if x[i] < start:             # vùng các đường trùng nhau: chỉ vẽ đường
            continue
        if not keep or q - pos[keep[-1]] >= MARK_GAP:
            keep.append(i)
    return keep


def draw(ax, series, metric, tag="", xmax=5.0, step=1.0, log=False, start=0.0):
    """series: danh sách (nhãn, màu, marker, các điểm)."""
    lo = 0.028 if log else 0.0
    key, scale, title = METRICS[metric]
    handles = []
    for label, color, marker, pts in series:
        if metric == "delay":
            pts = [p for p in pts if p["totalSuccess_all"] >= MIN_FRAMES]
        pts = [p for p in pts if p["targetG"] <= xmax + 1e-9]
        x = [p["targetG"] for p in pts]
        y = np.array([p[key + "_mean"] * scale for p in pts])
        e = np.array([p[key + "_std"] * scale for p in pts])
        if metric == "delay":            # thang log: không để thanh dưới chạm 0
            e = np.vstack([np.minimum(e, y * 0.95), e])
        low, high = e if e.ndim == 2 else (e, e)
        ax.fill_between(x, y - low, y + high, color=color, alpha=0.18, linewidth=0)
        handles += ax.plot(x, y, color=color, marker=marker, label=label, markerfacecolor="white",
                           markeredgewidth=1.1, markevery=thin(x, lo, xmax, log, start))
    ax.set_title(f"{tag} {title}".strip())
    ax.set_xlabel("Tải gói mới $G$")
    if log:
        ax.set_xscale("log")
        ax.set_xlim(lo, xmax * 1.12)
        ax.xaxis.set_major_locator(FixedLocator([v for v in (0.05, 0.1, 0.2, 0.5, 1, 2, 5) if v <= xmax]))
        ax.xaxis.set_minor_locator(FixedLocator([]))
    else:
        ax.set_xlim(0, xmax * 1.02)
        ax.set_xticks(np.arange(0, xmax + 1e-9, step))
    ax.xaxis.set_major_formatter(FuncFormatter(vn))
    if metric == "delay":
        ax.set_yscale("log")
        ax.set_ylim(0.8, 3500)
        ax.yaxis.set_major_locator(FixedLocator([1, 10, 100, 1000]))
        ax.yaxis.set_minor_formatter(NullFormatter())
    elif metric in ("coll", "loss"):
        ax.set_ylim(-3, 105)
    ax.yaxis.set_major_formatter(FuncFormatter(vn))
    return handles


def save(fig, name, handles=None, labels=None, ncol=3, top=None):
    if handles:
        fig.legend(handles, labels, loc="upper center", ncol=ncol, frameon=False,
                   handletextpad=0.4, columnspacing=1.4)
    fig.tight_layout(rect=(0, 0, 1, top or 1), h_pad=1.0, w_pad=1.2)
    fig.savefig(os.path.join(OUT, name))
    plt.close(fig)


THREE = [("Pure ALOHA", "#1f77b4", "o", curve("PureAloha_Main")),
         ("Slotted ALOHA", "#e07b00", "^", curve("SlottedAloha_Main")),
         ("CSMA/CD", "#c62828", "s", curve("CsmaCd_Main"))]
RAMP = ["#e69f00", "#2e9e5b", "#1f77b4", "#7b4fb3", "#c62828"]
MARK = ["D", "s", "o", "^", "v"]
BY_N = [(f"$N = {n}$", c, m, curve("CsmaCd_CompareN", n=n) if n < 80 else curve("CsmaCd_Main"))
        for n, c, m in zip((5, 10, 20, 40, 80), RAMP, MARK)]
BY_A = [(f"$a = {vn(a)}$".replace(",", "{,}"), c, m, curve("CsmaCd_CompareA", a=a) if a > 0.01 else curve("CsmaCd_Main"))
        for a, c, m in zip((0.005, 0.05, 0.15, 0.25, 0.40), RAMP, MARK)]
BY_BEB = [(f"$E_{{\\max}} = {b}$", c, m, curve("CsmaCd_CompareBEB", cap=b) if b != 10 else curve("CsmaCd_Main"))
          for b, c, m in zip((2, 4, 5, 8, 10), RAMP, MARK)]


def two_panels(name, left, right):
    fig, ax = plt.subplots(1, 2, figsize=(WIDTH, 6.5 * CM))
    h = draw(ax[0], THREE, left, "(a)", log=True)
    draw(ax[1], THREE, right, "(b)", log=True)
    save(fig, name, h, [s[0] for s in THREE], top=0.93)


def fig_throughput():
    fig, ax = plt.subplots(1, 2, figsize=(WIDTH, 6.5 * CM))
    h = draw(ax[0], THREE, "S", "(a)")
    draw(ax[1], THREE, "S", "(b)", xmax=0.6, step=0.1)
    ax[0].set_title("(a) Toàn dải tải")
    ax[1].set_title(r"(b) Phóng to vùng $G \leq 0{,}6$")
    for i, y in enumerate((1.05, 0.66)):
        ax[i].set_ylim(-0.02, y)
        ax[i].set_ylabel("Thông lượng chuẩn hóa $S$")
    for (_, color, _, pts), xy in zip(THREE[:2], ((0.015, 0.21), (0.10, 0.34))):
        p = max(pts, key=lambda r: r["throughputS_mean"])
        ax[1].annotate(f"{p['throughputS_mean']:.3f}".replace(".", ","), (p["targetG"], p["throughputS_mean"]),
                       xytext=xy, color=color, va="center",
                       arrowprops=dict(arrowstyle="->", color=color, lw=0.7))
    p = THREE[2][3][-1]
    ax[0].annotate(f"{p['throughputS_mean']:.3f}".replace(".", ","), (p["targetG"], p["throughputS_mean"]),
                   xytext=(0, -13), textcoords="offset points", ha="right", color=THREE[2][1])
    save(fig, "fig_4_1_1_1.pdf", h, [s[0] for s in THREE], top=0.93)


def four_panels(name, series, xmax, step, log=False):
    fig, ax = plt.subplots(2, 2, figsize=(WIDTH, 11.6 * CM))
    for a, metric, tag in zip(ax.flat, ("S", "coll", "delay", "retx"), "abcd"):
        h = draw(a, series, metric, f"({tag})", xmax, step, log, start=0.45)
    ax[0, 0].set_ylim(-0.02, 1.03)
    save(fig, name, h, [s[0] for s in series], ncol=5, top=0.96)


def fig_stability():
    rows = read_csv("beb10_4_stability.csv")
    fig, ax = plt.subplots(2, 2, figsize=(WIDTH, 9.0 * CM))
    titles = ("Thông lượng chuẩn hóa $S$", "Tỷ lệ lượt phát va chạm (%)", "Độ trễ khung thành công (ms)", "Tỷ lệ mất gói (%)")
    for a, metric, tag, title in zip(ax.flat, ("S", "coll", "delay", "loss"), "abcd", titles):
        key, scale, _ = METRICS[metric]
        h = []
        for dx, dur, lab, color, hatch in ((-0.19, 18, "Đo 18 s", "#1f77b4", None), (0.19, 90, "Đo 90 s", "#f2b06b", "///")):
            pts = sorted((r for r in rows if r["window_s"] == dur), key=lambda r: r["targetG"])
            x = np.arange(len(pts))
            h.append(a.bar(x + dx, [p[key + "_mean"] * scale for p in pts], 0.36,
                           yerr=[p[key + "_std"] * scale for p in pts], color=color, hatch=hatch,
                           edgecolor="#333333", linewidth=0.5, error_kw=dict(elinewidth=0.8), label=lab))
        a.set_title(f"({tag}) {title}")
        a.set_xticks(x, [vn(p["targetG"]) for p in pts])
        a.set_xlabel("Tải gói mới $G$")
        a.grid(axis="x", visible=False)
        a.set_axisbelow(True)
        if tag == "d":
            a.set_ylim(0, 50)
        if tag == "c":
            a.set_yscale("log")
            a.set_ylim(0.8, 1000)
            a.yaxis.set_major_locator(FixedLocator([1, 10, 100, 1000]))
            a.yaxis.set_minor_formatter(NullFormatter())
        a.yaxis.set_major_formatter(FuncFormatter(vn))
    save(fig, "fig_4_1_6_1.pdf", h, ["Đo 18 s", "Đo 90 s"], ncol=2, top=0.955)


def fig_theory():
    rows = read_csv("beb10_4_theory.csv")
    fig, ax = plt.subplots(figsize=(12.0 * CM, 5.6 * CM))
    s, sd = (np.array([r[k] for r in rows]) for k in ("throughputS_mean", "throughputS_std"))
    ax.fill_between([r["normalizedA"] for r in rows], s - sd, s + sd, color="#1f77b4", alpha=0.18, linewidth=0)
    ax.plot([r["normalizedA"] for r in rows], s, color="#1f77b4", marker="o", markerfacecolor="white",
            markeredgewidth=1.1, label="Mô phỏng ở $G = 1$")
    a = np.linspace(0.01, 0.4, 200)
    ax.plot(a, 1 / (1 + 5 * a), "--", color="#c62828", label="Xấp xỉ $1/(1 + 5a)$")
    ax.set_xlabel(r"Tỷ số trễ lan truyền $a = \tau_{\max}/T_f$")
    ax.set_ylabel(r"$S$, $\eta_{\mathrm{ref}}$")
    ax.set_xlim(0, 0.41)
    ax.set_ylim(0, 1.05)
    ax.xaxis.set_major_formatter(FuncFormatter(vn))
    ax.yaxis.set_major_formatter(FuncFormatter(vn))
    ax.legend(frameon=False, loc="lower left")
    save(fig, "fig_4_2_1_1.pdf")


if __name__ == "__main__":
    fig_throughput()
    two_panels("fig_4_1_1_2.pdf", "coll", "delay")
    two_panels("fig_4_1_1_3.pdf", "retx", "loss")
    four_panels("fig_4_1_3_1.pdf", BY_N, 5.0, 1.0, log=True)
    four_panels("fig_4_1_4_1.pdf", BY_A, 5.0, 1.0, log=True)
    four_panels("fig_4_1_5_1.pdf", BY_BEB, 5.0, 1.0, log=True)
    fig_stability()
    fig_theory()
