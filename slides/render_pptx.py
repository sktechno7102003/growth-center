"""Approximate renderer for the demo deck (no LibreOffice here): draws pictures, filled shapes
and wrapped text from the PPTX so overlaps and overflow can be checked, and writes a PDF.

Run: .venv/bin/python slides/render_pptx.py <deck.pptx> <out_dir>
"""
import io
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

deck, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
prs = Presentation(deck)
DPI = 150
EMU_IN = 914400
W, H = int(prs.slide_width / EMU_IN * DPI), int(prs.slide_height / EMU_IN * DPI)
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
UNI = "/System/Library/Fonts/SFNS.ttf"   # Arial lacks ₹ and →; SF has both


def px(v):
    return int(v / EMU_IN * DPI)


def font(size_pt, bold):
    return ImageFont.truetype(BOLD if bold else FONT, max(int(size_pt * DPI / 72 * 0.97), 6))


pages, problems = [], []
for n, slide in enumerate(prs.slides, 1):
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    for sh in slide.shapes:
        x, y, w, h = px(sh.left), px(sh.top), px(sh.width), px(sh.height)
        if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
            p = Image.open(io.BytesIO(sh.image.blob)).convert("RGB").resize((max(w, 1), max(h, 1)))
            im.paste(p, (x, y))
            continue
        if sh.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
            try:
                fill = "#" + str(sh.fill.fore_color.rgb) if sh.fill.type == 1 else None
            except Exception:
                fill = None
            line = None
            try:
                line = "#" + str(sh.line.color.rgb) if sh.line.fill.type == 1 else None
            except Exception:
                pass
            kind = str(sh.auto_shape_type)
            if "OVAL" in kind:
                d.ellipse([x, y, x + w, y + h], fill=fill, outline=line)
            elif "ARROW" in kind:
                d.polygon([(x, y + h * .25), (x + w * .6, y + h * .25), (x + w * .6, y), (x + w, y + h / 2),
                           (x + w * .6, y + h), (x + w * .6, y + h * .75), (x, y + h * .75)], fill=fill)
            else:
                d.rounded_rectangle([x, y, x + w, y + h], radius=12 if "ROUNDED" in kind else 0, fill=fill, outline=line)
        if sh.has_text_frame and sh.text_frame.text.strip():
            cy = y
            ops = []
            for para in sh.text_frame.paragraphs:
                runs = [r for r in para.runs if r.text]
                if not runs:
                    continue
                # wrap word by word across runs
                lines, cur, curw = [], [], 0
                lh = 0
                for r in runs:
                    sz = r.font.size.pt if r.font.size else 18
                    f = font(sz, bool(r.font.bold))
                    col = "#" + str(r.font.color.rgb) if r.font.color and r.font.color.type else "#000000"
                    lh = max(lh, int(sz * DPI / 72 * 1.2))
                    for part in r.text.replace("\n", " \n ").split(" "):
                        if part == "\n":
                            lines.append(cur); cur, curw = [], 0; continue
                        word = part + " "
                        wf = ImageFont.truetype(UNI, f.size) if any(ch in word for ch in "₹→≤≥“”’") else f
                        ww = d.textlength(word, font=wf)
                        if curw + ww > w + 2 and cur:
                            lines.append(cur); cur, curw = [], 0
                        cur.append((word, wf, col, ww)); curw += ww
                if cur:
                    lines.append(cur)
                for ln in lines:
                    tw = sum(s[3] for s in ln)
                    align = str(para.alignment)
                    lx = x + (w - tw) / 2 if "CENTER" in align else x
                    for word, f, col, ww in ln:
                        ops.append((lx, cy, word, f, col)); lx += ww
                    cy += lh
                cy += int(4 * DPI / 72)
            anchor_mid = "MIDDLE" in str(sh.text_frame.vertical_anchor)
            dy = max(0, (h - (cy - y - int(4 * DPI / 72))) / 2) if anchor_mid else 0
            for (ox, oy, word, f, col) in ops:
                d.text((ox, oy + dy), word, font=f, fill=col)
            if cy - y > h + 6 and not anchor_mid:
                problems.append(f"slide {n}: text overflows box '{sh.text_frame.text[:40]}' ({(cy - y) / DPI:.2f}in > {h / DPI:.2f}in)")
            if cy > H - 20 or x + w > W:
                problems.append(f"slide {n}: text past slide edge '{sh.text_frame.text[:40]}'")
    p = out / f"slide-{n:02d}.png"
    im.save(p)
    pages.append(im)

pdf = deck.with_suffix(".pdf")
pages[0].save(pdf, save_all=True, append_images=pages[1:], resolution=DPI)
print("rendered", len(pages), "slides →", out, "| pdf:", pdf)
print("\n".join(problems) or "no overflow detected")
