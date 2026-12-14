"""
Step 1: Numerals (۰ ۱ ۲ ۳ ۴ ۵ ۶ ۷ ۸ ۹) Direct Comparison & Harmony Review Sheet
================================================================================
Extracts exact dot coordinates from ref_svg/manifest.json (uni06F0..uni06F9),
aligns baselines cleanly to Ndot57 Cap-Height (0..700 UPM), and renders a
direct visual comparison against:
1. Original reference image Section 03 numerals
2. Option A: r = 50 UPM (exact same dot diameter 100 as English Ndot57-Regular.otf)
3. Option B: r = 58 UPM (bolder dot-to-gap fill matching the white specimen sheet)
4. Live side-by-side harmony with English Ndot57 digits (0123456789 + ۲۲:۱۰)
"""

import json
import os
from typing import Dict, List, Set, Tuple

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MANIFEST_PATH = os.path.join(ROOT_DIR, "ref_svg", "manifest.json")
NDOT57_PATH = os.path.join(ROOT_DIR, "nothingfont", "fonts", "Ndot57-Regular.otf")
NDOT55_PATH = os.path.join(ROOT_DIR, "nothingfont", "fonts", "Ndot55-Regular.otf")
REF_IMG_PATH = r"C:/Users/Pixel/.gemini/antigravity/brain/b193bc82-0c89-428e-b309-1d0231d94854/.user_uploaded/media_1796816116357_3310736f.jpg"
OUT_PATH = os.path.join(ROOT_DIR, "preview", "step1_numerals_review.png")
ART_OUT = r"C:\Users\Pixel\.gemini\antigravity\brain\b193bc82-0c89-428e-b309-1d0231d94854\step1_numerals_review.png"


def load_font(size: int, bold: bool = False):
    p = r"C:\Windows\Fonts\consolab.ttf" if bold else r"C:\Windows\Fonts\consola.ttf"
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def load_svg_numerals(scale: float = 1.48, y_bottom_target: float = 50.0) -> Dict[str, Tuple[float, List[Tuple[float, float]]]]:
    """
    Loads uni06F0..uni06F9 from ref_svg/manifest.json and converts SVG coords (y-down)
    to standard OpenType font coords (y-up, baseline = 0, bottom dot center = y_bottom_target,
    Cap-Height top = ~700 UPM matching English Ndot57).
    """
    with open(MANIFEST_PATH, encoding="utf-8") as f:
        m = json.load(f)

    # Reference baseline in SVG for numerals 1..9: y_svg = 702.8 -> maps to y_font = y_bottom_target (50)
    SVG_BOT_Y = 702.8
    out: Dict[str, Tuple[float, List[Tuple[float, float]]]] = {}
    for g in m["glyphs"]:
        name = g.get("glyph_name", "")
        if not name.startswith("uni06F"):
            continue
        ch = g["char"]
        dots_svg = g["dots"]
        min_x = min(d[0] for d in dots_svg)
        max_x = max(d[0] for d in dots_svg)
        pts = []
        for dx, dy in dots_svg:
            fx = (dx - min_x) * scale + 100.0  # LSB matching Ndot57 (center at 100, left edge ~50)
            fy = (SVG_BOT_Y - dy) * scale + y_bottom_target
            pts.append((round(fx, 1), round(fy, 1)))
        adv = round((max_x - min_x) * scale + 200.0)
        out[ch] = (adv, pts)
    return out


def extract_font_digits(font_path: str) -> Dict[str, Tuple[float, List[Tuple[float, float]]]]:
    f = TTFont(font_path)
    cmap = f.getBestCmap()
    gs = f.getGlyphSet()
    res = {}
    for ch in "0123456789:":
        gn = cmap[ord(ch)]
        rp = RecordingPen()
        gs[gn].draw(rp)
        pts = []
        cur = []
        for op, args in rp.value:
            if op == "moveTo":
                cur = [args[0]]
            elif op in ("curveTo", "lineTo"):
                cur.extend(args)
            elif op in ("closePath", "endPath"):
                if cur:
                    cx = (min(p[0] for p in cur) + max(p[0] for p in cur)) / 2.0
                    cy = (min(p[1] for p in cur) + max(p[1] for p in cur)) / 2.0
                    pts.append((cx, cy))
        res[ch] = (gs[gn].width, pts)
    return res


def draw_font_dots(draw: ImageDraw.ImageDraw, pts: List[Tuple[float, float]], ox: float, base_y: float, upm_to_px: float, r_upm: float, color):
    r = r_upm * upm_to_px
    for fx, fy in pts:
        cx = ox + fx * upm_to_px
        cy = base_y - fy * upm_to_px
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)


def main():
    S = 2
    W, H = 2000 * S, 1620 * S
    BG = (246, 246, 243)
    CARD = (252, 252, 250)
    BORDER = (205, 205, 200)
    GRID = (235, 235, 231)
    RED = (215, 25, 33)
    INK = (16, 16, 18)
    MUTED = (100, 100, 108)

    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    f_hdr = load_font(24 * S, bold=True)
    f_sub = load_font(16 * S, bold=True)
    f_small = load_font(14 * S, bold=False)

    pad = 54 * S
    draw.text((pad, 34 * S), "STEP 1: PERSIAN NUMERALS (0-9) // EXACT SVG EXTRACTION vs REFERENCE & ENGLISH NDOT-57", font=f_hdr, fill=INK)
    draw.line([pad, 74 * S, W - pad, 74 * S], fill=INK, width=2 * S)

    # --- ROW 1: ORIGINAL REFERENCE CROP ---
    y1 = 96 * S
    draw.text((pad, y1), "1. ORIGINAL REFERENCE (FROM YOUR UPLOADED SPECIMEN SHEET)", font=f_sub, fill=RED)
    ref = Image.open(REF_IMG_PATH).convert("RGB")
    ref_crop = ref.crop((28, 801, 740, 883))
    target_w = W - 2 * pad
    target_h = int(ref_crop.height * target_w / ref_crop.width)
    ref_scaled = ref_crop.resize((target_w, target_h), Image.Resampling.BICUBIC)
    img.paste(ref_scaled, (pad, y1 + 30 * S))
    draw.rectangle([pad, y1 + 30 * S, pad + target_w, y1 + 30 * S + target_h], outline=BORDER, width=2)

    numerals = load_svg_numerals(scale=1.48, y_bottom_target=50.0)
    en55 = extract_font_digits(NDOT55_PATH)
    en57 = extract_font_digits(NDOT57_PATH)
    digits_rtl = ["۰", "۱", "۲", "۳", "۴", "۵", "۶", "۷", "۸", "۹"]  # index 0 = rightmost (matching ref!)

    def draw_numeral_strip(y_top: int, title: str, r_upm: float):
        draw.text((pad, y_top), title, font=f_sub, fill=INK)
        box_top = y_top + 30 * S
        box_h = 225 * S
        gap = 10 * S
        cw = (W - 2 * pad - 9 * gap) // 10
        upm_to_px = 0.21 * S  # 700 UPM -> 147 px height inside 225 px box!
        base_y = box_top + 186 * S
        cap_y = base_y - 700 * upm_to_px

        for idx, dch in enumerate(digits_rtl):
            x1 = W - pad - idx * (cw + gap)
            x0 = x1 - cw
            draw.rectangle([x0, box_top, x1, box_top + box_h], fill=CARD, outline=BORDER, width=2)
            # Subtle baseline & cap-height guide lines
            draw.line([x0 + 4, base_y, x1 - 4, base_y], fill=(235, 195, 195), width=2)
            draw.line([x0 + 4, cap_y, x1 - 4, cap_y], fill=(215, 225, 238), width=1)
            adv, pts = numerals[dch]
            ox = (x0 + x1) / 2.0 - (adv * upm_to_px) / 2.0
            draw_font_dots(draw, pts, ox, base_y, upm_to_px, r_upm, INK)
            draw.text((x0 + 10 * S, box_top + 8 * S), str(idx), font=f_small, fill=MUTED)
        return box_top + box_h

    # --- ROW 2: OPTION A (r = 50 UPM, Exact Ndot57 Dot Diameter) ---
    y2 = y1 + 30 * S + target_h + 36 * S
    y2_end = draw_numeral_strip(y2, "2. OPTION A: EXACT SVG NUMERALS  |  r = 50 UPM (IDENTICAL DOT SIZE TO ENGLISH NDOT-57)", r_upm=50.0)

    # --- ROW 3: OPTION B (r = 58 UPM, Bolder Reference Fill) ---
    y3 = y2_end + 34 * S
    y3_end = draw_numeral_strip(y3, "3. OPTION B: EXACT SVG NUMERALS  |  r = 58 UPM (BOLDER FILL MATCHING WHITE SPECIMEN)", r_upm=58.0)

    # --- ROW 4: DARK NOTHING OS BILINGUAL HARMONY TEST (Ndot55 & Ndot57 vs Persian ۰..۹ + ۲۲:۱۰) ---
    y4 = y3_end + 38 * S
    draw.rounded_rectangle([pad, y4, W - pad, H - 36 * S], radius=24 * S, fill=(22, 22, 25), outline=(60, 60, 68), width=2 * S)
    draw.text((pad + 34 * S, y4 + 24 * S), "4. BILINGUAL HARMONY WITH ENGLISH NDOT-55 & NDOT-57 (CAP-HEIGHT = 700 UPM, BASELINE = 0)", font=f_sub, fill=(160, 160, 170))

    upm_px = 0.118 * S
    # Sub-line A: Option A (r=50) right next to English Ndot55 (5-row matrix, r=50!)
    by_a = y4 + 190 * S
    draw.text((pad + 34 * S, by_a - 122 * S), "OPTION A (r = 50 UPM) NEXT TO ENGLISH NDOT-55 (BOTH 5-ROW MATRIX, IDENTICAL DOT DIAMETER 100 UPM):", font=f_small, fill=RED)
    draw.line([pad + 34 * S, by_a, W - pad - 34 * S, by_a], fill=(70, 28, 32), width=2)
    cur_x = pad + 44 * S
    for ch in "0123456789":
        w_u, pts = en55[ch]
        draw_font_dots(draw, pts, cur_x, by_a, upm_px, 50.0, (244, 244, 246))
        cur_x += w_u * upm_px
    cur_x += 70 * S
    for ch in "۰۱۲۳۴۵۶۷۸۹":
        w_u, pts = numerals[ch]
        draw_font_dots(draw, pts, cur_x, by_a, upm_px, 50.0, (244, 244, 246))
        cur_x += w_u * upm_px
    cur_x += 75 * S
    for ch in "۲۲:۱۰":
        w_u, pts = en55[":"] if ch == ":" else numerals[ch]
        draw_font_dots(draw, pts, cur_x, by_a, upm_px, 50.0, (255, 255, 255))
        cur_x += w_u * upm_px

    # Sub-line B: Option B (r=58) right next to English Ndot57 (r=50)
    by_b = y4 + 365 * S
    draw.text((pad + 34 * S, by_b - 122 * S), "OPTION B (r = 58 UPM) NEXT TO ENGLISH NDOT-57 (BOLDER REFERENCE WEIGHT):", font=f_small, fill=RED)
    draw.line([pad + 34 * S, by_b, W - pad - 34 * S, by_b], fill=(70, 28, 32), width=2)
    cur_x = pad + 44 * S
    for ch in "0123456789":
        w_u, pts = en57[ch]
        draw_font_dots(draw, pts, cur_x, by_b, upm_px, 50.0, (244, 244, 246))
        cur_x += w_u * upm_px
    cur_x += 70 * S
    for ch in "۰۱۲۳۴۵۶۷۸۹":
        w_u, pts = numerals[ch]
        draw_font_dots(draw, pts, cur_x, by_b, upm_px, 58.0, (244, 244, 246))
        cur_x += w_u * upm_px
    cur_x += 75 * S
    for ch in "۲۲:۱۰":
        w_u, pts = en57[":"] if ch == ":" else numerals[ch]
        draw_font_dots(draw, pts, cur_x, by_b, upm_px, 58.0 if ch != ":" else 50.0, (255, 255, 255))
        cur_x += w_u * upm_px

    final_img = img.resize((W // S, H // S), Image.Resampling.LANCZOS)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    final_img.save(OUT_PATH, "PNG")
    final_img.save(ART_OUT, "PNG")
    print("Saved:", OUT_PATH, final_img.size)


if __name__ == "__main__":
    main()
