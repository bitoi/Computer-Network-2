#!/usr/bin/env python3
"""Extract original PDF assets, compose Section 4 figures, and extract Appendix A listings."""

import os
import re
import shutil
import fitz
from PIL import Image

ROOT = r"E:\Project\Computer Network 2"
ORIG_PDF = os.path.join(ROOT, "doc", "ET4230_N07_D03_LaTeX_CSMA_khong_BEB.pdf")
FIG_DIR = os.path.join(ROOT, "figures")
LATEX_DIR = os.path.join(ROOT, "doc", "latex")
ASSETS_DIR = os.path.join(LATEX_DIR, "assets")
CODE_DIR = os.path.join(LATEX_DIR, "code")
PREVIEW_DIR = r"C:\Users\bitoi\.gemini\antigravity\brain\6052172f-a258-41b2-bbeb-5e8ec3ff6bf7\scratch\vec_previews"

os.makedirs(ASSETS_DIR, exist_ok=True)
os.makedirs(CODE_DIR, exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)

doc = fitz.open(ORIG_PDF)

# 1. Extract lossless raster images from original PDF
raster_map = [
    ("logo_hust.png", 1177),
    ("fig_3_1_1_ned.png", 27),
    ("fig_3_1_2_qtenv.png", 28),
    ("fig_4_1_4_2_studybeb.png", 82),
]
for fname, xref in raster_map:
    pix = fitz.Pixmap(doc, xref)
    if pix.n - pix.alpha > 3:  # CMYK -> RGB
        pix = fitz.Pixmap(fitz.csRGB, pix)
    out_path = os.path.join(ASSETS_DIR, fname)
    pix.save(out_path)
    print(f"Extracted raster {fname}: {pix.width}x{pix.height}")

# 2. Extract lossless vector PDF clips for all 15 Chapter 2 & 3 diagrams
# Format: (out_name, page_idx, y_min_bound, y_max_bound, x_min_bound, x_max_bound)
# Strictly computed to sit between preceding paragraph/heading and caption.
vec_specs = [
    ("vec_2_1_1.pdf",    7,  200.0, 276.0,  80.0, 560.0),
    ("vec_2_2_1_1.pdf",  7,  471.0, 592.0,  80.0, 560.0),
    ("vec_2_2_2_1.pdf",  8,  183.0, 362.0,  80.0, 560.0),
    ("vec_2_3_2_1.pdf",  9,  150.0, 330.0,  80.0, 560.0),
    ("vec_2_3_3_1.pdf", 10,  149.0, 204.0,  80.0, 560.0),
    ("vec_3_3_2_1.pdf", 16,  118.0, 472.0,  80.0, 560.0),
    ("vec_3_3_2_2.pdf", 17,   93.0, 488.0,  80.0, 560.0),
    ("vec_3_3_2_3.pdf", 18,   93.0, 488.0,  80.0, 560.0),
    ("vec_3_3_2_4.pdf", 19,   93.0, 532.0,  80.0, 560.0),
    ("vec_3_4_1_1.pdf", 20,  223.0, 333.0,  80.0, 560.0),
    ("vec_3_4_2_1.pdf", 20,  540.0, 668.0,  80.0, 560.0),
    ("vec_3_4_3_1.pdf", 21,  134.0, 205.0,  80.0, 560.0),
    ("vec_3_4_4_1.pdf", 21,  333.0, 467.0,  80.0, 560.0),
    ("vec_3_4_5_1.pdf", 22,  301.0, 436.0,  80.0, 560.0),
    ("vec_3_4_6_1.pdf", 23,  165.0, 300.0,  80.0, 560.0),
]

for fname, pno, y_lo, y_hi, x_lo, x_hi in vec_specs:
    page = doc[pno]
    # Tightly compute union of drawings and text spans strictly inside [y_lo, y_hi]
    xs, ys = [], []
    for dr in page.get_drawings():
        r = dr["rect"]
        if r.y0 >= y_lo - 2 and r.y1 <= y_hi + 2 and r.x0 >= x_lo and r.x1 <= x_hi:
            xs.extend([r.x0, r.x1])
            ys.extend([r.y0, r.y1])
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            for s in l["spans"]:
                if not s["text"].strip():
                    continue
                r = fitz.Rect(s["bbox"])
                if r.y0 >= y_lo - 2 and r.y1 <= y_hi + 2 and r.x0 >= x_lo and r.x1 <= x_hi:
                    xs.extend([r.x0, r.x1])
                    ys.extend([r.y0, r.y1])
    pad = 3.0
    clip = fitz.Rect(
        max(0, min(xs) - pad),
        max(0, min(ys) - pad),
        min(page.rect.width, max(xs) + pad),
        min(page.rect.height, max(ys) + pad),
    )
    out_doc = fitz.open()
    out_page = out_doc.new_page(width=clip.width, height=clip.height)
    out_page.show_pdf_page(out_page.rect, doc, pno, clip=clip)
    out_path = os.path.join(ASSETS_DIR, fname)
    out_doc.save(out_path)
    # Render preview PNG
    prev_pix = out_page.get_pixmap(dpi=130)
    prev_pix.save(os.path.join(PREVIEW_DIR, fname.replace(".pdf", ".png")))
    out_doc.close()
    print(f"Extracted vector {fname}: {clip.width:.1f}x{clip.height:.1f} pt from p.{pno+1} ({clip.x0:.1f},{clip.y0:.1f})-({clip.x1:.1f},{clip.y1:.1f})")

# 3. Compose Section 4 replacement figures
def load_fig(name):
    return Image.open(os.path.join(FIG_DIR, name)).convert("RGB")

def save_side_by_side(left_name, right_name, out_name, gap=30):
    a = load_fig(left_name)
    b = load_fig(right_name)
    h = max(a.height, b.height)
    canvas = Image.new("RGB", (a.width + gap + b.width, h), (255, 255, 255))
    canvas.paste(a, (0, (h - a.height) // 2))
    canvas.paste(b, (a.width + gap, (h - b.height) // 2))
    out_path = os.path.join(ASSETS_DIR, out_name)
    canvas.save(out_path, optimize=True)
    print(f"Composed 1x2 {out_name}: {canvas.width}x{canvas.height}")

def save_grid_2x2(tl_name, tr_name, bl_name, br_name, out_name, gap=30):
    imgs = [load_fig(n) for n in (tl_name, tr_name, bl_name, br_name)]
    col0_w = max(imgs[0].width, imgs[2].width)
    col1_w = max(imgs[1].width, imgs[3].width)
    row0_h = max(imgs[0].height, imgs[1].height)
    row1_h = max(imgs[2].height, imgs[3].height)
    canvas = Image.new("RGB", (col0_w + gap + col1_w, row0_h + gap + row1_h), (255, 255, 255))
    positions = [
        ((col0_w - imgs[0].width) // 2, (row0_h - imgs[0].height) // 2),
        (col0_w + gap + (col1_w - imgs[1].width) // 2, (row0_h - imgs[1].height) // 2),
        ((col0_w - imgs[2].width) // 2, row0_h + gap + (row1_h - imgs[2].height) // 2),
        (col0_w + gap + (col1_w - imgs[3].width) // 2, row0_h + gap + (row1_h - imgs[3].height) // 2),
    ]
    for im, pos in zip(imgs, positions):
        canvas.paste(im, pos)
    out_path = os.path.join(ASSETS_DIR, out_name)
    canvas.save(out_path, optimize=True)
    print(f"Composed 2x2 {out_name}: {canvas.width}x{canvas.height}")

shutil.copy2(os.path.join(FIG_DIR, "1.Thông lượng.png"), os.path.join(ASSETS_DIR, "fig_4_1_1_1.png"))
print("Copied fig_4_1_1_1.png")

save_side_by_side("2.Tỉ lệ va chạm.png", "3.Độ trễ trung bình.png", "fig_4_1_1_2.png", gap=30)
save_side_by_side("4.Số lần truyền lại.png", "5.Tỉ lệ mất gói.png", "fig_4_1_1_3.png", gap=30)

save_grid_2x2(
    "6.1.So sánh N Thông lượng.png",
    "6.2.So sánh N Tỉ lệ va chạm.png",
    "6.3.So sánh N Độ trễ trung bình.png",
    "6.4.So sánh N Số lần truyền lại.png",
    "fig_4_1_3_1.png", gap=30,
)
save_grid_2x2(
    "7.1.So sánh A Thông lượng.png",
    "7.2.So sánh A Tỉ lệ va chạm.png",
    "7.3.So sánh A Độ trễ trung bình.png",
    "7.4.So sánh A Số lần truyền lại.png",
    "fig_4_1_4_1.png", gap=30,
)

shutil.copy2(os.path.join(FIG_DIR, "8.1.Đánh giá độ ổn định 20s vs 100s.png"), os.path.join(ASSETS_DIR, "fig_4_1_5_1.png"))
print("Copied fig_4_1_5_1.png")
shutil.copy2(os.path.join(FIG_DIR, "8.2.Hiệu suất tham chiếu và thông lượng CSMA_CD theo a.png"), os.path.join(ASSETS_DIR, "fig_4_2_1_1.png"))
print("Copied fig_4_2_1_1.png")

# 4. Extract Appendix A source code from PDF pages 42-57 (0-idx 41-56)
# Reconstruct exact lines with proper indentation using span x0 positions.
code_pages_lines = []
for pno in range(41, 57):
    page = doc[pno]
    d = page.get_text("dict")
    items = []
    for b in d["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            # skip page footer
            y0 = l["bbox"][1]
            if y0 > 800:
                continue
            text = "".join(s["text"] for s in l["spans"])
            fonts = [s["font"] for s in l["spans"] if s["text"].strip()]
            is_mono = any("Courier" in f for f in fonts)
            x0 = l["bbox"][0]
            items.append((round(y0, 1), x0, is_mono, text))
    items.sort(key=lambda t: (t[0], t[1]))
    # Merge items on same baseline (y diff < 2.0)
    merged = []
    for y0, x0, is_mono, txt in items:
        if merged and abs(merged[-1][0] - y0) < 2.0 and merged[-1][2] == is_mono:
            merged[-1] = (merged[-1][0], merged[-1][1], is_mono, merged[-1][3] + txt)
        else:
            merged.append((y0, x0, is_mono, txt))
    for y0, x0, is_mono, txt in merged:
        code_pages_lines.append((pno + 1, x0, is_mono, txt))

# Split into the 5 listings based on "Listing 6.x:" markers
listings = {}
current_id = None
for pno, x0, is_mono, txt in code_pages_lines:
    s = txt.strip()
    if s.startswith("Listing 6.1:"):
        current_id = "CsmaCd.ned"
        listings[current_id] = []
        continue
    elif s.startswith("Listing 6.2:"):
        current_id = "Node.h"
        listings[current_id] = []
        continue
    elif s.startswith("Listing 6.3:"):
        current_id = "Bus.cc"
        listings[current_id] = []
        continue
    elif s.startswith("Listing 6.4:"):
        current_id = "Node.cc"
        listings[current_id] = []
        continue
    elif s.startswith("Listing 6.5:"):
        current_id = "omnetpp.ini"
        listings[current_id] = []
        continue
    elif s.startswith("A.2.") or s.startswith("A.3.") or s.startswith("A.4.") or s.startswith("A.5."):
        current_id = None
        continue
    if current_id is not None and is_mono:
        # Normalize Greek question mark U+037E -> ASCII semicolon
        clean = txt.replace("\u037e", ";").replace("\u00a0", " ").rstrip()
        # Preserve small indentation from x0 relative to base margin 85.0
        # Courier 9.6pt char width ~5.76pt
        if clean.strip():
            # Keep original leading spaces if present, or compute indent if stripped
            leading = len(clean) - len(clean.lstrip(" "))
            if leading == 0 and x0 > 89.0:
                indent_spaces = int(round((x0 - 85.0) / 5.76))
                clean = (" " * indent_spaces) + clean
        # Fix known PDF-merged [Config ...] lines inside omnetpp.ini
        if current_id == "omnetpp.ini":
            clean = re.sub(r"\s*(\[Config\s+)", r"\n\1", clean)
            clean = clean.replace('"csmacd\n"', '"csmacd"')
            clean = clean.replace('"slotted\n"', '"slotted"')
            for subline in clean.split("\n"):
                if subline.strip():
                    listings[current_id].append(subline)
        else:
            listings[current_id].append(clean)

for fname, lines in listings.items():
    content = "\n".join(lines) + "\n"
    if fname == "omnetpp.ini":
        # Clean split quotes around protocol values that wrapped in PDF
        content = content.replace('protocol =\n"csmacd\n"', 'protocol = "csmacd"')
        content = content.replace('protocol =\n"slotted\n"', 'protocol = "slotted"')
        content = content.replace('protocol = "csmacd\n"', 'protocol = "csmacd"')
        content = content.replace('protocol = "slotted\n"', 'protocol = "slotted"')
    out_path = os.path.join(CODE_DIR, fname)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)
    bad = content.count("\u037e")
    print(f"Extracted code {fname}: {len(lines)} lines, U+037E remaining={bad}")

doc.close()
print("ALL ASSETS PREPARED.")
