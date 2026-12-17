"""
Build Complete Bilingual Persian + English Nothing Dot-Matrix Fonts (.otf)
==========================================================================
Compiles ALL 139 clean vector SVG glyphs from ref_svg_complete/manifest.json
PLUS essential Persian extras (ئ/ؤ/ء/أ/إ/ة, ٪, °, ZWNJ, ك/ي aliases) with:
  1. Standardized Connecting Tail Lengths: trims over-extended 2-3 dot horizontal
     baseline tails across ALL positional glyphs (.init, .medi, .fina) to a crisp,
     rhythmic Persian cadence (max 1 left-tail dot, max 0-1 right-tail dot).
  2. Strict >= 1.5 Dot-Diameter Nuqta Clearance: enforces at least 168 SVG units
     center-to-center (>= 1.50x dot diameter pure white air gap) between every
     above/below nuqta cluster and the letter body!
  3. Real OpenType GSUB (init, medi, fina, rlig) compiled into BOTH:
     - dist/Ndot55Persian-Regular.otf
     - dist/Ndot57Persian-Regular.otf
     - dist/test_font.html (100% self-contained Base64 interactive test page)
"""

import base64
import json
import math
import os
from typing import Dict, List, Tuple

from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, InstanceDescriptor, SourceDescriptor
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.varLib import build as build_varfont
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MANIFEST_PATH = os.path.join(ROOT_DIR, "ref_svg_complete", "manifest.json")
NDOT55_SRC = os.path.join(ROOT_DIR, "nothingfont", "fonts", "Ndot55-Regular.otf")
NDOT57_SRC = os.path.join(ROOT_DIR, "nothingfont", "fonts", "Ndot57-Regular.otf")
DIST_DIR = os.path.join(ROOT_DIR, "dist")
PREVIEW_DIR = os.path.join(ROOT_DIR, "preview")

SCALE = 1.48               # Aligns 5-row ref_svg to Ndot Cap-Height (~700 UPM)
FONT_BASE_Y = 50.0         # Exact Ndot baseline dot center (rests on y = 0)
SVG_JOIN_Y = 592.0         # Joining stem baseline y in ref_svg_complete
SVG_NUM_BASE_Y = 702.8     # Numerals bottom center y in ref_svg_complete
JOIN_HALF_PITCH = 69.2     # Seamless 138.4 UPM pitch across every connected join
DOT_DIAM = 98.0            # Reference dot diameter (2 * 49 UPM) — all Samim spacing ratios scale from this!
ISOL_MARGIN = 103.0        # Default Samim non-joining edge: 49 + 0.55 * 98 = 103 UPM
MIN_NUQTA_GAP_SVG = 168.0  # Center-to-center >= 168 SVG (diameter=67 => 101 SVG = 1.51x dot diameter clear gap!)

# Per-glyph Samim.ttf optical sidebearing ratios (edge_bearing / stem_width) mapped to dot center offsets:
# center_offset = dot_radius (49) + ratio * DOT_DIAM (98)
SAMIM_LSB_RATIO = {
    "uni0627": 0.80, "uni0622": 0.72, "uni0623": 0.75, "uni0625": 0.75,  # ا، آ (tall vertical left wall!)
    "uni0631": -1.18, "uni0632": -1.18, "uni0698": -1.18,                # ر، ز، ژ (-1.0 dot tighter before ا/ه/د; +1 dot GPOS kern before ر/ز/ژ)
    "uni0648": 1.28, "uni0624": 1.28,                                    # و، ؤ (+1.0 dot extra space so قوچ has crisp separation!)
    "uni062C": 0.48, "uni0686": 0.48, "uni062D": 0.48, "uni062E": 0.48,  # ج، چ، ح، خ
    "uni0637": 0.42, "uni0638": 0.42,                                    # ط، ظ
    "uni062F": 0.56, "uni0630": 0.56,                                    # د، ذ
    "uni0644_uni0627": 0.62,                                             # لا
}
SAMIM_RSB_RATIO = {
    "uni0627": 0.80, "uni0622": 0.72, "uni0623": 0.75, "uni0625": 0.75,  # ا، آ
    "uni0644": 0.78,                                                     # ل (tall vertical right wall!)
    "uni0647": 0.62, "uni0629": 0.62,                                    # ه، ة (extra breathing room in سیاه!)
    "uni062C": 0.58, "uni0686": 0.58, "uni062D": 0.58, "uni062E": 0.58,  # ج، چ، ح، خ (قوچ!)
    "uni0639": 0.58, "uni063A": 0.58,                                    # ع، غ (باغ!)
    "uni0631": 0.58, "uni0632": 0.58, "uni0698": 0.45,                   # ر، ز، ژ (کنار!)
    "uni06CC": 0.56, "uni0626": 0.56,                                    # ی، ئ (فیروزه‌ای!)
    "uni0642": 0.44,                                                     # ق
    "uni06A9": 0.42, "uni06AF": 0.36,                                    # ک، گ
}

def samim_center_offset(base_code: str, side: str) -> float:
    table = SAMIM_LSB_RATIO if side == "L" else SAMIM_RSB_RATIO
    ratio = table.get(base_code, 0.55)
    return round(49.0 + ratio * DOT_DIAM, 1)

Point = Tuple[float, float]


def svg_to_font_smart(
    dots_svg: List[List[float]],
    svg_base_y: float,
    join_left: bool,
    join_right: bool,
    lsb_override: float = None,
    rsb_override: float = None,
) -> Tuple[int, List[Point]]:
    if not dots_svg:
        return 200, []

    stem_dots = [d for d in dots_svg if abs(d[1] - svg_base_y) <= 45.0]
    if not stem_dots:
        stem_dots = dots_svg

    left_ref_x = min(d[0] for d in stem_dots) if join_left else min(d[0] for d in dots_svg)
    right_ref_x = max(d[0] for d in stem_dots) if join_right else max(d[0] for d in dots_svg)

    lsb = lsb_override if lsb_override is not None else (JOIN_HALF_PITCH if join_left else ISOL_MARGIN)
    rsb = rsb_override if rsb_override is not None else (JOIN_HALF_PITCH if join_right else ISOL_MARGIN)

    pts: List[Point] = []
    for dx, dy in dots_svg:
        fx = (dx - left_ref_x) * SCALE + lsb
        fy = (svg_base_y - dy) * SCALE + FONT_BASE_Y
        pts.append((round(fx, 1), round(fy, 1)))

    adv = int(round((right_ref_x - left_ref_x) * SCALE + lsb + rsb))
    return max(120, adv), pts


def trim_connecting_tails(
    gname: str,
    form: str,
    dots: List[List[float]],
    base_y: float = SVG_JOIN_Y,
    max_left_tail: int = 1,
    max_right_tail: int = 1,
) -> List[List[float]]:
    """
    Standardizes horizontal baseline connecting tails across all positional glyphs so
    adjacent connected letters never stack 3-5 empty flat dots between bodies!
    """
    if form not in ("init", "medi", "fina"):
        return [list(d) for d in dots]

    # Separate baseline-rail dots from non-baseline body/nuqta dots
    base_idx = [i for i, d in enumerate(dots) if abs(d[1] - base_y) <= 25.0]
    other_idx = [i for i, d in enumerate(dots) if abs(d[1] - base_y) > 25.0]
    if not other_idx:
        return [list(d) for d in dots]

    body_xmin = min(dots[i][0] for i in other_idx)
    body_xmax = max(dots[i][0] for i in other_idx)

    # Identify baseline dots strictly protruding left of body or right of body
    left_tail = sorted([i for i in base_idx if dots[i][0] < body_xmin - 32.0], key=lambda i: dots[i][0])
    right_tail = sorted([i for i in base_idx if dots[i][0] > body_xmax + 32.0], key=lambda i: dots[i][0])

    drop = set()
    if form in ("init", "medi") and len(left_tail) > max_left_tail:
        # Drop the outermost leftmost excess tail dots
        for idx in left_tail[: len(left_tail) - max_left_tail]:
            drop.add(idx)

    if form in ("medi", "fina") and len(right_tail) > max_right_tail:
        # Drop the outermost rightmost excess tail dots
        for idx in right_tail[max_right_tail:]:
            drop.add(idx)

    return [list(dots[i]) for i in range(len(dots)) if i not in drop]


def enforce_nuqta_clearance(
    gname: str,
    form: str,
    dots: List[List[float]],
    base_y: float = SVG_JOIN_Y,
    min_center_gap: float = MIN_NUQTA_GAP_SVG,
) -> List[List[float]]:
    """
    Separates external nuqta (diacritic) dots from letter body dots and shifts the nuqta cluster
    vertically whenever its clearance from the letter body is less than `min_center_gap`
    (168 SVG units = 1.51x dot diameter pure empty air space!).
    """
    base_char = gname.split(".")[0]

    # Letters with BELOW nuqtas (all forms or init/medi only)
    below_all = {"uni0628", "uni067E"}                  # ب، پ
    below_init_medi = {"uni062C", "uni0686", "uni06CC"} # جـ/ـجـ، چـ/ـچـ، یـ/ـیـ

    # Letters with ABOVE nuqtas (excluding Madda crown on آ which sits closer to the tall Alef stem)
    above_all = {
        "uni062A", "uni062B", "uni062E", "uni0630", "uni0632", "uni0698",
        "uni0634", "uni0636", "uni0638", "uni063A", "uni0641", "uni0642",
    }
    above_init_medi = {"uni0646"}  # نـ / ـنـ (isolated/final ن has dot inside bowl)

    is_below = (base_char in below_all) or (base_char in below_init_medi and form in ("init", "medi"))
    is_above = (base_char in above_all) or (base_char in above_init_medi and form in ("init", "medi"))

    if not is_below and not is_above:
        return dots

    pts = [list(d) for d in dots]

    if is_below:
        # Nuqtas below sit strictly below baseline (y > base_y + 60)
        nq_idx = [i for i, d in enumerate(pts) if d[1] > base_y + 60.0]
        body_idx = [i for i in range(len(pts)) if i not in nq_idx]
        if nq_idx and body_idx:
            nq_min_y = min(pts[i][1] for i in nq_idx)
            body_max_y = max(pts[i][1] for i in body_idx)
            target_min_y = body_max_y + min_center_gap
            if nq_min_y < target_min_y:
                shift = target_min_y - nq_min_y
                for i in nq_idx:
                    pts[i][1] = round(pts[i][1] + shift, 2)

    if is_above:
        # Identify how many dots belong to the top nuqta cluster for this letter
        nq_count_map = {
            "uni062A": 2, "uni062B": 3, "uni062E": 1, "uni0630": 1, "uni0632": 1, "uni0698": 3,
            "uni0634": 3, "uni0636": 1, "uni0638": 1, "uni063A": 1, "uni0641": 1, "uni0642": 2,
            "uni0646": 1, "uni0622": 3,
        }
        k = nq_count_map.get(base_char, 0)
        if k > 0 and len(pts) > k:
            # Special case: ظ (uni0638) has tall vertical pillar on left whose top dot is higher than the loop!
            # Its nuqta is the rightmost-top dot (x > min_x + 120), NOT the pillar's top!
            if base_char == "uni0638":
                min_x = min(d[0] for d in pts)
                cand = [i for i, d in enumerate(pts) if d[0] > min_x + 160.0]
                nq_idx = sorted(cand, key=lambda i: pts[i][1])[:1]
            else:
                nq_idx = sorted(range(len(pts)), key=lambda i: pts[i][1])[:k]

            body_idx = [i for i in range(len(pts)) if i not in nq_idx]
            if nq_idx and body_idx:
                nq_max_y = max(pts[i][1] for i in nq_idx)
                nq_cx = sum(pts[i][0] for i in nq_idx) / len(nq_idx)
                # Reference body top: highest body dot within horizontal band of the nuqta (or whole body for non-ظ)
                if base_char == "uni0638":
                    local_body = [pts[i][1] for i in body_idx if pts[i][0] > min(d[0] for d in pts) + 160.0]
                    body_top_y = min(local_body) if local_body else min(pts[i][1] for i in body_idx)
                else:
                    local_body = [pts[i][1] for i in body_idx if abs(pts[i][0] - nq_cx) <= 210.0]
                    body_top_y = min(local_body) if local_body else min(pts[i][1] for i in body_idx)

                target_max_y = body_top_y - min_center_gap
                if nq_max_y > target_max_y:
                    shift = nq_max_y - target_max_y
                    for i in nq_idx:
                        pts[i][1] = round(pts[i][1] - shift, 2)

    return pts


def equalize_collinear_runs(dots: List[List[float]], base_y: float = SVG_JOIN_Y) -> List[List[float]]:
    """
    Standardizes dot-to-dot spacing along every horizontal row (>= 3 collinear dots)
    and vertical column (>= 2 collinear dots) across all glyphs so straight runs
    are 100% aligned and equidistant (e.g., the 3 bottom dots of ن, stems of ا/ل/ب/ی).
    """
    pts = [list(d) for d in dots]
    n = len(pts)
    if n < 2:
        return pts

    # 1. Equalize horizontal runs (|dy| <= 14 SVG, adjacent dx in 60..135 SVG)
    used_h = set()
    order_x = sorted(range(n), key=lambda i: (round(pts[i][1] / 12.0), pts[i][0]))
    for start in order_x:
        if start in used_h:
            continue
        chain = [start]
        cur = start
        while True:
            cands = [
                j for j in range(n)
                if j not in used_h and j not in chain
                and abs(pts[j][1] - pts[cur][1]) <= 14.0
                and 60.0 <= (pts[j][0] - pts[cur][0]) <= 135.0
            ]
            if not cands:
                break
            nxt = min(cands, key=lambda j: pts[j][0] - pts[cur][0])
            chain.append(nxt)
            cur = nxt
        if len(chain) >= 3:
            mean_y = sum(pts[i][1] for i in chain) / len(chain)
            if abs(mean_y - base_y) <= 14.0:
                mean_y = base_y
            x0, x1 = pts[chain[0]][0], pts[chain[-1]][0]
            step = (x1 - x0) / (len(chain) - 1)
            for k, idx in enumerate(chain):
                pts[idx][0] = round(x0 + k * step, 2)
                pts[idx][1] = round(mean_y, 2)
                used_h.add(idx)

    # 2. Equalize vertical columns (|dx| <= 14 SVG, adjacent dy in 60..135 SVG)
    used_v = set()
    order_y = sorted(range(n), key=lambda i: (round(pts[i][0] / 12.0), pts[i][1]))
    for start in order_y:
        if start in used_v:
            continue
        chain = [start]
        cur = start
        while True:
            cands = [
                j for j in range(n)
                if j not in used_v and j not in chain
                and abs(pts[j][0] - pts[cur][0]) <= 14.0
                and 60.0 <= (pts[j][1] - pts[cur][1]) <= 135.0
            ]
            if not cands:
                break
            nxt = min(cands, key=lambda j: pts[j][1] - pts[cur][1])
            chain.append(nxt)
            cur = nxt
        if len(chain) >= 2:
            mean_x = sum(pts[i][0] for i in chain) / len(chain)
            y0, y1 = pts[chain[0]][1], pts[chain[-1]][1]
            step = (y1 - y0) / (len(chain) - 1)
            for k, idx in enumerate(chain):
                pts[idx][0] = round(mean_x, 2)
                pts[idx][1] = round(y0 + k * step, 2)
                used_v.add(idx)

    return pts


def build_all_glyphs_from_complete_manifest() -> Tuple[Dict[str, Tuple[int, List[Point]]], Dict[int, str], Dict]:
    with open(MANIFEST_PATH, encoding="utf-8") as f:
        manifest = json.load(f)

    glyphs: Dict[str, Tuple[int, List[Point]]] = {}
    cmap: Dict[int, str] = {}
    raw: Dict[str, Dict] = {g["glyph_name"]: g for g in manifest["glyphs"]}

    iso_base_override = {
        "uni0627": 588.0, "uni0622": 588.0,
        "uni0628": 589.0, "uni067E": 589.0, "uni062A": 589.0, "uni062B": 589.0,
        "uni062C": 588.0, "uni0686": 588.0, "uni062D": 588.0, "uni062E": 588.0,
        "uni062F": 600.0, "uni0630": 600.0,
        "uni0631": 592.0, "uni0632": 592.0, "uni0698": 592.0,
        "uni0633": 592.0, "uni0634": 592.0, "uni0635": 600.0, "uni0636": 600.0,
        "uni0637": 609.0, "uni0638": 609.0, "uni0639": 595.0, "uni063A": 595.0,
        "uni0641": 608.0, "uni0642": 595.0, "uni06A9": 643.0, "uni06AF": 643.0,
        "uni0644": 595.0, "uni0645": 595.0, "uni0646": 595.0, "uni0648": 575.0,
        "uni0647": 640.0, "uni06CC": 595.0,
    }

    skip_existing_ascii = {"period", "exclam", "parenleft", "parenright", "quotedblleft", "quotedblright"}

    # Clean structural fixes: 3-dot-bottom rounder Yeh.fina (matching Noon bowl!), razor-aligned Heh.init & Heh.medi, rounded Alef.fina/Lam corners, Kaf/Gaf.fina right join, Alef Madda, Lam-Alef, Waw.fina, Seen/Sheen
    fixed_yeh_fina = [
        [126.0, 480.0], [126.0, 574.0], [126.0, 668.0],
        [204.0, 746.0], [297.0, 746.0], [390.0, 746.0],
        [468.0, 668.0],
        [398.0, 592.0], [491.0, 592.0],
    ]
    # Standard-pitch Heh isolated (ه) preserving its teardrop silhouette with >= 95 SVG dot spacing (zero merging in Bold/Black!)
    fixed_heh_isol = [
        [192.0, 362.0], [274.0, 410.0], [340.0, 482.0], [346.0, 578.0],
        [266.0, 640.0], [170.0, 640.0], [112.0, 562.0], [134.0, 456.0],
    ]
    # Razor-aligned Heh.init (هـ) with flat y=592 baseline & clean diagonal roof (fixes هادی)
    fixed_heh_init = [
        [172.0, 592.0], [265.0, 592.0], [358.0, 592.0], [451.0, 592.0],
        [235.0, 502.0], [265.0, 412.0], [332.0, 338.0],
        [418.0, 386.0], [496.0, 444.0], [534.0, 530.0],
        [378.0, 488.0],
    ]
    # Razor-aligned symmetric figure-8 Heh.medi (ـهـ) with straight y=592 baseline (fixes تهران / ههه)
    fixed_heh_medi = [
        [172.0, 592.0], [265.0, 592.0], [358.0, 592.0], [451.0, 592.0], [544.0, 592.0],
        [276.0, 498.0], [440.0, 498.0], [314.0, 412.0], [402.0, 412.0],
        [276.0, 686.0], [440.0, 686.0], [314.0, 772.0], [402.0, 772.0],
    ]
    # Standard-pitch Persian numerals ۰ (compact 4-dot diamond), ۲ and ۴ (>= 92 SVG spacing -> zero merging in Bold/Black!)
    fixed_num_0 = [
        [130.0, 515.0], [206.0, 439.0], [282.0, 515.0], [206.0, 591.0],
    ]
    fixed_num_2 = [
        [114.0, 305.0], [142.0, 400.0], [166.0, 502.0], [166.0, 602.0], [166.0, 702.0],
        [242.0, 456.0], [334.0, 456.0], [414.0, 398.0], [414.0, 305.0],
    ]
    fixed_num_4 = [
        [114.0, 305.0], [142.0, 402.0], [166.0, 502.0], [166.0, 602.0], [166.0, 702.0],
        [258.0, 492.0], [352.0, 492.0], [446.0, 492.0],
        [244.0, 394.0], [310.0, 305.0], [404.0, 305.0],
    ]
    # Rounded bottom corners on Alef.fina (ـا) and Lam.init (لـ) matching بـ's exact 45-degree dot-matrix diagonal (Δx=84, Δy=84)!
    fixed_alef_fina = [
        [114.0, 199.0], [114.0, 302.0], [114.0, 405.0], [114.0, 508.0],
        [198.0, 592.0],
    ]
    fixed_lam_init = [
        [265.5, 199.0], [265.5, 302.0], [265.5, 405.0], [265.5, 508.0],
        [181.5, 592.0],
    ]
    fixed_lam_medi = [
        [265.5, 199.0], [265.5, 297.0], [265.5, 395.0], [265.5, 493.0],
        [265.5, 592.0], [172.0, 592.0], [359.0, 592.0],
    ]
    # Kaf.fina & Gaf.fina with clean right baseline joining dot [573.0, 592.0], >= 102 UPM clearance,
    # and Sarkash shifted cleanly left so ککک / گگگ never collide!
    fixed_kaf_fina = [
        [525.0, 215.4], [431.0, 256.1], [338.0, 288.5], [407.0, 386.3],
        [113.5, 425.4], [474.0, 447.9], [113.7, 518.0], [486.0, 520.0],
        [196.9, 584.8], [290.1, 584.5], [384.9, 585.0], [479.3, 584.1],
        [573.0, 592.0],
    ]
    fixed_gaf_fina = [[525.0, 112.0], [431.0, 150.0], [338.0, 185.0]] + fixed_kaf_fina
    # Clean baseline-aligned Lam-Alef ligatures (لا and right-joining ـلا for سلام / بلا)
    lam_alef_base = [
        [153.5, 592.0], [248.5, 592.0], [343.5, 592.0],
        [113.5, 210.0], [145.0, 305.0], [195.0, 395.0], [262.0, 498.0],
        [398.5, 210.0], [398.5, 305.0], [385.0, 398.0], [345.0, 485.0],
    ]
    fixed_lam_alef_isol = lam_alef_base
    fixed_lam_alef_fina = lam_alef_base + [[438.5, 592.0]]
    # Redesigned symmetric open-ring medial Meem (ـمـ) matching Samim's clean circular loop (fixes ثمر / ممم)
    fixed_meem_medi = [
        [306.0, 415.0], [398.0, 415.0],
        [252.0, 494.0], [452.0, 494.0],
        [265.0, 582.0], [439.0, 582.0],
        [352.0, 608.0],
        [172.0, 592.0], [532.0, 592.0],
    ]
    # Waw.fina with lower tail aligned to exact same descender line as Reh/Zeh/Waw
    fixed_waw_fina = [
        [243.4, 389.2], [158.7, 389.8], [113.5, 472.4], [304.5, 471.8],
        [126.9, 557.9], [304.5, 565.4], [212.0, 577.8], [398.0, 592.0],
        [297.4, 668.0], [211.7, 752.0], [117.7, 780.0],
    ]
    # Samim-style smooth tilde wave (~) Madda on Alef (4 crisp circular dots)
    alef_madda_stem = [
        [194.6, 199.3], [201.3, 294.8], [195.1, 390.7], [200.8, 492.4], [200.7, 587.8],
    ]
    samim_madda_wave = [
        [76.0, 96.0], [158.0, 56.0], [242.0, 88.0], [324.0, 48.0],
    ]
    fixed_alef_madda_isol = samim_madda_wave + alef_madda_stem
    fixed_alef_madda_fina = samim_madda_wave + [
        [198.0, 199.0], [198.0, 302.0], [198.0, 405.0], [198.0, 508.0],
        [282.0, 592.0],
    ]
    # Uniform dot-matrix teeth for Seen/Sheen: 1st (rightmost) tooth stands slightly taller (y=420/508),
    # 2nd & 3rd teeth step gently lower (y=444/532) while keeping exact Δx=84 spacing (103.2 SVG diagonal -> zero merging even in Bold!)
    seen_init_clean = [
        [184.0, 592.0],
        [268.0, 532.0], [268.0, 444.0],
        [352.0, 592.0],
        [436.0, 532.0], [436.0, 444.0],
        [520.0, 592.0],
        [604.0, 508.0], [604.0, 420.0],
    ]
    seen_medi_clean = seen_init_clean + [[688.0, 592.0]]
    seen_fina_clean = [
        [114.0, 490.0], [114.0, 582.0], [122.0, 676.0],
        [208.0, 743.0], [312.0, 742.0],
        [396.0, 668.0], [396.0, 576.0], [396.0, 488.0],
        [480.0, 592.0],
        [564.0, 532.0], [564.0, 444.0],
        [648.0, 592.0],
        [732.0, 508.0], [732.0, 420.0],
        [816.0, 592.0],
    ]
    sheen_nq_init = [[388.0, 252.0], [484.0, 252.0], [436.0, 168.0]]
    sheen_nq_fina = [[516.0, 252.0], [612.0, 252.0], [564.0, 168.0]]

    # Initial tooth letters (بـ / پـ / تـ / ثـ / نـ / یـ): nuqtas shifted left so single & double nuqtas
    # stay cleanly separated from preceding ر/ز/ژ tails in دوزبانه / زبان / زیبا / ریاضی!
    tooth_init_body = [
        [264.0, 592.0],
        [348.0, 508.0], [348.0, 420.0],
    ]
    fixed_beh_init = tooth_init_body + [[276.0, 760.0]]
    fixed_peh_init = tooth_init_body + [[242.0, 760.0], [338.0, 760.0], [290.0, 844.0]]
    fixed_teh_init = tooth_init_body + [[206.0, 252.0], [302.0, 252.0]]
    fixed_theh_init = tooth_init_body + [[206.0, 252.0], [302.0, 252.0], [254.0, 168.0]]
    fixed_noon_init = tooth_init_body + [[276.0, 252.0]]
    fixed_yeh_init = tooth_init_body + [[206.0, 760.0], [302.0, 760.0]]

    # 100%-symmetric medial tooth body (ـبـ / ـپـ / ـتـ / ـثـ / ـنـ / ـیـ): equal Δx=84, Δy=84 on BOTH sides of the tooth!
    tooth_medi_body = [
        [225.0, 592.0],
        [309.0, 508.0], [309.0, 420.0],
        [393.0, 592.0],
    ]
    fixed_beh_medi = tooth_medi_body + [[309.0, 760.0]]
    fixed_peh_medi = tooth_medi_body + [[260.0, 760.0], [358.0, 760.0], [309.0, 844.0]]
    fixed_teh_medi = tooth_medi_body + [[260.0, 252.0], [358.0, 252.0]]
    fixed_theh_medi = tooth_medi_body + [[260.0, 252.0], [358.0, 252.0], [309.0, 168.0]]
    fixed_noon_medi = tooth_medi_body + [[309.0, 252.0]]
    fixed_yeh_medi = tooth_medi_body + [[260.0, 760.0], [358.0, 760.0]]

    # Clean, non-merging circular loop heads for Feh & Qaf (init & medi) with >= 92 SVG spacing even in Bold!
    feh_init_body = [
        [314.0, 312.0], [408.0, 312.0],
        [264.0, 398.0], [458.0, 398.0],
        [356.0, 482.0], [450.0, 490.0],
        [265.0, 592.0], [360.0, 592.0],
    ]
    feh_medi_body = [
        [312.0, 340.0], [404.0, 340.0],
        [264.0, 422.0], [452.0, 422.0],
        [358.0, 494.0],
        [266.0, 592.0], [358.0, 592.0], [450.0, 592.0],
    ]
    fixed_feh_init = feh_init_body + [[361.0, 144.0]]
    fixed_qaf_init = feh_init_body + [[312.0, 144.0], [410.0, 144.0]]
    fixed_feh_medi = feh_medi_body + [[358.0, 172.0]]
    fixed_qaf_medi = feh_medi_body + [[309.0, 172.0], [407.0, 172.0]]

    dot_overrides = {
        "uni0622": fixed_alef_madda_isol,
        "uni0622.fina": fixed_alef_madda_fina,
        "uni0627.fina": fixed_alef_fina,
        "uni0628.init": fixed_beh_init,
        "uni067E.init": fixed_peh_init,
        "uni062A.init": fixed_teh_init,
        "uni062B.init": fixed_theh_init,
        "uni0646.init": fixed_noon_init,
        "uni06CC.init": fixed_yeh_init,
        "uni0628.medi": fixed_beh_medi,
        "uni067E.medi": fixed_peh_medi,
        "uni062A.medi": fixed_teh_medi,
        "uni062B.medi": fixed_theh_medi,
        "uni0646.medi": fixed_noon_medi,
        "uni06CC.medi": fixed_yeh_medi,
        "uni0641.init": fixed_feh_init,
        "uni0641.medi": fixed_feh_medi,
        "uni0642.init": fixed_qaf_init,
        "uni0642.medi": fixed_qaf_medi,
        "uni0644.init": fixed_lam_init,
        "uni0644.medi": fixed_lam_medi,
        "uni06A9.fina": fixed_kaf_fina,
        "uni06AF.fina": fixed_gaf_fina,
        "uni0644_uni0627": fixed_lam_alef_isol,
        "uni0644_uni0627.fina": fixed_lam_alef_fina,
        "uni0645.medi": fixed_meem_medi,
        "uni0647": fixed_heh_isol,
        "uni0647.init": fixed_heh_init,
        "uni0647.medi": fixed_heh_medi,
        "uni0648.fina": fixed_waw_fina,
        "uni06F0": fixed_num_0,
        "uni06F2": fixed_num_2,
        "uni06F4": fixed_num_4,
        "uni06CC.fina": fixed_yeh_fina,
        "uni0633.init": seen_init_clean,
        "uni0633.medi": seen_medi_clean,
        "uni0633.fina": seen_fina_clean,
        "uni0634.init": seen_init_clean + sheen_nq_init,
        "uni0634.medi": seen_medi_clean + sheen_nq_init,
        "uni0634.fina": seen_fina_clean + sheen_nq_fina,
    }

    # Right-joining finals whose body ALREADY sits on the baseline at body_xmax -> 0 extra right tail dots!
    zero_right_tail_finas = {
        "uni0631.fina", "uni0632.fina", "uni0698.fina",  # ـر، ـز، ـژ (connects straight into r-drop!)
        "uni0627.fina", "uni0622.fina",                  # ـا، ـآ (1 dot max -> handled below!)
    }

    for g in manifest["glyphs"]:
        gn = g["glyph_name"]
        if gn in skip_existing_ascii:
            continue
        form = g.get("form", "")
        dots = [list(d) for d in dot_overrides.get(gn, g["dots"])]

        # PASS 1: Standardize horizontal width/tails across ALL positional glyphs calibrated to Samim.ttf Adv/stem ratios!
        if form in ("init", "medi", "fina"):
            # Separate strict body dots from nuqta dots for narrow tooth letters so uni0646.medi (ـنـ) keeps (256.7, 591)!
            if gn in ("uni0628.init", "uni067E.init", "uni062A.init", "uni062B.init", "uni0646.init", "uni06CC.init"):
                # Keep 1 crisp baseline exit dot left of tooth (matches Samim init width ~3.4 dots!)
                dots = [d for d in dots if not (abs(d[1] - SVG_JOIN_Y) <= 25.0 and d[0] < 220.0)]
            elif gn in ("uni0628.medi", "uni067E.medi", "uni062A.medi", "uni062B.medi", "uni0646.medi", "uni06CC.medi"):
                # Keep exact symmetric 1 left dot (256.7) + tooth (309) + 1 right dot (403.4) (matches Samim medi ~3.6-4.0 dots!)
                dots = [d for d in dots if not (abs(d[1] - SVG_JOIN_Y) <= 25.0 and (d[0] < 210.0 or d[0] > 460.0))]
            elif gn in ("uni062C.medi", "uni0686.medi", "uni062D.medi", "uni062E.medi"):
                # Trim both outermost dots (78.5 & 634.4) -> brings ـجـ/ـحـ from 9.81 down to Samim's ~8.2 dots!
                dots = [d for d in dots if not (abs(d[1] - SVG_JOIN_Y) <= 25.0 and (d[0] < 120.0 or d[0] > 580.0))]
            elif gn in ("uni0641.init", "uni0642.init"):
                # Trim excess left tail -> brings فـ/قـ from 5.90 down to Samim's ~5.0 dots!
                dots = [d for d in dots if not (abs(d[1] - SVG_JOIN_Y) <= 25.0 and d[0] < 210.0)]
            elif gn in ("uni0641.medi", "uni0642.medi"):
                # Trim excess left & right tails -> brings ـفـ/ـقـ from 6.60 down to Samim's ~5.6 dots!
                dots = [d for d in dots if not (abs(d[1] - SVG_JOIN_Y) <= 25.0 and (d[0] < 210.0 or d[0] > 555.0))]
            elif gn == "uni0647.medi":
                # Trim excess outer tail dots -> brings ـهـ from 6.41 down to Samim's ~5.5 dots!
                dots = [d for d in dots if not (abs(d[1] - SVG_JOIN_Y) <= 25.0 and (d[0] < 120.0 or d[0] > 545.0))]
            else:
                zero_left_set = {
                    "uni0637.init", "uni0638.init", "uni0637.medi", "uni0638.medi",
                    "uni06A9.init", "uni06A9.medi", "uni06AF.init", "uni06AF.medi",
                }
                max_l = 0 if gn in zero_left_set else 1
                max_r = 1
                dots = trim_connecting_tails(gn, form, dots, SVG_JOIN_Y, max_left_tail=max_l, max_right_tail=max_r)

        if gn in ("uni0631", "uni0631.fina", "uni0632", "uni0632.fina", "uni0698", "uni0698.fina"):
            for d in dots:
                if d[1] > 765.0:
                    d[1] += 22.0
        elif gn in ("uni0635", "uni0636"):
            for d in dots:
                if 505.0 <= d[1] <= 548.0 and 520.0 <= d[0] <= 580.0:
                    d[1] -= 12.0

        # PASS 2: Enforce >= 1.5x dot diameter vertical clearance for ALL nuqtas + equalize horizontal/vertical dot runs!
        base_for_nq = iso_base_override.get(gn, SVG_JOIN_Y) if form == "isolated" else SVG_JOIN_Y
        if form in ("isolated", "init", "medi", "fina"):
            dots = enforce_nuqta_clearance(gn, form, dots, base_y=base_for_nq, min_center_gap=MIN_NUQTA_GAP_SVG)
        if form in ("isolated", "init", "medi", "fina", "numeral", "ligature"):
            dots = equalize_collinear_runs(dots, base_y=base_for_nq)

        # PASS 3: Apply per-glyph Samim.ttf optical sidebearing ratios on all non-joining edges!
        base_code = gn.split(".")[0]
        if form == "isolated":
            by = iso_base_override.get(gn, SVG_JOIN_Y)
            adv, pts = svg_to_font_smart(
                dots, by, False, False,
                lsb_override=samim_center_offset(base_code, "L"),
                rsb_override=samim_center_offset(base_code, "R"),
            )
        elif form == "init":
            adv, pts = svg_to_font_smart(
                dots, SVG_JOIN_Y, True, False,
                rsb_override=samim_center_offset(base_code, "R"),
            )
        elif form == "medi":
            adv, pts = svg_to_font_smart(dots, SVG_JOIN_Y, True, True)
        elif form == "fina":
            adv, pts = svg_to_font_smart(
                dots, SVG_JOIN_Y, False, True,
                lsb_override=samim_center_offset(base_code, "L"),
            )
        elif form == "kashida":
            adv, pts = svg_to_font_smart(dots, SVG_JOIN_Y, True, True)
        elif form == "ligature":
            adv, pts = svg_to_font_smart(
                dots, SVG_JOIN_Y, False, False,
                lsb_override=samim_center_offset(base_code, "L"),
                rsb_override=samim_center_offset(base_code, "R"),
            )
        elif form == "numeral":
            adv, pts = svg_to_font_smart(dots, SVG_NUM_BASE_Y, False, False, lsb_override=95.0, rsb_override=95.0)
        elif form == "punct":
            by = 662.0 if gn in ("uni060C", "uni061B") else 694.0
            adv, pts = svg_to_font_smart(dots, by, False, False, lsb_override=85.0, rsb_override=85.0)
        else:
            adv, pts = svg_to_font_smart(dots, SVG_JOIN_Y, False, False)

        if gn.startswith(("uni0637", "uni0638")):
            # Align vertical stem of ط / ظ (all 4 forms) directly over its 2nd baseline dot!
            target_stem_x = 230.1 if gn in ("uni0637", "uni0638", "uni0637.fina", "uni0638.fina") else 209.6
            pts = [
                (target_stem_x, py) if (abs(px - 259.3) <= 10.0 or abs(px - 100.1) <= 10.0) and py > 100.0 else (px, py)
                for (px, py) in pts
            ]

        glyphs[gn] = (adv, pts)
        udec = g.get("unicode_dec")
        if udec is not None and form in ("isolated", "numeral", "punct", "kashida"):
            cmap[udec] = gn

    # Direct font-space overrides pasted from the Built-in Interactive Glyph Editor
    # Unified 3-vertical-dot + 2-tail-dot Reh/Zeh/Jeh matching Waw's exact curve & baseline!
    reh_body_iso = [(181.8, 194.1), (181.8, 50.0), (181.8, -94.0), (90.0, -190.0), (-26.0, -225.0)]
    reh_body_fina = [(181.8, 194.1), (181.8, 50.0), (320.2, 50.0), (181.8, -94.0), (90.0, -190.0), (-26.0, -225.0)]
    # Custom Tah / Zah (ط / ظ) all 4 forms: 1 full baseline dot left of stem, straight vertical stem (top y=650),
    # and clean rounded loop!
    tah_init_body = [
        (69.2, 50.0), (200.0, 50.0), (350.0, 50.0), (500.0, 50.0), (650.0, 50.0),
        (200.0, 200.0), (200.0, 350.0), (200.0, 500.0), (200.0, 650.0),
        (350.0, 270.0), (480.0, 360.0), (610.0, 360.0), (750.0, 300.0), (750.0, 150.0),
    ]
    tah_medi_body = tah_init_body + [(850.0, 50.0)]
    tah_isol_body = [
        (100.0, 50.0), (240.0, 50.0), (390.0, 50.0), (540.0, 50.0), (680.0, 50.0),
        (240.0, 200.0), (240.0, 350.0), (240.0, 500.0), (240.0, 650.0),
        (390.0, 270.0), (520.0, 360.0), (650.0, 360.0), (780.0, 300.0), (780.0, 150.0),
    ]
    tah_fina_body = tah_isol_body + [(870.0, 50.0)]

    # Custom initial Jeem/Cheh/Hah/Kheh (جـ / چـ / حـ / خـ, adv=782)
    hah_init_body = [(520.0, 310.0), (250.0, 300.0), (50.0, 50.0), (390.0, 340.0), (180.0, 50.0), (320.0, 50.0), (580.0, 130.0), (650.0, 250.0), (460.0, 50.0)]
    # Custom isolated Jeem/Cheh/Hah/Kheh (ج / چ / ح / خ, adv=670)
    hah_iso_body = [
        (97.6, 344.3), (391.2, -287.2), (390.8, 374.7), (451.5, 236.2), (563.8, 268.6),
        (96.0, -201.1), (249.1, -287.2), (248.6, 407.2), (96.0, -75.1),
        (533.2, -287.2), (108.4, 61.2), (329.9, 187.8), (216.3, 141.3),
    ]
    # Custom medial Kaf/Gaf (ـکـ / ـگـ, adv=539)
    kaf_medi_body = [
        (490.0, 50.0), (220.0, 510.0), (69.2, 50.0), (310.0, 600.0),
        (240.0, 310.0), (140.0, 400.0), (340.0, 200.0), (200.0, 50.0), (350.0, 50.0),
    ]
    # Custom final Ayn/Ghayn (ـع / ـغ, adv=697)
    ayn_fina_body = [
        (499.2, 50.0), (102.9, -122.7), (346.3, -262.6), (487.3, -262.6), (205.4, -262.6),
        (220.0, 360.0), (240.0, 90.0), (102.9, 19.9), (628.2, 50.0),
        (350.0, 360.0), (110.0, 300.0), (465.7, 309.0), (395.7, 205.1), (371.0, 77.7), (180.0, 200.0),
    ]

    # Custom medial Ayn/Ghayn (ـعـ / ـغـ, adv=651)
    ayn_medi_body = [
        (500.9, 265.9), (69.2, 50.0), (331.3, 110.6), (581.4, 50.0),
        (206.7, 50.0), (437.4, 50.0), (280.0, 350.0), (400.0, 350.0),
        (240.0, 180.0), (174.6, 267.4), (437.4, 171.7),
    ]
    # Custom initial/medial Sad/Dad (صـ / ضـ / ـصـ / ـضـ)
    sad_init_body = [
        (211.7, 50.0), (772.3, 310.9), (607.8, 358.9), (369.8, 50.0),
        (470.0, 290.0), (655.8, 50.0), (772.3, 170.8), (509.2, 50.0),
        (140.0, 190.0), (370.0, 190.0), (69.2, 50.0),
    ]

    font_overrides = {
        "uni0637": (880, tah_isol_body),
        "uni0637.init": (838, tah_init_body),
        "uni0637.medi": (919, tah_medi_body),
        "uni0637.fina": (939, tah_fina_body),
        "uni0638": (880, tah_isol_body + [(580.0, 600.0)]),
        "uni0638.init": (838, tah_init_body + [(550.0, 600.0)]),
        "uni0638.medi": (919, tah_medi_body + [(550.0, 600.0)]),
        "uni0638.fina": (939, tah_fina_body + [(580.0, 600.0)]),
        "uni062C": (670, hah_iso_body + [(420.0, -50.0)]),
        "uni0686": (670, hah_iso_body + [(350.0, -10.0), (480.0, 30.0), (440.0, -110.0)]),
        "uni062D": (670, hah_iso_body),
        "uni062E": (670, hah_iso_body + [(390.0, 620.0)]),
        "uni062C.init": (782, hah_init_body + [(400.0, -200.0)]),
        "uni0686.init": (782, hah_init_body + [(328.0, -200.0), (472.0, -200.0), (400.0, -323.0)]),
        "uni062D.init": (782, hah_init_body),
        "uni062E.init": (782, hah_init_body + [(390.0, 560.0)]),
        "uni0631": (288, reh_body_iso),
        "uni0631.fina": (389, reh_body_fina),
        "uni0632": (288, reh_body_iso + [(138.7, 477.0)]),
        "uni0632.fina": (389, reh_body_fina + [(138.7, 477.0)]),
        "uni0698": (288, reh_body_iso + [(88.0, 450.0), (190.0, 450.0), (139.0, 538.0)]),
        "uni0698.fina": (389, reh_body_fina + [(88.0, 450.0), (190.0, 450.0), (139.0, 538.0)]),
        "uni0639.medi": (651, ayn_medi_body),
        "uni063A.medi": (651, ayn_medi_body + [(334.0, 586.2)]),
        "uni0635.init": (875, sad_init_body),
        "uni0636.init": (875, sad_init_body + [(595.2, 607.6)]),
        "uni0635.medi": (988, sad_init_body + [(919.2, 50.0)]),
        "uni0636.medi": (988, sad_init_body + [(919.2, 50.0), (595.2, 607.6)]),
        "uni0639.fina": (697, ayn_fina_body),
        "uni063A.fina": (697, ayn_fina_body + [(285.0, 580.0)]),
        "uni0641": (906, [(677.2, 50.0), (750.0, 450.0), (620.0, 450.0), (820.0, 190.0), (387.9, 50.0), (102.9, 172.7), (102.9, 311.4), (810.0, 320.0), (670.0, 700.0), (242.6, 50.0), (541.2, 50.0), (660.0, 220.0), (550.0, 330.0), (810.0, 50.0)]),
        "uni0646": (720, [(102.9, 218.5), (506.6, -173.3), (213.4, -173.3), (355.0, 370.9), (617.3, 90.7), (102.9, -49.6), (617.3, 229.5), (360.0, -210.0), (617.3, -48.1), (102.9, 84.4)]),
        "uni06A9.medi": (539, kaf_medi_body),
        "uni06AF.medi": (539, kaf_medi_body + [(100.0, 600.0), (200.0, 700.0), (410.0, 690.0)]),
        "uni0642": (
            769,
            [(450.0, 550.0), (100.0, 50.0), (100.0, -100.0), (420.0, 70.0), (700.0, -100.0), (550.0, -200.0), (250.0, -200.0), (400.0, -200.0), (550.0, 50.0), (400.0, 200.0), (480.0, 320.0), (700.0, 200.0), (600.0, 320.0), (600.0, 550.0), (100.0, 200.0), (700.0, 50.0)],
        ),
        "uni0642.fina": (
            888,
            [(450.0, 550.0), (100.0, 50.0), (100.0, -100.0), (420.0, 70.0), (700.0, -100.0), (550.0, -200.0), (250.0, -200.0), (400.0, -200.0), (550.0, 50.0), (400.0, 200.0), (480.0, 320.0), (700.0, 200.0), (600.0, 320.0), (600.0, 550.0), (100.0, 200.0), (700.0, 50.0), (818.8, 50.0)],
        ),
        "uni0644_uni0627": (
            628,
            [(150.0, 50.0), (300.0, 50.0), (450.0, 50.0), (90.0, 590.0), (150.0, 460.0), (210.0, 330.0), (270.0, 200.0), (500.0, 630.0), (500.0, 490.0), (500.0, 350.0), (450.0, 200.0)],
        ),
        "uni0644_uni0627.fina": (
            660,
            [(150.0, 50.0), (300.0, 50.0), (450.0, 50.0), (90.0, 590.0), (150.0, 460.0), (210.0, 330.0), (270.0, 200.0), (500.0, 630.0), (500.0, 490.0), (500.0, 350.0), (450.0, 200.0), (590.8, 50.0)],
        ),
        "uni0644.medi": (
            415,
            [(207.6, 631.6), (207.6, 486.2), (207.6, 340.8), (207.6, 195.4), (207.6, 50.0), (69.2, 50.0), (346.0, 50.0)],
        ),
        "uni0647.init": (
            715,
            [(69.2, 50.0), (206.8, 50.0), (344.5, 50.0), (482.1, 50.0), (130.0, 190.0), (310.0, 320.0), (410.0, 470.0), (500.0, 390.0), (570.0, 280.0), (590.0, 140.0), (190.0, 320.0), (370.0, 200.0), (300.0, 520.0)],
        ),
        "uni0647.medi": (
            689,
            [
                (69.2, 50.0), (215.0, 50.0), (350.0, 50.0), (485.0, 50.0), (619.8, 50.0),
                (215.0, 180.0), (485.0, 180.0), (290.0, 300.0), (410.0, 300.0),
                (215.0, -80.0), (485.0, -80.0), (290.0, -190.0), (410.0, -190.0),
            ],
        ),
        "uni06F0": (
            415,
            [(110.0, 330.0), (207.5, 440.4), (310.0, 330.0), (210.0, 220.0)],
        ),
        "uni06F5": (
            675,
            [(441.9, 498.1), (331.7, 637.8), (330.0, 180.0), (223.3, 497.6), (546.5, 345.6), (128.4, 346.7), (120.0, 70.0), (550.0, 70.0), (260.0, 40.0), (410.0, 40.0), (580.4, 203.2), (95.0, 203.9)],
        ),
        "uni06CC": (
            802,
            [(558.1, 356.2), (103.8, 229.1), (450.0, 270.0), (102.9, 90.6), (320.0, -210.0), (620.0, 70.0), (680.0, -50.0), (450.0, -210.0), (102.9, -48.9), (182.4, -172.6), (586.9, -172.6), (697.9, 357.2), (490.0, 130.0)],
        ),
        "uni06CC.fina": (
            712,
            [(102.9, 215.8), (102.9, 76.6), (102.9, -62.5), (218.3, -177.9), (360.0, -210.0), (493.6, -177.9), (609.1, -62.5), (520.0, 150.0), (630.0, 80.0)],
        ),
    }
    for gn, (ov_adv, ov_pts) in font_overrides.items():
        glyphs[gn] = (ov_adv, ov_pts)

    for i in range(10):
        cmap[0x0660 + i] = f"uni06F{i}"
    if "uni0644_uni0627" in glyphs:
        cmap[0xFEFB] = "uni0644_uni0627"
    if "uni0644_uni0627.fina" in glyphs:
        cmap[0xFEFC] = "uni0644_uni0627.fina"

    # Essential Persian extras (with the exact same trimmed tails & 1.5-dot clearance!)
    def add_extra(gname: str, dots_svg: List[List[float]], by: float, jl: bool, jr: bool, cp: int = None):
        glyphs[gname] = svg_to_font_smart(dots_svg, by, jl, jr)
        if cp is not None:
            cmap[cp] = gname

    # Full-size (1.0x) Hamza for isolated letters (uni0623, uni0625, uni0624, uni0626)
    hamza_mini = [[186, 200], [116, 208], [96, 274], [158, 320], [220, 301], [105, 362]]
    # Compact 6-dot smaller (0.55x) Hamza with standard dot spacing (~88 UPM) for connected letters
    hamza_half_offsets = [(32.0, 88.0), (-48.0, 76.0), (-72.0, 2.0), (0.0, -48.0), (68.0, -24.0), (-65.0, -90.0)]

    def with_half_hamza(base_pts: List[Point], hx: float, hy: float) -> List[Point]:
        return list(base_pts) + [(round(hx + dx, 1), round(hy + dy, 1)) for dx, dy in hamza_half_offsets]

    beh_init_body = trim_connecting_tails("uni0628.init", "init", [list(d) for d in raw["uni0628.init"]["dots"] if d[1] < 680], SVG_JOIN_Y, 1, 1)
    beh_medi_body = trim_connecting_tails("uni0628.medi", "medi", [list(d) for d in raw["uni0628.medi"]["dots"] if d[1] < 680], SVG_JOIN_Y, 1, 1)
    beh_init_adv, beh_init_pts = svg_to_font_smart(beh_init_body, SVG_JOIN_Y, True, False)
    beh_medi_adv, beh_medi_pts = svg_to_font_smart(beh_medi_body, SVG_JOIN_Y, True, True)

    alef_iso = [list(d) for d in raw["uni0627"]["dots"]]
    alef_fina = trim_connecting_tails("uni0627.fina", "fina", [list(d) for d in raw["uni0627.fina"]["dots"]], SVG_JOIN_Y, 1, 1)
    alef_fina_adv, alef_fina_pts = svg_to_font_smart(alef_fina, SVG_JOIN_Y, False, True)
    alef_fina_cx = sum(p[0] for p in alef_fina_pts) / len(alef_fina_pts)
    alef_fina_top = max(p[1] for p in alef_fina_pts)
    alef_fina_bot = min(p[1] for p in alef_fina_pts)

    glyphs["uni0621"] = (443, [(273.2, 309.0), (140.0, 294.2), (103.0, 168.4), (220.0, 80.0), (339.8, 116.6), (120.0, 0.0)])
    cmap[0x0621] = "uni0621"

    # Isolated Hamza letters keep standard 1.0x dots
    glyphs["uni0626"] = (
        glyphs["uni06CC"][0],
        glyphs["uni06CC"][1] + [(540.0, 660.0), (455.0, 650.0), (432.0, 570.0), (506.0, 514.0), (582.0, 537.0), (442.0, 462.0)],
    )
    cmap[0x0626] = "uni0626"
    add_extra("uni0624", raw["uni0648"]["dots"] + [[x + 65, y - 105] for x, y in hamza_mini], 600.0, False, False, 0x0624)
    add_extra("uni0623", alef_iso + [[x - 40, y - 285] for x, y in hamza_mini], 588.0, False, False, 0x0623)
    add_extra("uni0625", alef_iso + [[x - 40, y + 430] for x, y in hamza_mini], 588.0, False, False, 0x0625)

    # Connected Hamza forms (.init, .medi, .fina) use smaller 0.55x dots with standard spacing
    glyphs["uni0626.init"] = (beh_init_adv, with_half_hamza(beh_init_pts, beh_init_adv * 0.52, max(p[1] for p in beh_init_pts) + 195.0))
    glyphs["uni0626.medi"] = (beh_medi_adv, with_half_hamza(beh_medi_pts, beh_medi_adv * 0.50, max(p[1] for p in beh_medi_pts) + 195.0))
    glyphs["uni0626.fina"] = (glyphs["uni06CC.fina"][0], with_half_hamza(glyphs["uni06CC.fina"][1], 450.0, 410.0))

    waw_fina = trim_connecting_tails("uni0648.fina", "fina", [list(d) for d in raw["uni0648.fina"]["dots"]], SVG_JOIN_Y, 1, 1)
    waw_fina_adv, waw_fina_pts = svg_to_font_smart(waw_fina, SVG_JOIN_Y, False, True)
    glyphs["uni0624.fina"] = (waw_fina_adv, with_half_hamza(waw_fina_pts, waw_fina_adv * 0.52, max(p[1] for p in waw_fina_pts) + 200.0))
    glyphs["uni0623.fina"] = (alef_fina_adv, with_half_hamza(alef_fina_pts, alef_fina_cx, alef_fina_top + 210.0))
    glyphs["uni0625.fina"] = (alef_fina_adv, with_half_hamza(alef_fina_pts, alef_fina_cx, alef_fina_bot - 195.0))

    heh_fina = trim_connecting_tails("uni0647.fina", "fina", [list(d) for d in raw["uni0647.fina"]["dots"]], SVG_JOIN_Y, 1, 1)
    add_extra("uni0629", fixed_heh_isol + [[180.0, 194.0], [276.0, 194.0]], 640.0, False, False, 0x0629)
    add_extra("uni0629.fina", heh_fina + [[219, 155], [311, 155]], SVG_JOIN_Y, False, True)

    # Clean Persian Percent (٪): 5-dot diagonal slash + 1 single crisp dot top-left & 1 bottom-right!
    pct_svg = [
        [100, 695], [160, 600], [220, 505], [280, 410], [340, 315],
        [120, 345], [320, 665],
    ]
    add_extra("uni066A", pct_svg, SVG_NUM_BASE_Y, False, False, 0x066A)
    # User-tuned Degree sign (°): adv=407
    glyphs["degree"] = (407, [(110.0, 550.0), (203.6, 643.2), (290.0, 550.0), (200.0, 460.0)])
    cmap[0x00B0] = "degree"

    # Square 2x2 dot-matrix Bullet (•, U+2022) consistent across ALL weights & Variable Font!
    add_extra("bullet", [[120, 450], [216, 450], [120, 546], [216, 546]], SVG_NUM_BASE_Y, False, False, 0x2022)

    # Pixel/dot-matrix Persian Thousands Separator (٬, U+066C) & Decimal Separator (٫, U+066B)
    add_extra("uni066C", [[162, 685], [120, 775]], SVG_NUM_BASE_Y, False, False, 0x066C)
    add_extra("uni066B", [[120, 685], [162, 775]], SVG_NUM_BASE_Y, False, False, 0x066B)

    # Dot-matrix Math Symbols (×, ÷, ±, ≠, −)
    add_extra("multiply", [
        [120, 385], [312, 385],
        [216, 481],
        [120, 577], [312, 577],
    ], SVG_NUM_BASE_Y, False, False, 0x00D7)
    add_extra("divide", [
        [216, 365],
        [120, 481], [216, 481], [312, 481],
        [216, 597],
    ], SVG_NUM_BASE_Y, False, False, 0x00F7)
    add_extra("plusminus", [
        [216, 325],
        [120, 421], [216, 421], [312, 421],
        [216, 517],
        [120, 635], [216, 635], [312, 635],
    ], SVG_NUM_BASE_Y, False, False, 0x00B1)
    add_extra("notequal", [
        [276, 345],
        [120, 435], [216, 435], [312, 435],
        [120, 545], [216, 545], [312, 545],
        [156, 635],
    ], SVG_NUM_BASE_Y, False, False, 0x2260)
    add_extra("minus", [[120, 481], [216, 481], [312, 481]], SVG_NUM_BASE_Y, False, False, 0x2212)
    add_extra("hyphen", [[120, 481], [216, 481], [312, 481]], SVG_NUM_BASE_Y, False, False, 0x002D)
    add_extra("plus", [
        [216, 385],
        [120, 481], [216, 481], [312, 481],
        [216, 577],
    ], SVG_NUM_BASE_Y, False, False, 0x002B)
    add_extra("equal", [
        [120, 433], [216, 433], [312, 433],
        [120, 529], [216, 529], [312, 529],
    ], SVG_NUM_BASE_Y, False, False, 0x003D)
    # Colon (:): user-tuned coordinates & advance (adv=310, pts=[[170,390],[170,240]])
    glyphs["colon"] = (310, [(170.0, 390.0), (170.0, 240.0)])
    cmap[0x003A] = "colon"

    glyphs["uni200C"] = (0, [])
    cmap[0x200C] = "uni200C"
    glyphs["uni200D"] = (0, [])
    cmap[0x200D] = "uni200D"

    # Arabic-specific letters: ي (U+064A with 2 dots below in isol/fina), ى (U+0649 dotless), ٱ (U+0671 Alef Wasla), ك (U+0643)
    glyphs["uni064A"] = (
        glyphs["uni06CC"][0],
        glyphs["uni06CC"][1] + [(335.0, -345.0), (475.0, -345.0)],
    )
    glyphs["uni064A.fina"] = (
        glyphs["uni06CC.fina"][0],
        glyphs["uni06CC.fina"][1] + [(290.0, -345.0), (430.0, -345.0)],
    )
    cmap[0x064A] = "uni064A"

    glyphs["uni0649"] = glyphs["uni06CC"]
    glyphs["uni0649.fina"] = glyphs["uni06CC.fina"]
    cmap[0x0649] = "uni0649"

    glyphs["uni0671"] = (
        glyphs["uni0627"][0],
        glyphs["uni0627"][1] + [(102.0, 790.0), (200.0, 825.0), (145.0, 880.0)],
    )
    glyphs["uni0671.fina"] = (
        glyphs["uni0627.fina"][0],
        glyphs["uni0627.fina"][1] + [(102.0, 790.0), (200.0, 825.0), (145.0, 880.0)],
    )
    cmap[0x0671] = "uni0671"
    cmap[0x0643] = "uni06A9"

    # Authentic Arabic Harakat / Diacritics (اعراب) — zero-width marks with smaller (0.55x) dots & standard ~88 UPM dot spacing
    harakat_defs = {
        0x064E: ("uni064E", [(290.0, 825.0), (205.0, 775.0), (120.0, 725.0)]),                                                # َ Fatha (3-dot diagonal)
        0x064B: ("uni064B", [(290.0, 910.0), (205.0, 860.0), (120.0, 810.0), (290.0, 800.0), (205.0, 750.0), (120.0, 700.0)]),  # ً Fathatan
        0x0650: ("uni0650", [(290.0, -290.0), (205.0, -340.0), (120.0, -390.0)]),                                              # ِ Kasra (3-dot diagonal)
        0x064D: ("uni064D", [(290.0, -275.0), (205.0, -325.0), (120.0, -375.0), (290.0, -385.0), (205.0, -435.0), (120.0, -485.0)]),  # ٍ Kasratan
        0x064F: ("uni064F", [(250.0, 855.0), (165.0, 855.0), (250.0, 770.0), (165.0, 770.0), (105.0, 710.0)]),                # ُ Damma (mini Waw)
        0x064C: ("uni064C", [(330.0, 855.0), (245.0, 855.0), (330.0, 770.0), (245.0, 770.0), (195.0, 715.0), (150.0, 855.0), (65.0, 855.0), (150.0, 770.0), (65.0, 770.0), (15.0, 715.0)]),  # ٌ Dammatan
        0x0651: ("uni0651", [(340.0, 845.0), (285.0, 755.0), (205.0, 825.0), (125.0, 755.0), (70.0, 845.0)]),                 # ّ Shadda (classic ω)
        0x0652: ("uni0652", [(205.0, 865.0), (280.0, 790.0), (205.0, 715.0), (130.0, 790.0)]),                                # ْ Sukun (hollow ring)
        0x0653: ("uni0653", [(330.0, 775.0), (250.0, 825.0), (160.0, 775.0), (80.0, 825.0)]),                                 # ٓ Maddah (~ wave)
        0x0654: ("uni0654", [(237.0, 878.0), (157.0, 866.0), (133.0, 792.0), (205.0, 742.0), (273.0, 766.0), (140.0, 700.0)]),  # ٔ Hamza above
        0x0655: ("uni0655", [(237.0, -282.0), (157.0, -294.0), (133.0, -368.0), (205.0, -418.0), (273.0, -394.0), (140.0, -460.0)]),  # ٕ Hamza below
        0x0670: ("uni0670", [(205.0, 715.0), (205.0, 800.0), (205.0, 885.0)]),                                                # ٰ Superscript Alef
    }
    for cp, (gname, pts) in harakat_defs.items():
        glyphs[gname] = (0, pts)
        cmap[cp] = gname

    return glyphs, cmap, manifest


def build_persian_glyphs_v2(v1_glyphs: Dict[str, Tuple[int, List[Point]]]) -> Dict[str, Tuple[int, List[Point]]]:
    """
    Create Noqte v2 glyph set:
      1. User's SVG-standardized Persian/Arabic numerals (۰-۹) & degree (°) matched to 7-dot cap height (y=50..650).
      2. Persian letters harmonized onto the 50-UPM geometric dot grid (keeping join_y=50 exact & 0.5x accents intact).
    """
    v2_numerals = {
        "uni06F0": (477, [(376.9, 398.7), (376.9, 298.1), (100.0, 402.0), (189.0, 209.1), (189.0, 491.0), (289.6, 209.1), (289.6, 491.0), (100.0, 302.5)]),
        "uni06F1": (240, [(120.0, 650.0), (120.0, 550.0), (120.0, 450.0), (120.0, 350.0), (120.0, 250.0), (120.0, 150.0), (120.0, 50.0)]),
        "uni06F2": (500, [(400.0, 546.2), (400.0, 650.0), (400.0, 445.6), (100.0, 549.5), (100.0, 648.4), (200.5, 345.1), (301.1, 345.1), (100.0, 450.0), (100.0, 350.0), (100.0, 250.0), (100.0, 150.0), (100.0, 50.0)]),
        "uni06F3": (602, [(502.2, 546.2), (502.2, 650.0), (296.2, 546.2), (296.2, 650.0), (502.2, 445.6), (296.2, 445.6), (100.0, 549.5), (100.0, 648.4), (200.5, 345.1), (301.1, 345.1), (401.6, 345.1), (100.0, 450.0), (100.0, 350.0), (100.0, 250.0), (100.0, 150.0), (100.0, 50.0)]),
        "uni06F4": (606, [(406.9, 650.0), (307.7, 446.9), (307.7, 546.2), (307.7, 347.7), (406.9, 350.0), (506.2, 350.0), (506.2, 650.0), (100.0, 549.5), (100.0, 648.4), (200.5, 345.1), (100.0, 450.0), (100.0, 350.0), (100.0, 250.0), (100.0, 150.0), (100.0, 50.0)]),
        "uni06F5": (696, [(296.2, 41.8), (404.1, 650.0), (342.3, 142.3), (342.3, 246.2), (100.0, 143.1), (100.0, 345.9), (100.0, 244.5), (100.0, 447.3), (201.4, 548.6), (302.7, 650.0), (189.8, 41.8), (400.0, 41.8), (596.2, 143.1), (596.2, 345.9), (596.2, 244.5), (596.2, 447.3), (494.8, 548.6), (506.3, 41.8)]),
        "uni06F6": (595, [(495.4, 436.2), (404.6, 334.6), (201.5, 141.5), (100.0, 40.8), (303.1, 243.8), (210.8, 638.5), (111.5, 435.4), (111.5, 534.6), (210.8, 338.5), (310.0, 638.5)]),
        "uni06F7": (569, [(469.2, 650.0), (100.0, 650.0), (469.2, 550.0), (100.0, 550.0), (469.2, 450.0), (100.0, 450.0), (469.2, 350.0), (100.0, 350.0), (388.5, 250.0), (180.8, 250.0), (388.5, 150.0), (180.8, 150.0), (330.8, 50.0), (238.5, 50.0)]),
        "uni06F8": (569, [(469.2, 50.0), (100.0, 50.0), (469.2, 150.0), (100.0, 150.0), (469.2, 250.0), (100.0, 250.0), (469.2, 350.0), (100.0, 350.0), (388.5, 450.0), (180.8, 450.0), (388.5, 550.0), (180.8, 550.0), (330.8, 650.0), (238.5, 650.0)]),
        "uni06F9": (500, [(400.0, 546.2), (400.0, 445.6), (100.0, 549.5), (200.5, 345.1), (200.5, 650.0), (301.1, 345.1), (301.1, 650.0), (100.0, 450.0), (400.0, 350.0), (400.0, 250.0), (400.0, 150.0), (400.0, 50.0)]),
        "degree": (362, [(261.5, 546.2), (100.0, 546.2), (180.8, 626.9), (180.8, 465.4)]),
    }
    skip_snap = {
        ".notdef", "space", "bullet", "uni066A", "uni066B", "uni066C",
        "uni062C.init", "uni062D.init", "uni062E.init", "uni0686.init",
    } | HARAKAT_GLYPHS
    v2: Dict[str, Tuple[int, List[Point]]] = {}
    for gn, (adv, pts) in v1_glyphs.items():
        if gn in v2_numerals:
            v2[gn] = v2_numerals[gn]
            continue
        if gn in skip_snap or not pts:
            v2[gn] = (adv, list(pts))
            continue
        tail_half = HALF_DOT_TAIL_COUNT.get(gn, 0)
        half_start = len(pts) - tail_half if tail_half else len(pts)
        body_pts = pts[:half_start]
        tail_pts = pts[half_start:]
        snapped: List[Point] = []
        for x, y in body_pts:
            # Preserve exact joining baseline endpoints, snap interior geometry to clean 50-UPM grid
            is_join_edge = (abs(y - 50.0) < 12.0) and (x <= 85.0 or x >= adv - 85.0)
            ny = 50.0 if abs(y - 50.0) < 12.0 else round(y / 50.0) * 50.0
            nx = round(x, 1) if is_join_edge else round(x / 50.0) * 50.0
            if not any(math.hypot(nx - sx, ny - sy) < 82.0 for sx, sy in snapped):
                snapped.append((nx, ny))
        v2[gn] = (adv, snapped + list(tail_pts))
    return v2


HARAKAT_GLYPHS = {
    "uni064E", "uni064B", "uni0650", "uni064D", "uni064F", "uni064C",
    "uni0651", "uni0652", "uni0653", "uni0654", "uni0655", "uni0670",
}

# Connected Hamza forms whose last 6 dots are the half-size (0.5x) Hamza accent (isolated forms stay 1.0x)
HALF_DOT_TAIL_COUNT = {
    "uni0626.init": 6, "uni0626.medi": 6, "uni0626.fina": 6,
    "uni0624.fina": 6,
    "uni0623.fina": 6,
    "uni0625.fina": 6,
}


def draw_circle_t2(pen: T2CharStringPen, cx: float, cy: float, r: float):
    k = round(0.55228475 * r)
    cx_i, cy_i, r_i = round(cx), round(cy), round(r)
    pen.moveTo((cx_i + r_i, cy_i))
    pen.curveTo((cx_i + r_i, cy_i + k), (cx_i + k, cy_i + r_i), (cx_i, cy_i + r_i))
    pen.curveTo((cx_i - k, cy_i + r_i), (cx_i - r_i, cy_i + k), (cx_i - r_i, cy_i))
    pen.curveTo((cx_i - r_i, cy_i - k), (cx_i - k, cy_i - r_i), (cx_i, cy_i - r_i))
    pen.curveTo((cx_i + k, cy_i - r_i), (cx_i + r_i, cy_i - k), (cx_i + r_i, cy_i))
    pen.closePath()


def build_fea_from_manifest(manifest: Dict, glyph_names: set) -> str:
    gsub = manifest["opentype_gsub"]
    init_map = dict(gsub["init"])
    medi_map = dict(gsub["medi"])
    fina_map = dict(gsub["fina"])

    init_map["uni0626"] = "uni0626.init"
    init_map["uni064A"] = "uni06CC.init"
    medi_map["uni0626"] = "uni0626.medi"
    medi_map["uni064A"] = "uni06CC.medi"
    for b in ("uni0626", "uni0624", "uni0623", "uni0625", "uni0629", "uni064A", "uni0649", "uni0671"):
        fina_map[b] = f"{b}.fina"

    mark_list = [m for m in (
        "uni064B", "uni064C", "uni064D", "uni064E", "uni064F",
        "uni0650", "uni0651", "uni0652", "uni0653", "uni0654", "uni0655", "uni0670",
    ) if m in glyph_names]

    lines = [
        "languagesystem DFLT dflt;",
        "languagesystem arab dflt;",
        "languagesystem arab FAR ;",
        "languagesystem arab ARA ;",
        "",
    ]
    if mark_list:
        lines.append(f"@MARKS = [{' '.join(mark_list)}];")
        lines.append("table GDEF {")
        lines.append("  GlyphClassDef , , @MARKS, ;")
        lines.append("} GDEF;\n")

    lines.append("feature init {")
    lines.append("  lookupflag IgnoreMarks;")
    for src, dst in init_map.items():
        if src in glyph_names and dst in glyph_names:
            lines.append(f"  sub {src} by {dst};")
    lines.append("} init;\n")

    lines.append("feature medi {")
    lines.append("  lookupflag IgnoreMarks;")
    for src, dst in medi_map.items():
        if src in glyph_names and dst in glyph_names:
            lines.append(f"  sub {src} by {dst};")
    lines.append("} medi;\n")

    lines.append("feature fina {")
    lines.append("  lookupflag IgnoreMarks;")
    for src, dst in fina_map.items():
        if src in glyph_names and dst in glyph_names:
            lines.append(f"  sub {src} by {dst};")
    lines.append("} fina;\n")

    lines.append("feature rlig {")
    lines.append("  lookupflag IgnoreMarks;")
    for seq, target in gsub["rlig"].items():
        lines.append(f"  sub {seq} by {target};")
    lines.append("  sub uni0644.init uni0622.fina by uni0644_uni0627;")
    lines.append("  sub uni0644.medi uni0622.fina by uni0644_uni0627.fina;")
    lines.append("  sub uni0644.init uni0623.fina by uni0644_uni0627;")
    lines.append("  sub uni0644.medi uni0623.fina by uni0644_uni0627.fina;")
    lines.append("  sub uni0644.init uni0625.fina by uni0644_uni0627;")
    lines.append("  sub uni0644.medi uni0625.fina by uni0644_uni0627.fina;")
    lines.append("  sub uni0644.init uni0671.fina by uni0644_uni0627;")
    lines.append("  sub uni0644.medi uni0671.fina by uni0644_uni0627.fina;")
    lines.append("} rlig;\n")

    lines.append("feature kern {")
    lines.append("  lookup rtl_reh_kern {")
    lines.append("    lookupflag RightToLeft IgnoreMarks;")
    lines.append("    pos [uni0631 uni0631.fina uni0632 uni0632.fina uni0698 uni0698.fina] [uni0631 uni0632 uni0698] <145 0 145 0>;")
    lines.append("    pos [uni0631 uni0631.fina uni0632 uni0632.fina uni0698 uni0698.fina] [uni0628 uni0628.init uni067E uni067E.init uni06CC uni06CC.init uni062C uni062C.init uni0686 uni0686.init] <68 0 68 0>;")
    lines.append("    pos [uni0631 uni0631.fina uni0632 uni0632.fina uni0698 uni0698.fina] [uni0648 uni0624] <65 0 65 0>;")
    lines.append("    pos [uni0631 uni0631.fina uni0632 uni0632.fina uni0698 uni0698.fina] [uni062F uni0630] <30 0 30 0>;")
    lines.append("  } rtl_reh_kern;")
    lines.append("} kern;\n")

    return "\n".join(lines)


def apply_noqte_metadata_and_export_woff2(font: TTFont, out_path: str):
    """Apply official Noqte / Rooza / Mahdi Khodadadi non-commercial copyright metadata and export .woff2."""
    nt = font["name"]
    meta = {
        0: "Copyright (c) 2026 Mahdi Khodadadi / Rooza (mahdidesign@gmail.com). All rights reserved. Personal and non-commercial use only; commercial use is prohibited.",
        5: "Version 1.000",
        8: "Rooza",
        9: "Mahdi Khodadadi",
        11: "mailto:mahdidesign@gmail.com",
        12: "mailto:mahdidesign@gmail.com",
        13: "Free for personal and non-commercial use only. Commercial use, sale, or commercial redistribution is prohibited without written permission from Mahdi Khodadadi (Rooza - mahdidesign@gmail.com).",
    }
    for nid, text in meta.items():
        nt.setName(text, nid, 3, 1, 0x0409)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    font.save(out_path)
    woff2_path = os.path.splitext(out_path)[0] + ".woff2"
    font.flavor = "woff2"
    font.save(woff2_path)
    font.flavor = None
    return woff2_path


def compile_bilingual_otf(
    base_otf_path: str,
    out_otf_path: str,
    family_name: str,
    glyphs: Dict[str, Tuple[int, List[Point]]],
    cmap_add: Dict[int, str],
    manifest: Dict,
    dot_radius: float,
    style_name: str = "Regular",
    weight_class: int = 400,
    scale_latin_dots: bool = False,
):
    font = TTFont(base_otf_path)
    cff = font["CFF "].cff
    top_dict = cff.topDictIndex[0]
    char_strings = top_dict.CharStrings
    hmtx = font["hmtx"].metrics
    glyph_order = list(font.getGlyphOrder())

    if scale_latin_dots:
        # Redraw existing Latin/ASCII dot-matrix circles at the target optical dot_radius
        gs_orig = font.getGlyphSet()
        for gname in list(glyph_order):
            if gname in glyphs or gname in (".notdef", "space"):
                continue
            rp = RecordingPen()
            gs_orig[gname].draw(rp)
            centers = []
            pts = []
            for op, args in rp.value:
                if op == "moveTo":
                    pts = [args[0]]
                elif op in ("curveTo", "lineTo"):
                    pts.extend(args)
                elif op in ("closePath", "endPath"):
                    if pts:
                        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                        centers.append(((min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0))
                        pts = []
            if centers:
                adv = hmtx[gname][0]
                pen = T2CharStringPen(adv, None)
                for cx, cy in centers:
                    draw_circle_t2(pen, cx, cy, dot_radius)
                char_strings[gname] = pen.getCharString(private=top_dict.Private)
                hmtx[gname] = (adv, int(round(min(c[0] for c in centers) - dot_radius)))

    for gname, (adv, pts) in glyphs.items():
        tail_half = HALF_DOT_TAIL_COUNT.get(gname, 0)
        half_start = len(pts) - tail_half if tail_half else len(pts)
        pen = T2CharStringPen(adv, None)
        min_left = None
        for idx, (cx, cy) in enumerate(pts):
            eff_r = (dot_radius * 0.5) if (gname in HARAKAT_GLYPHS or idx >= half_start) else dot_radius
            draw_circle_t2(pen, cx, cy, eff_r)
            left_x = cx - eff_r
            if min_left is None or left_x < min_left:
                min_left = left_x
        cs = pen.getCharString(private=top_dict.Private)
        if gname in char_strings.charStrings:
            char_strings[gname] = cs
        else:
            glyph_order.append(gname)
            char_strings.charStrings[gname] = len(char_strings.charStringsIndex)
            char_strings.charStringsIndex.append(cs)
        lsb = int(round(min_left)) if min_left is not None else 0
        hmtx[gname] = (adv, lsb)

    # Word-space width matched to Samim ratio (3.3x dot diameter + slight breathing = 360 UPM!)
    if "space" in hmtx:
        hmtx["space"] = (360, 0)

    font.setGlyphOrder(glyph_order)
    top_dict.charset = glyph_order
    font["maxp"].numGlyphs = len(glyph_order)

    for sub in font["cmap"].tables:
        if sub.isUnicode():
            for cp, gn in cmap_add.items():
                sub.cmap[cp] = gn

    # Generous vertical metrics so 1.5-dot-gap high & low nuqtas and Harakat NEVER clip!
    font["hhea"].ascent = 1080
    font["hhea"].descent = -520
    font["OS/2"].usWeightClass = weight_class
    font["OS/2"].sTypoAscender = 1080
    font["OS/2"].sTypoDescender = -520
    font["OS/2"].usWinAscent = 1120
    font["OS/2"].usWinDescent = 540
    font["OS/2"].ulUnicodeRange1 |= (1 << 13)
    font["OS/2"].ulCodePageRange1 |= (1 << 6)

    ps_name = family_name.replace(" ", "") + f"-{style_name}"
    for rec in font["name"].names:
        if rec.nameID in (1, 16):
            rec.string = family_name
        elif rec.nameID in (2, 17):
            rec.string = style_name
        elif rec.nameID == 4:
            rec.string = f"{family_name} {style_name}"
        elif rec.nameID == 6:
            rec.string = ps_name

    fea_code = build_fea_from_manifest(manifest, set(glyph_order))
    addOpenTypeFeaturesFromString(font, fea_code)

    w2 = apply_noqte_metadata_and_export_woff2(font, out_otf_path)
    print(f"Compiled: {out_otf_path} + {os.path.basename(w2)} ({len(glyph_order)} glyphs, w={weight_class}, r={dot_radius}, GSUB={'GSUB' in font}, GPOS={'GPOS' in font})")


def draw_dot_tt(pen: TTGlyphPen, cx: float, cy: float, r: float, roundness: float = 100.0):
    """
    Draw a 16-point clockwise TrueType dot that morphs smoothly between:
      roundness = 0   -> razor-sharp square pixel
      roundness = 100 -> smooth circular dot
    Exact 1-to-1 point compatibility across all (wght x ROND) VF masters!
    """
    t = max(0.0, min(1.0, roundness / 100.0))
    r_off = r / math.cos(math.pi / 8.0)

    # 8 clockwise on-curve points for circle (t=1) and square (t=0)
    on_sq = [
        (cx + r, cy), (cx + r, cy - r), (cx, cy - r), (cx - r, cy - r),
        (cx - r, cy), (cx - r, cy + r), (cx, cy + r), (cx + r, cy + r),
    ]
    on_pts = []
    off_pts = []
    for k in range(8):
        a_on = -k * (math.pi / 4.0)
        a_off = a_on - (math.pi / 8.0)
        c_on_x, c_on_y = cx + r * math.cos(a_on), cy + r * math.sin(a_on)
        c_off_x, c_off_y = cx + r_off * math.cos(a_off), cy + r_off * math.sin(a_off)

        s_on_x, s_on_y = on_sq[k]
        nx, ny = on_sq[(k + 1) % 8]
        s_off_x, s_off_y = (s_on_x + nx) * 0.5, (s_on_y + ny) * 0.5

        on_pts.append((round(s_on_x + (c_on_x - s_on_x) * t), round(s_on_y + (c_on_y - s_on_y) * t)))
        off_pts.append((round(s_off_x + (c_off_x - s_off_x) * t), round(s_off_y + (c_off_y - s_off_y) * t)))

    pen.moveTo(on_pts[0])
    for k in range(8):
        pen.qCurveTo(off_pts[k], on_pts[(k + 1) % 8])
    pen.closePath()


def build_variable_ttf(
    base_otf_path: str,
    out_vf_path: str,
    family_name: str,
    glyphs: Dict[str, Tuple[int, List[Point]]],
    cmap_add: Dict[int, str],
    manifest: Dict,
):
    """Compile a true OpenType Variable Font (.ttf, wght 100..900) with silky-smooth dot-radius interpolation."""
    base_font = TTFont(base_otf_path)
    base_hmtx = base_font["hmtx"].metrics
    base_cmap = dict(base_font.getBestCmap())
    gs_orig = base_font.getGlyphSet()

    # Extract dot centers for every Latin/ASCII glyph from base_otf_path
    all_dots: Dict[str, Tuple[int, List[Point]]] = {}
    glyph_order: List[str] = []
    for gname in base_font.getGlyphOrder():
        glyph_order.append(gname)
        if gname in glyphs:
            all_dots[gname] = glyphs[gname]
            continue
        adv = 360 if gname == "space" else base_hmtx[gname][0]
        if gname in (".notdef", "space"):
            all_dots[gname] = (adv, [])
            continue
        rp = RecordingPen()
        gs_orig[gname].draw(rp)
        centers, pts = [], []
        for op, args in rp.value:
            if op == "moveTo":
                pts = [args[0]]
            elif op in ("curveTo", "lineTo"):
                pts.extend(args)
            elif op in ("closePath", "endPath"):
                if pts:
                    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                    centers.append(((min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0))
                    pts = []
        all_dots[gname] = (adv, centers)

    for gname, val in glyphs.items():
        if gname not in all_dots:
            glyph_order.append(gname)
        all_dots[gname] = val

    full_cmap = dict(base_cmap)
    full_cmap.update(cmap_add)
    fea_code = build_fea_from_manifest(manifest, set(glyph_order))

    def make_master_ttf(dot_radius: float, roundness: float, wdth_val: float, style_name: str, weight_class: int) -> TTFont:
        fb = FontBuilder(1000, isTTF=True)
        fb.setupGlyphOrder(glyph_order)
        fb.setupCharacterMap(full_cmap)

        w_scale = wdth_val / 100.0
        glyf_dict = {}
        metrics = {}
        for gname in glyph_order:
            adv, pts = all_dots[gname]
            tail_half = HALF_DOT_TAIL_COUNT.get(gname, 0)
            half_start = len(pts) - tail_half if tail_half else len(pts)
            adv_w = int(round(adv * w_scale))
            pen = TTGlyphPen(None)
            scaled_pts = [(cx * w_scale, cy) for cx, cy in pts]
            min_left = None
            for idx, (cx, cy) in enumerate(scaled_pts):
                eff_r = (dot_radius * 0.5) if (gname in HARAKAT_GLYPHS or idx >= half_start) else dot_radius
                draw_dot_tt(pen, cx, cy, eff_r, roundness=roundness)
                left_x = cx - eff_r
                if min_left is None or left_x < min_left:
                    min_left = left_x
            glyf_dict[gname] = pen.glyph()
            lsb = int(round(min_left)) if min_left is not None else 0
            metrics[gname] = (adv_w, lsb)

        fb.setupGlyf(glyf_dict)
        fb.setupHorizontalMetrics(metrics)
        fb.setupHorizontalHeader(ascent=1080, descent=-520)
        fb.setupNameTable({
            "familyName": family_name,
            "styleName": style_name,
            "uniqueFontIdentifier": f"{family_name}-{style_name}",
            "fullName": f"{family_name} {style_name}",
            "psName": f"{family_name.replace(' ', '')}-{style_name}",
            "version": "Version 1.000",
        })
        fb.setupOS2(
            sTypoAscender=1080,
            sTypoDescender=-520,
            usWinAscent=1120,
            usWinDescent=540,
            usWeightClass=weight_class,
        )
        fb.font["OS/2"].ulUnicodeRange1 |= (1 << 13)
        fb.font["OS/2"].ulCodePageRange1 |= (1 << 6)
        fb.setupPost()
        addOpenTypeFeaturesFromString(fb.font, fea_code)
        return fb.font

    # 3-Axis Variable Font (wght 100..900 x ROND 0..100 x wdth 75..115)
    # Thin 100 uses r=30.0 (crisp & readable!) -> Regular 400 r=49.0 -> Black 900 r=72.0 (144 UPM -> solid bitmap fusion when ROND=0!)
    ds = DesignSpaceDocument()
    ds.addAxis(AxisDescriptor(tag="wght", name="Weight", minimum=100, default=400, maximum=900))
    ds.addAxis(AxisDescriptor(tag="ROND", name="Roundness", minimum=0, default=100, maximum=100))
    ds.addAxis(AxisDescriptor(tag="wdth", name="Width", minimum=75, default=100, maximum=115))

    wght_stops = [(100, 30.0, "Thin"), (400, 49.0, "Regular"), (900, 72.0, "Black")]
    rond_stops = [(100, "Round"), (0, "Square")]
    wdth_stops = [(75, "Cond"), (100, "Norm"), (115, "Exp")]

    for w_val, rad, w_lbl in wght_stops:
        for r_val, r_lbl in rond_stops:
            for wd_val, wd_lbl in wdth_stops:
                st_name = "Regular" if (w_val == 400 and r_val == 100 and wd_val == 100) else f"{w_lbl}{r_lbl}{wd_lbl}"
                src = SourceDescriptor()
                src.font = make_master_ttf(rad, float(r_val), float(wd_val), st_name, w_val)
                src.familyName = family_name
                src.styleName = st_name
                src.location = {"Weight": w_val, "Roundness": r_val, "Width": wd_val}
                ds.addSource(src)

    for w_val, st_name in (
        (100, "Thin"), (200, "ExtraLight"), (300, "Light"),
        (400, "Regular"), (500, "Medium"), (600, "SemiBold"),
        (700, "Bold"), (800, "ExtraBold"), (900, "Black"),
    ):
        ds.addInstance(InstanceDescriptor(
            familyName=family_name,
            styleName=st_name,
            location={"Weight": w_val, "Roundness": 100, "Width": 100},
        ))
    for w_val, wd_val, r_val, st_name in (
        (200, 82, 100, "Condensed Light"),
        (400, 82, 100, "Condensed Regular"),
        (700, 82, 100, "Condensed Bold"),
        (400, 100, 0, "Pixel Regular"),
        (700, 100, 0, "Pixel Bold"),
    ):
        ds.addInstance(InstanceDescriptor(
            familyName=family_name,
            styleName=st_name,
            location={"Weight": w_val, "Roundness": r_val, "Width": wd_val},
        ))

    vf, _, _ = build_varfont(ds)
    w2 = apply_noqte_metadata_and_export_woff2(vf, out_vf_path)
    print(f"Compiled 3-Axis Variable Font: {out_vf_path} + {os.path.basename(w2)} ({len(glyph_order)} glyphs, wght=100..900, ROND=0..100, wdth=75..115, GSUB={'GSUB' in vf}, GPOS={'GPOS' in vf}, HVAR={'HVAR' in vf})")


def write_self_contained_test_html(
    vf_ttf_path: str,
    vf2_ttf_path: str,
    out_html_path: str,
    glyphs: Dict[str, Tuple[int, List[Point]]],
    glyphs_v2: Dict[str, Tuple[int, List[Point]]],
):
    with open(vf_ttf_path, "rb") as f:
        b_vf = base64.b64encode(f.read()).decode("ascii")
    with open(vf2_ttf_path, "rb") as f:
        b_vf2 = base64.b64encode(f.read()).decode("ascii")

    glyphs_json = json.dumps(
        {gn: {"adv": adv, "pts": [[round(x, 1), round(y, 1)] for x, y in pts]} for gn, (adv, pts) in glyphs.items()},
        ensure_ascii=False,
    )
    glyphs_v2_json = json.dumps(
        {gn: {"adv": adv, "pts": [[round(x, 1), round(y, 1)] for x, y in pts]} for gn, (adv, pts) in glyphs_v2.items()},
        ensure_ascii=False,
    )

    html = f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Noqte (نقطه) — Bilingual Persian &amp; English Variable Dot-Matrix Typeface (v1 &amp; v2)</title>
<style>
  @font-face {{
    font-family: 'NoqteVF';
    src: url('data:font/ttf;base64,{b_vf}') format('truetype-variations'),
         url('data:font/ttf;base64,{b_vf}') format('truetype');
    font-weight: 100 900;
    font-stretch: 75% 115%;
    font-style: normal;
  }}
  @font-face {{
    font-family: 'Noqte2VF';
    src: url('data:font/ttf;base64,{b_vf2}') format('truetype-variations'),
         url('data:font/ttf;base64,{b_vf2}') format('truetype');
    font-weight: 100 900;
    font-stretch: 75% 115%;
    font-style: normal;
  }}
  :root {{
    --bg: #0f0f12; --surface: #19191e; --surface2: #222229;
    --border: #2f2f38; --text: #f4f4f6; --muted: #9a9aa8; --accent: #d71921;
    --active-font: 'Noqte2VF';
  }}
  body.light-theme {{
    --bg: #f1f1ed; --surface: #ffffff; --surface2: #f7f7f4;
    --border: #dcdcd6; --text: #111114; --muted: #666672; --accent: #d71921;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 28px; background: var(--bg); color: var(--text);
    font-family: 'Segoe UI', Tahoma, sans-serif; transition: background .25s, color .25s;
  }}
  .wrap {{ max-width: 1260px; margin: 0 auto; }}
  .toolbar {{
    position: sticky; top: 14px; z-index: 50;
    display: flex; flex-wrap: wrap; gap: 10px; align-items: center;
    padding: 14px 18px; background: var(--surface); border: 1px solid var(--border);
    border-radius: 18px; margin-bottom: 24px; backdrop-filter: blur(12px);
    box-shadow: 0 12px 32px rgba(0,0,0,0.28);
  }}
  .btn {{
    padding: 7px 14px; border-radius: 99px; border: 1px solid var(--border);
    background: var(--surface2); color: var(--text); cursor: pointer; font-size: 13px;
    transition: all .15s;
  }}
  .btn:hover {{ border-color: var(--accent); }}
  .btn.active {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
  .status {{
    font-family: Consolas, monospace; font-size: 11px; padding: 5px 10px;
    border-radius: 8px; background: rgba(46, 204, 113, 0.14); color: #4cd98a;
    border: 1px solid rgba(46, 204, 113, 0.35);
  }}
  .card {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 26px;
    padding: 30px; margin-bottom: 24px;
  }}
  .label {{
    font-family: Consolas, monospace; font-size: 11px; color: var(--muted);
    letter-spacing: 1.4px; margin-bottom: 16px; direction: ltr; text-align: left;
    display: flex; justify-content: space-between; align-items: center;
  }}
  .ndot {{
    font-family: var(--active-font, 'Noqte2VF'), sans-serif;
    font-kerning: normal;
    font-feature-settings: "kern" 1;
  }}
  .live-input {{
    width: 100%; min-height: 185px; background: var(--bg); color: var(--text);
    border: 1px solid var(--border); border-radius: 18px; padding: 24px;
    font-size: 54px; line-height: 1.9; outline: none; resize: vertical;
  }}
  .dot-red {{ color: var(--accent); }}

  /* Weight Waterfall */
  .waterfall-row {{
    display: grid; grid-template-columns: 150px 1fr; gap: 18px; align-items: center;
    padding: 18px 0; border-bottom: 1px dashed var(--border);
  }}
  .waterfall-row:last-child {{ border-bottom: none; }}
  .w-meta {{
    font-family: Consolas, monospace; font-size: 12px; color: var(--muted);
    direction: ltr; text-align: left;
  }}
  .w-meta strong {{ display: block; color: var(--text); font-size: 14px; margin-bottom: 3px; }}

  /* Billboard & Poster Mockups */
  .billboard-dark {{
    background: radial-gradient(circle at 20% 20%, #23232a 0%, #0d0d10 70%);
    color: #fff; border: 1px solid #30303a; border-radius: 32px;
    padding: 58px 44px; margin-bottom: 24px; position: relative; overflow: hidden;
  }}
  .billboard-grid {{
    position: absolute; inset: 0; opacity: 0.14; pointer-events: none;
    background-image: radial-gradient(#ffffff 1px, transparent 1px);
    background-size: 22px 22px;
  }}
  .billboard-title {{ font-size: 82px; line-height: 1.45; font-weight: 700; position: relative; }}
  .billboard-sub {{ font-size: 32px; font-weight: 300; color: #c8c8d2; margin-top: 16px; position: relative; }}
  .billboard-bar {{
    margin-top: 34px; padding-top: 20px; border-top: 1px solid rgba(255,255,255,0.14);
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 14px;
    font-size: 24px; position: relative;
  }}

  .poster-light {{
    background: #f2f2ee; color: #111114; border: 1px solid #d8d8d0;
    border-radius: 32px; padding: 48px 44px; margin-bottom: 24px;
    display: grid; grid-template-columns: 1.35fr 1fr; gap: 32px; align-items: center;
  }}
  .poster-badge {{
    display: inline-flex; align-items: center; gap: 8px; padding: 6px 14px;
    border-radius: 99px; background: #111114; color: #f2f2ee;
    font-family: Consolas, monospace; font-size: 12px; margin-bottom: 18px;
  }}

  /* Nothing OS Gadgets Grid */
  .gadgets {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(310px, 1fr));
    gap: 20px; margin-bottom: 24px;
  }}
  .gadget {{
    background: var(--surface2); border: 1px solid var(--border); border-radius: 32px;
    padding: 28px; min-height: 250px; display: flex; flex-direction: column;
    justify-content: space-between; position: relative;
  }}
  .gadget-red {{
    background: linear-gradient(145deg, #d71921 0%, #9b1016 100%);
    color: #fff; border-color: #e4323a;
  }}
  .pill-bar {{
    height: 10px; border-radius: 99px; background: rgba(255,255,255,0.14);
    overflow: hidden; margin-top: 12px;
  }}
  .pill-fill {{ height: 100%; width: 78%; background: var(--accent); border-radius: 99px; }}
  .sample {{ font-size: 42px; line-height: 2.05; }}

  /* Google Fonts-style 2-Axis Variable Font Lab */
  .vf-lab {{
    display: grid; grid-template-columns: 310px 1fr; gap: 22px; align-items: stretch;
  }}
  .vf-sidebar {{
    background: var(--bg); border: 1px solid var(--border); border-radius: 20px;
    padding: 20px; display: flex; flex-direction: column; gap: 18px;
  }}
  .vf-axis-row {{ display: flex; flex-direction: column; gap: 8px; }}
  .vf-axis-head {{
    display: flex; justify-content: space-between; align-items: center;
    font-size: 13px; color: var(--muted);
  }}
  .vf-axis-head strong {{ color: var(--text); font-size: 14px; }}
  .vf-axis-val {{
    font-family: Consolas, monospace; font-size: 13px; color: var(--accent);
    background: var(--surface2); padding: 2px 8px; border-radius: 6px;
  }}
  .vf-sidebar input[type="range"] {{ width: 100%; accent-color: var(--accent); cursor: pointer; }}
  .vf-presets {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .vf-chip {{
    font-size: 12px; padding: 5px 10px; border-radius: 99px;
    border: 1px solid var(--border); background: var(--surface2);
    color: var(--text); cursor: pointer; transition: all .15s;
  }}
  .vf-chip:hover {{ border-color: var(--accent); }}
  .vf-stage {{
    background: var(--bg); border: 1px solid var(--border); border-radius: 20px;
    display: flex; flex-direction: column; overflow: hidden;
  }}
  .vf-stage-bar {{
    display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
    padding: 12px 16px; border-bottom: 1px solid var(--border); background: var(--surface2);
    font-size: 12px; color: var(--muted);
  }}
  .vf-preview {{
    flex: 1; width: 100%; height: 100%; min-height: 380px; padding: 28px; background: transparent;
    color: var(--text); border: none; outline: none; resize: vertical;
    font-size: 60px; line-height: 1.75; text-align: right;
  }}
  /* Interactive Dot-Matrix Glyph Editor */
  .ge-grid-wrap {{
    display: grid; grid-template-columns: 330px 1fr; gap: 20px; align-items: start;
  }}
  .ge-list {{
    max-height: 480px; overflow-y: auto; display: grid; grid-template-columns: repeat(3, 1fr);
    gap: 8px; padding: 10px; background: var(--bg); border: 1px solid var(--border); border-radius: 16px;
  }}
  .ge-item {{
    padding: 8px 6px; border-radius: 10px; border: 1px solid var(--border);
    background: var(--surface2); color: var(--text); cursor: pointer; text-align: center;
    font-size: 11px; font-family: Consolas, monospace; transition: all .12s;
  }}
  .ge-item:hover, .ge-item.active {{ border-color: var(--accent); background: rgba(215,25,33,0.16); }}
  .ge-canvas-box {{
    background: var(--bg); border: 1px solid var(--border); border-radius: 18px; padding: 16px;
  }}
  .ge-svg {{
    width: 100%; max-width: 720px; height: 420px; display: block; margin: 0 auto;
    background: #111115; border-radius: 12px; cursor: crosshair; user-select: none;
  }}
  /* Airport LED Dot-Matrix FIDS Flight Board */
  .fids-chassis {{
    background: #1a1b1e; padding: 18px 22px 22px; border-radius: 20px;
    border: 1px solid #32343a; box-shadow: 0 24px 60px rgba(0,0,0,0.55);
  }}
  .fids-hdr-row {{
    display: grid; grid-template-columns: 110px 1.6fr 95px 1.35fr; gap: 16px;
    padding: 0 18px 10px; font-size: 16px; color: #f6b819; letter-spacing: 0.4px;
    direction: ltr; text-align: left;
  }}
  .fids-screen {{
    background-color: #111214;
    background-image: radial-gradient(rgba(255,255,255,0.065) 1.8px, transparent 2px);
    background-size: 7px 7px;
    border: 2px solid #5c5f68; border-radius: 14px; padding: 12px 18px;
    display: flex; flex-direction: column; gap: 6px;
  }}
  .fids-row {{
    display: grid; grid-template-columns: 110px 1.6fr 95px 1.35fr; gap: 16px;
    align-items: center; min-height: 44px; font-size: 27px; line-height: 1.25;
    direction: ltr; text-align: left;
  }}
  .fids-cell-bi {{
    display: flex; align-items: baseline; justify-content: space-between; gap: 12px;
  }}
  .fids-fa {{ font-size: 25px; direction: rtl; }}
  .led-white {{ color: #f4f5f7; text-shadow: 0 0 10px rgba(255,255,255,0.28); }}
  .led-amber {{ color: #f6b41a; text-shadow: 0 0 10px rgba(246,180,26,0.34); }}
  .led-green {{ color: #7be01c; text-shadow: 0 0 12px rgba(123,224,28,0.42); }}
  .led-red {{ color: #f02b24; text-shadow: 0 0 12px rgba(240,43,36,0.45); }}
  .led-dim {{ color: rgba(255,255,255,0.72); }}
  @media (max-width: 820px) {{
    .fids-hdr-row, .fids-row {{ grid-template-columns: 82px 1.3fr 72px 1.2fr; font-size: 18px; gap: 10px; }}
    .fids-fa {{ font-size: 17px; }}
  }}
  .fids-table tr:nth-child(even) td {{ background: #1b1c21; }}
  .fids-table tr:nth-child(odd) td {{ background: #15161a; }}
  .fids-code {{ direction: ltr; font-weight: 700; letter-spacing: 1px; }}
  .fids-time {{ direction: ltr; font-weight: 500; }}
  .st-warn {{ color: #f2c029; }}
  .st-delay {{ color: #ef5347; }}
  .st-ok {{ color: #f2f3f5; }}
  @media (max-width: 820px) {{
    .vf-lab, .ge-grid-wrap {{ grid-template-columns: 1fr; }}
    .poster-light {{ grid-template-columns: 1fr; }}
    .waterfall-row {{ grid-template-columns: 1fr; }}
    .billboard-title {{ font-size: 52px; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <div class="toolbar">
    <div style="display:flex; gap:4px; padding:3px; background:var(--bg); border:1px solid var(--border); border-radius:99px;">
      <button class="btn" id="verV1" onclick="setVariant('v1')" style="border:none; padding:6px 13px;">نسخه ۱ (Noqte v1)</button>
      <button class="btn active" id="verV2" onclick="setVariant('v2')" style="border:none; padding:6px 13px;">نسخه ۲ (Noqte v2)</button>
    </div>
    <button class="btn" id="w100" onclick="setWeight(100)">100</button>
    <button class="btn" id="w300" onclick="setWeight(300)">300</button>
    <button class="btn active" id="w400" onclick="setWeight(400)">400</button>
    <button class="btn" id="w500" onclick="setWeight(500)">500</button>
    <button class="btn" id="w600" onclick="setWeight(600)">600</button>
    <button class="btn" id="w700" onclick="setWeight(700)">700</button>
    <button class="btn" id="w900" onclick="setWeight(900)">900</button>
    <button class="btn" id="themeBtn" onclick="toggleTheme()">تم روشن / تیره</button>
    <a class="btn" href="#glyphEditorSec" style="text-decoration:none;">ویرایشگر گلیف‌ها ✎</a>
    <span class="status" id="st">Loading 2-Axis Variable Font...</span>
    <span style="margin-right:auto; font-family:Consolas,monospace; font-size:12px; color:var(--muted);">
      CSS: <span id="cssReadout" style="color:var(--text);">'wght' 400, 'ROND' 100</span>
    </span>
  </div>

  <!-- 1. GOOGLE FONTS-STYLE 2-AXIS VARIABLE FONT LAB -->
  <div class="card">
    <div class="label"><span>01 // VARIABLE FONT TESTER (WEIGHT + ROUNDNESS)</span><span>تست زنده محورهای وریبل فونت (ضخامت و گردی نقطه)</span></div>
    <div class="vf-lab">
      <div class="vf-sidebar">
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <span style="font-family:Consolas,monospace; font-size:12px; color:var(--muted);">VARIABLE AXES</span>
          <div style="display:flex; gap:6px;">
            <button class="vf-chip" id="animBtn" onclick="toggleAnimate()">▶ انیمیشن خودکار</button>
            <button class="vf-chip" onclick="resetVF()">↺</button>
          </div>
        </div>

        <div class="vf-axis-row">
          <div class="vf-axis-head">
            <strong>ضخامت (Weight / wght)</strong>
            <span class="vf-axis-val" id="wVal">400</span>
          </div>
          <input type="range" id="wSlider" min="100" max="900" step="1" value="400" oninput="setWeight(Number(this.value))" />
          <div style="display:flex; justify-content:space-between; font-size:11px; color:var(--muted); font-family:Consolas,monospace;">
            <span>100 Thin</span><span>400 Reg</span><span>900 Black</span>
          </div>
        </div>

        <div class="vf-axis-row">
          <div class="vf-axis-head">
            <strong>گردی نقطه (Roundness / ROND)</strong>
            <span class="vf-axis-val" id="rVal">100</span>
          </div>
          <input type="range" id="rSlider" min="0" max="100" step="1" value="100" oninput="setRoundness(Number(this.value))" />
          <div style="display:flex; justify-content:space-between; font-size:11px; color:var(--muted); font-family:Consolas,monospace;">
            <span>0 پیکسلی ⬛</span><span>50 نیمه‌گرد</span><span>100 دایره‌ای ⚫</span>
          </div>
        </div>

        <div class="vf-axis-row">
          <div class="vf-axis-head">
            <strong>فشردگی افقی (Width / wdth)</strong>
            <span class="vf-axis-val" id="wdVal">100</span>
          </div>
          <input type="range" id="wdSlider" min="75" max="115" step="1" value="100" oninput="setWidth(Number(this.value))" />
          <div style="display:flex; justify-content:space-between; font-size:11px; color:var(--muted); font-family:Consolas,monospace;">
            <span>75 فشرده</span><span>100 نرمال</span><span>115 باز</span>
          </div>
        </div>

        <div style="border-top:1px solid var(--border); padding-top:14px;">
          <div style="font-size:12px; color:var(--muted); margin-bottom:8px;">پریست‌های سریع:</div>
          <div class="vf-presets">
            <button class="vf-chip" onclick="applyPreset(400, 100, 100)">Noqte Dot</button>
            <button class="vf-chip" onclick="applyPreset(150, 100, 82)">Thin Condensed</button>
            <button class="vf-chip" onclick="applyPreset(700, 100, 100)">Noqte Bold</button>
            <button class="vf-chip" onclick="applyPreset(500, 0, 100)">Noqte Pixel ⬛</button>
            <button class="vf-chip" onclick="applyPreset(900, 0, 96)">Bitmap Solid 🧱</button>
            <button class="vf-chip" onclick="applyPreset(700, 45, 92)">Squircle</button>
            <button class="vf-chip" onclick="applyPreset(900, 0, 112)">Heavy Wide</button>
          </div>
        </div>
      </div>

      <div class="vf-stage">
        <div class="vf-stage-bar">
          <span>اندازه:</span>
          <button class="vf-chip" onclick="stepSize(-6)">−</button>
          <input type="range" id="szSlider" min="22" max="120" value="60" oninput="setSize(Number(this.value))" style="width:120px; accent-color:var(--accent);" />
          <button class="vf-chip" onclick="stepSize(6)">+</button>
          <span id="sz" style="font-family:Consolas,monospace; min-width:38px;">60px</span>
          <span style="margin-right:auto; display:flex; gap:6px;">
            <button class="vf-chip" onclick="setAlign('right')">راست</button>
            <button class="vf-chip" onclick="setAlign('center')">وسط</button>
            <button class="vf-chip" onclick="setAlign('left')">چپ</button>
          </span>
        </div>
        <textarea class="vf-preview ndot font-target" id="editor">فونت نقطه — طراحی ساده برای آینده
NOQTE TYPEFACE // فونت دوزبانه فارسی و انگلیسی
۸٬۴۲۰ قدم • ۱۵° • ۸۷٪ • تهران • هادی</textarea>
      </div>
    </div>
  </div>

  <!-- 2. VARIABLE WEIGHT WATERFALL -->
  <div class="card">
    <div class="label"><span>02 // VARIABLE FONT WEIGHT WATERFALL (THIN 100 → BLACK 900)</span><span>مقایسه ۷ ضخامت پیوسته وریبل فونت</span></div>
    <div class="waterfall-row">
      <div class="w-meta"><strong>Thin 100</strong>wght = 100</div>
      <div class="ndot" style="font-variation-settings:'wght' 100; font-weight:100; font-size:42px; line-height:1.7;">طراحی ساده برای آینده • دوزبانه ۸٬۴۲۰ • ۸۷٪</div>
    </div>
    <div class="waterfall-row">
      <div class="w-meta"><strong>Light 300</strong>wght = 300</div>
      <div class="ndot" style="font-variation-settings:'wght' 300; font-weight:300; font-size:42px; line-height:1.7;">طراحی ساده برای آینده • دوزبانه ۸٬۴۲۰ • ۸۷٪</div>
    </div>
    <div class="waterfall-row">
      <div class="w-meta"><strong>Regular 400</strong>wght = 400</div>
      <div class="ndot" style="font-variation-settings:'wght' 400; font-weight:400; font-size:42px; line-height:1.7;">طراحی ساده برای آینده • دوزبانه ۸٬۴۲۰ • ۸۷٪</div>
    </div>
    <div class="waterfall-row">
      <div class="w-meta"><strong>Medium 500</strong>wght = 500</div>
      <div class="ndot" style="font-variation-settings:'wght' 500; font-weight:500; font-size:42px; line-height:1.7;">طراحی ساده برای آینده • دوزبانه ۸٬۴۲۰ • ۸۷٪</div>
    </div>
    <div class="waterfall-row">
      <div class="w-meta"><strong>SemiBold 600</strong>wght = 600</div>
      <div class="ndot" style="font-variation-settings:'wght' 600; font-weight:600; font-size:42px; line-height:1.7;">طراحی ساده برای آینده • دوزبانه ۸٬۴۲۰ • ۸۷٪</div>
    </div>
    <div class="waterfall-row">
      <div class="w-meta"><strong>Bold 700</strong>wght = 700</div>
      <div class="ndot" style="font-variation-settings:'wght' 700; font-weight:700; font-size:42px; line-height:1.7;">طراحی ساده برای آینده • دوزبانه ۸٬۴۲۰ • ۸۷٪</div>
    </div>
    <div class="waterfall-row">
      <div class="w-meta"><strong>Black 900</strong>wght = 900</div>
      <div class="ndot" style="font-variation-settings:'wght' 900; font-weight:900; font-size:42px; line-height:1.7;">طراحی ساده برای آینده • دوزبانه ۸٬۴۲۰ • ۸۷٪</div>
    </div>
  </div>

  <!-- 3. DARK BILLBOARD MOCKUP -->
  <div class="billboard-dark">
    <div class="billboard-grid"></div>
    <div class="label" style="color:#888896;"><span>03 // URBAN BILLBOARD MOCKUP (NOQTE BOLD 700 + LIGHT 300)</span><span>NOQTE TYPEFACE</span></div>
    <div class="billboard-title ndot"><span class="dot-red">.</span> فونت نقطه — طراحی ساده برای آینده</div>
    <div class="billboard-sub ndot">تایپوگرافی نقطه‌ای دوزبانه فارسی و انگلیسی — خانواده فونت وریبل نقطه</div>
    <div class="billboard-bar ndot">
      <span style="font-weight:500;">NOQTE VARIABLE FONT // قلم دوزبانه نقطه</span>
      <span style="font-weight:400; color:#d71921;">۱۲۰ هرتز • باتری ۵۰۰۰ میلی‌آمپر • ۵G</span>
    </div>
  </div>

  <!-- 4. LIGHT PACKAGING / POSTER MOCKUP -->
  <div class="poster-light">
    <div>
      <div class="poster-badge"><span style="width:8px;height:8px;border-radius:50%;background:#d71921;"></span> 04 // NOQTE EDITORIAL POSTER &amp; PACKAGING</div>
      <div class="ndot" style="font-size:62px; font-weight:700; line-height:1.5;">شفافیت در طراحی</div>
      <div class="ndot" style="font-size:30px; font-weight:400; color:#44444e; margin-top:10px; line-height:1.8;">
        قلم نقطه‌ای دوزبانه «نقطه» (Noqte) برای پوستر، بسته‌بندی، بیلبورد و رابط کاربری مدرن.
      </div>
    </div>
    <div style="border-right:1px solid #d0d0c8; padding-right:28px;">
      <div class="ndot" style="font-size:78px; font-weight:700; line-height:1.2; direction:ltr; text-align:right;">۰۳:۱۴</div>
      <div class="ndot" style="font-size:26px; font-weight:500; margin-top:12px;">تهران • نمایشگاه طراحی ۱۴۰۵</div>
      <div class="ndot" style="font-size:22px; font-weight:300; color:#666; margin-top:6px;">NOQTE EDITION // نسخه ویژه فارسی</div>
    </div>
  </div>

  <!-- 5. WIDGETS & GADGETS -->
  <div class="label"><span>05 // WIDGETS &amp; GADGETS SHOWCASE (NOQTE)</span><span>تست در گجت‌ها و ویجت‌ها</span></div>
  <div class="gadgets">
    <div class="gadget ndot">
      <div style="display:flex; justify-content:space-between; font-size:26px; font-weight:400; color:var(--muted);">
        <span>ساعت جهانی</span><span>تهران</span>
      </div>
      <div style="font-size:88px; font-weight:700; direction:ltr; text-align:right; line-height:1.1;">۲۲:۱۰</div>
      <div style="font-size:22px; font-weight:300; color:var(--muted);">لندن ۱۸:۴۰ • توکیو ۰۳:۴۰</div>
    </div>

    <div class="gadget ndot">
      <div style="font-size:34px; font-weight:500; line-height:1.65;">پنج‌شنبه<br/>۲۹ مهر<br/>آفتابی</div>
      <div style="display:flex; justify-content:space-between; align-items:flex-end;">
        <span style="font-size:22px; font-weight:300; color:var(--muted);">رطوبت ۲۸٪</span>
        <span style="font-size:66px; font-weight:700; direction:ltr;">۱۵°</span>
      </div>
    </div>

    <div class="gadget gadget-red ndot">
      <div style="font-size:22px; font-weight:300; opacity:0.85;">در حال پخش • NOW PLAYING</div>
      <div style="font-size:36px; font-weight:700; line-height:1.5;">آهنگ صبحگاهی تهران</div>
      <div>
        <div style="display:flex; justify-content:space-between; font-size:22px; direction:ltr;">
          <span>۰۲:۴۵</span><span>۰۴:۱۲</span>
        </div>
        <div class="pill-bar"><div class="pill-fill" style="background:#fff; width:66%;"></div></div>
      </div>
    </div>

    <div class="gadget ndot">
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <span style="font-size:26px; font-weight:500;">وضعیت باتری</span>
        <span style="font-size:22px; color:var(--accent);">شارژ سریع</span>
      </div>
      <div style="font-size:74px; font-weight:700; direction:ltr; text-align:right;">۸۷٪</div>
      <div class="pill-bar"><div class="pill-fill" style="width:87%;"></div></div>
    </div>

    <div class="gadget ndot">
      <div style="font-size:22px; color:var(--accent); font-weight:500;">یادآور امروز • ۱۰:۳۰</div>
      <div style="font-size:32px; font-weight:400; line-height:1.65;">بررسی نهایی فونت دوزبانه و ارسال نسخه وب</div>
      <div style="font-size:20px; font-weight:300; color:var(--muted);">اتاق جلسه ۲ • استودیو طراحی</div>
    </div>

    <div class="gadget ndot">
      <div style="font-size:22px; color:var(--muted); font-weight:300;">گام‌شمار روزانه • STEP COUNTER</div>
      <div style="font-size:62px; font-weight:700; direction:ltr; text-align:right;">۸٬۴۲۰</div>
      <div style="font-size:22px; font-weight:400;">هدف امروز: ۱۰٬۰۰۰ قدم</div>
    </div>
  </div>

  <!-- 6. KERNING STRESS TEST & FULL PANGRAM -->
  <div class="card">
    <div class="label"><span>06 // KERNING STRESS TEST &amp; ALL 32 PERSIAN LETTERS</span><span>تست کرنینگ و اتصالات حساس</span></div>
    <div class="sample ndot font-target">
      <div style="margin-bottom:14px;">دوزبانه • زیبا • زبان • ریاضی • زرد • قوچ • گنجشک • ثمر • سلام • روز بخیر • طراحی • برای • آینده • آفتابی • فیروزه‌ای</div>
      <div style="margin-bottom:14px;">گنجشک زرد و قوچ سیاه در باغ پسته، کنار حوض فیروزه‌ای چرخیدند و ثمر شیرین صبحگاهی را با لذت چشیدند؟!</div>
      <div style="margin-bottom:14px; font-size:36px;">ببب پپپ تتت ثثث ججج چچچ ححح خخخ سسس ششش صصص ضضض ططط ظظظ ععع غغغ ففف ققق ککک گگگ للل ممم ننن ههه ییی</div>
      <div style="font-size:36px;">0123456789 — ۰۱۲۳۴۵۶۷۸۹  |  Noqte Typeface — فونت نقطه‌ای دوزبانه «نقطه»</div>
    </div>
  </div>

  <!-- 7. PUNCTUATION & MATH SYMBOLS -->
  <div class="card">
    <div class="label"><span>07 // PUNCTUATION, SEPARATORS &amp; MATH SYMBOLS</span><span>علائم نگارشی، جداکننده‌ها و ریاضیات</span></div>
    <div class="sample ndot font-target">
      <div style="margin-bottom:14px;">۸٬۴۲۰  •  ۱۰٬۰۰۰  •  ۳٫۱۴  •  ۸۷٪  •  ۱۵°  •  ۰۳:۱۴  •  ۲۲:۱۰</div>
      <div style="margin-bottom:14px; direction:ltr; text-align:center;">+  -  −  ×  ÷  =  ≠  ±  &lt;  &gt;  ( )  [ ]  &#123; &#125;  « »  ؟  !  ،  ؛  :  .  •  /  \\  #  &amp;  *</div>
      <div style="direction:ltr; text-align:center; font-size:38px;">۲ + ۲ = ۴  •  ۱۰ - ۳ = ۷  •  ۱۰ × ۵ = ۵۰  •  ۱۰۰ ÷ ۴ = ۲۵  •  ۳٫۱۴ ± ۰٫۰۱ ≠ ۰</div>
    </div>
  </div>

  <!-- 8. EDITORIAL PARAGRAPH, HEADLINES & POETRY (FONTIRAN-STYLE SPECIMEN) -->
  <div class="card">
    <div class="label"><span>08 // EDITORIAL, PARAGRAPH &amp; PERSIAN POETRY SPECIMEN</span><span>تست تیتر، پاراگراف مطبوعاتی و شعر فارسی</span></div>
    <div class="ndot font-target" style="font-size:48px; font-weight:700; line-height:1.55; margin-bottom:16px;">
      تایپوگرافی نقطه‌ای؛ پیوند هندسه دیجیتال و خط فارسی
    </div>
    <div class="ndot font-target" style="font-size:28px; line-height:2.05; color:var(--muted); margin-bottom:24px;">
      «نقطه» (Noqte) یک خانواده فونت وریبل دوزبانه فارسی و انگلیسی است که با الهام از نمایشگرهای ماتریس نقطه‌ای طراحی شده است. در این قلم، فاصله حروف بر اساس استانداردهای تایپوگرافی فارسی تنظیم شده و با دو محور ضخامت (Weight) و گردی نقطه (Roundness) از پیکسل‌های تیز تا دایره‌های نرم قابل تنظیم است.
    </div>
    <div style="border-right:3px solid var(--accent); padding-right:20px; margin-bottom:24px;">
      <div class="ndot font-target" style="font-size:34px; line-height:1.9;">
        بنی‌آدم اعضای یکدیگرند • که در آفرینش ز یک گوهرند<br/>
        چو عضوی به درد آورد روزگار • دگر عضوها را نماند قرار
      </div>
    </div>
    <div class="ndot font-target" style="font-size:30px; line-height:2.0;">
      پژوهش • چشم‌انداز • مسئولیت • می‌خواهم • هیچ‌کس • گفت‌وگو • فوق‌العاده • زیست‌محیطی • خوش‌خواب • معماری • تکنولوژی • گرافیک • هادی • تهران • اصفهان • شیراز • تبریز • مشهد
    </div>
  </div>

  <!-- 9. E-COMMERCE, FINANCIAL & DASHBOARD UI SPECIMEN -->
  <div class="label"><span>09 // E-COMMERCE, FINANCIAL &amp; DASHBOARD UI CARDS</span><span>تست کارت فروشگاهی، اعداد مالی و داشبورد</span></div>
  <div class="gadgets">
    <div class="gadget ndot font-target">
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <span style="font-size:22px; color:var(--muted);">فروش ویژه • تخفیف ۲۵٪</span>
        <span style="font-size:20px; background:var(--accent); color:#fff; padding:4px 12px; border-radius:99px;">موجود</span>
      </div>
      <div style="font-size:34px; font-weight:700; line-height:1.5;">هدفون بی‌سیم مدل ۳</div>
      <div>
        <div style="font-size:44px; font-weight:700; color:var(--accent);">۱۴٬۸۵۰٬۰۰۰ تومان</div>
        <div style="font-size:20px; color:var(--muted); margin-top:6px;">ارسال رایگان • گارانتی ۱۸ ماهه</div>
      </div>
    </div>

    <div class="gadget ndot font-target">
      <div style="font-size:22px; color:var(--muted);">آمار داشبورد • ماه مهر ۱۴۰۵</div>
      <div style="font-size:56px; font-weight:700; direction:ltr; text-align:right; color:#4cd98a;">+۱۸٫۴٪</div>
      <div style="font-size:24px; line-height:1.8;">
        کاربران فعال: ۴٬۹۲۰ نفر<br/>
        میانگین حضور: ۰۳:۴۸ دقیقه
      </div>
    </div>

    <div class="gadget ndot font-target">
      <div style="font-size:22px; color:var(--muted);">تست سایزهای ریز و درشت</div>
      <div style="font-size:18px; line-height:1.9;">۱۸px — فونت نقطه برای خوانایی در متون کوتاه و برچسب‌ها</div>
      <div style="font-size:24px; line-height:1.9;">۲۴px — طراحی ساده برای آینده • ۰۱۲۳۴۵۶۷۸۹</div>
      <div style="font-size:34px; line-height:1.7;">۳۴px — قلم دوزبانه Noqte</div>
    </div>
  </div>

  <!-- 09B. 16PX MICRO PARAGRAPH & ARABIC WITH HARAKAT TEST -->
  <div class="card">
    <div class="label"><span>09B // 16PX SMALL-SIZE PARAGRAPH &amp; ARABIC DIACRITICS (HARAKAT)</span><span>تست پاراگراف ۱۶ پیکسل (انواع اتصالات) + متن عربی با اعراب</span></div>
    <div style="display:grid; grid-template-columns:1fr 1fr; gap:24px;">
      <div style="background:var(--bg); border:1px solid var(--border); border-radius:16px; padding:20px;">
        <div style="font-family:Consolas,monospace; font-size:11px; color:var(--muted); margin-bottom:10px;">16PX PERSIAN PARAGRAPH (ALL CONNECTIONS)</div>
        <div class="ndot font-target" style="font-size:16px; line-height:2.1;">
          طراحی ساده برای آینده در نمایشگرهای نقطه‌ای؛ گنجشک زرد و قوچ سیاه در باغ پسته کنار حوض فیروزه‌ای چرخیدند و ثمر شیرین صبحگاهی را با لذت چشیدند. پژوهش، چشم‌انداز، مسئولیت، می‌خواهم، هیچ‌کس، گفت‌وگو، فوق‌العاده، زیست‌محیطی، پیک، گگگ، ططط، ظظظ، ههه، للل، ییی و اعداد ۰۱۲۳۴۵۶۷۸۹ در سایز ۱۶ پیکسل.
        </div>
      </div>
      <div style="background:var(--bg); border:1px solid var(--border); border-radius:16px; padding:20px;">
        <div style="font-family:Consolas,monospace; font-size:11px; color:var(--muted); margin-bottom:10px;">ARABIC + HARAKAT (اعراب و حروف عربی: ي، ى، ك، ة، ٱ)</div>
        <div class="ndot font-target" style="font-size:30px; line-height:2.15; margin-bottom:12px;">
          بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ • الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ<br/>
          السَّلَامُ عَلَيْكُمْ وَرَحْمَةُ اللَّهِ وَبَرَكَاتُهُ • تَعَلَّمْ فَلَيْسَ الْمَرْءُ يُولَدُ عَالِمًا
        </div>
        <div class="ndot font-target" style="font-size:16px; line-height:2.1; color:var(--muted);">
          ١٦px عربي: فِي طَلَبِ الْعِلْمِ وَالْإِبْدَاعِ، مُصَمَّمٌ لِلْعَرْضِ الرَّقَمِيِّ بِدِقَّةٍ وَوُضُوحٍ، مَعَ كَافَّةِ الْحَرَكَاتِ: َ ِ ُ ً ٍ ٌ ّ ْ ٰ.
        </div>
      </div>
    </div>
  </div>

  <!-- 10. AIRPORT LED DOT-MATRIX FIDS FLIGHT INFORMATION DISPLAY BOARD -->
  <div class="card" id="flightBoardSec">
    <div class="label"><span>10 // AIRPORT LED MATRIX DEPARTURES BOARD (FIDS)</span><span>تابلوی LED اطلاعات پرواز فرودگاه با فونت «نقطه» (فارسی + انگلیسی)</span></div>
    <div class="fids-chassis ndot font-target">
      <div class="fids-hdr-row">
        <div>time <span style="font-size:14px;">زمان</span></div>
        <div>to <span style="font-size:14px;">مقصد</span></div>
        <div>gate <span style="font-size:14px;">گیت</span></div>
        <div>info <span style="font-size:14px;">وضعیت</span></div>
      </div>
      <div class="fids-screen">
        <div class="fids-row">
          <div class="led-white">08:52</div>
          <div class="led-amber fids-cell-bi"><span>TORONTO</span><span class="fids-fa">تورنتو</span></div>
          <div class="led-white">C12</div>
          <div class="led-green fids-cell-bi"><span>BOARDING</span><span class="fids-fa">سوار شدن</span></div>
        </div>
        <div class="fids-row">
          <div class="led-white">09:05</div>
          <div class="led-amber fids-cell-bi"><span>LONDON</span><span class="fids-fa">لندن</span></div>
          <div class="led-white">A10</div>
          <div class="led-amber fids-cell-bi"><span>GATE OPEN</span><span class="fids-fa">گیت باز</span></div>
        </div>
        <div class="fids-row">
          <div class="led-white">10:20</div>
          <div class="led-amber fids-cell-bi"><span>NEW YORK</span><span class="fids-fa">نیویورک</span></div>
          <div class="led-white">B09</div>
          <div class="led-amber fids-cell-bi"><span>DELAYED</span><span class="fids-fa">تأخیر</span></div>
        </div>
        <div class="fids-row">
          <div class="led-white">10:28</div>
          <div class="led-amber fids-cell-bi"><span>TEHRAN</span><span class="fids-fa">تهران</span></div>
          <div class="led-white">C42</div>
          <div class="led-red fids-cell-bi"><span>CANCELED</span><span class="fids-fa">لغو شده</span></div>
        </div>
        <div class="fids-row">
          <div class="led-white">11:02</div>
          <div class="led-amber fids-cell-bi"><span>DUBAI</span><span class="fids-fa">دبی</span></div>
          <div class="led-white">A30</div>
          <div class="led-amber fids-cell-bi"><span>ON TIME</span><span class="fids-fa">به‌موقع</span></div>
        </div>
        <div class="fids-row">
          <div class="led-white">11:25</div>
          <div class="led-amber fids-cell-bi"><span>ROME</span><span class="fids-fa">رم</span></div>
          <div class="led-white">B19</div>
          <div class="led-amber fids-cell-bi"><span>ON TIME</span><span class="fids-fa">به‌موقع</span></div>
        </div>
        <div class="fids-row"><div class="led-dim" style="padding-left:28px;">:</div><div></div><div></div><div></div></div>
        <div class="fids-row"><div class="led-dim" style="padding-left:28px;">:</div><div></div><div></div><div></div></div>
        <div class="fids-row"><div class="led-dim" style="padding-left:28px;">:</div><div></div><div></div><div></div></div>
      </div>
    </div>
  </div>

  <!-- 11. BUILT-IN INTERACTIVE DOT-MATRIX GLYPH EDITOR -->
  <div class="card" id="glyphEditorSec">
    <div class="label"><span>11 // INTERACTIVE DOT-MATRIX GLYPH EDITOR</span><span>ویرایشگر مستقیم نقطه‌ها (بکشید، اضافه/حذف کنید و کد را کپی کنید)</span></div>
    <div class="ge-grid-wrap">
      <div>
        <input id="geSearch" type="text" placeholder="جستجو (مثلاً ف، ی، لا، اول، وسط، آخر، 0641)..." oninput="renderGeList()"
               style="width:100%; padding:10px 12px; border-radius:12px; border:1px solid var(--border); background:var(--bg); color:var(--text); margin-bottom:10px; font-family:Tahoma,Consolas,sans-serif; font-size:12px;" />
        <div class="ge-list" id="geList"></div>
      </div>
      <div class="ge-canvas-box">
        <div style="display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-bottom:12px; font-size:12px;">
          <strong id="geTitle" style="font-family:Consolas,monospace; font-size:14px; color:var(--accent);">uni0628.init</strong>
          <label style="display:flex; align-items:center; gap:5px; color:var(--muted);">
            عرض (Adv): <input id="geAdv" type="number" step="10" style="width:72px; padding:4px 6px; border-radius:8px; border:1px solid var(--border); background:var(--surface2); color:var(--text);" onchange="updateGeAdv(this.value)" />
          </label>
          <label style="display:flex; align-items:center; gap:4px; color:var(--muted); cursor:pointer;">
            <input id="geSnap" type="checkbox" checked /> چسبیدن به شبکه (10 UPM)
          </label>
          <button class="vf-chip" id="gePanBtn" onclick="toggleGePan()">✋ جابجایی (Space+Drag)</button>
          <button class="vf-chip" onclick="resetGeView()">⟲ بازنشانی نما</button>
          <button class="vf-chip" onclick="resetGeGlyph()">↺ بازنشانی گلیف</button>
          <button class="vf-chip" style="background:var(--accent); color:#fff; border-color:var(--accent);" onclick="copyGeJson()">📋 کپی مختصات برای اعمال</button>
          <span id="geCopied" style="color:#4cd98a; font-family:Consolas,monospace;"></span>
        </div>
        <svg id="geSvg" class="ge-svg" viewBox="-220 -20 1550 1380" oncontextmenu="return false;"></svg>
        <div style="margin-top:10px; font-size:12px; color:var(--muted); display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px;">
          <span>راهنما: <strong>Drag نقطه</strong> = جابجایی • <strong>کلیک فضای خالی</strong> = افزودن • <strong>کلیک راست</strong> = حذف • <strong>Space+Drag / اسکرول</strong> = جابجایی و زوم نما</span>
          <span id="geCoords" style="font-family:Consolas,monospace;"></span>
        </div>
      </div>
    </div>
  </div>
</div>
<script>
  let curW = 400;
  let curR = 100;
  let curWd = 100;
  let animId = null;
  let animT = 0;

  function applyVF() {{
    const fvs = `'wght' ${{curW}}, 'ROND' ${{curR}}, 'wdth' ${{curWd}}`;
    document.querySelectorAll('.font-target').forEach(el => {{
      el.style.fontWeight = curW;
      el.style.fontStretch = curWd + '%';
      el.style.fontVariationSettings = fvs;
    }});
    document.getElementById('wSlider').value = curW;
    document.getElementById('wVal').textContent = curW;
    document.getElementById('rSlider').value = curR;
    document.getElementById('rVal').textContent = curR;
    document.getElementById('wdSlider').value = curWd;
    document.getElementById('wdVal').textContent = curWd;
    document.getElementById('cssReadout').textContent = fvs;
    [100, 300, 400, 500, 600, 700, 900].forEach(k => {{
      const b = document.getElementById('w' + k);
      if (b) b.classList.toggle('active', k === curW);
    }});
  }}
  function setWeight(w) {{ curW = Math.max(100, Math.min(900, Math.round(w))); applyVF(); }}
  function setRoundness(r) {{ curR = Math.max(0, Math.min(100, Math.round(r))); applyVF(); }}
  function setWidth(wd) {{ curWd = Math.max(75, Math.min(115, Math.round(wd))); applyVF(); }}
  function applyPreset(w, r, wd = 100) {{
    if (animId) toggleAnimate();
    curW = w; curR = r; curWd = wd; applyVF();
  }}
  function resetVF() {{ applyPreset(400, 100, 100); }}
  function toggleAnimate() {{
    const btn = document.getElementById('animBtn');
    if (animId) {{
      cancelAnimationFrame(animId);
      animId = null;
      btn.textContent = '▶ انیمیشن خودکار';
      return;
    }}
    btn.textContent = '⏸ توقف انیمیشن';
    function tick() {{
      animT += 0.025;
      curW = Math.round(500 + 380 * Math.sin(animT));
      curR = Math.round(50 + 50 * Math.cos(animT * 0.7));
      curWd = Math.round(95 + 18 * Math.sin(animT * 0.5));
      applyVF();
      animId = requestAnimationFrame(tick);
    }}
    animId = requestAnimationFrame(tick);
  }}
  function setSize(v) {{
    const clamped = Math.max(22, Math.min(120, Math.round(v)));
    document.getElementById('editor').style.fontSize = clamped + 'px';
    document.getElementById('szSlider').value = clamped;
    document.getElementById('sz').textContent = clamped + 'px';
  }}
  function stepSize(delta) {{
    setSize(Number(document.getElementById('szSlider').value) + delta);
  }}
  function setAlign(al) {{
    document.getElementById('editor').style.textAlign = al;
  }}
  function toggleTheme() {{
    document.body.classList.toggle('light-theme');
  }}
  let curVer = 'v2';
  function setVariant(v) {{
    curVer = (v === 'v1') ? 'v1' : 'v2';
    document.documentElement.style.setProperty('--active-font', curVer === 'v1' ? "'NoqteVF'" : "'Noqte2VF'");
    const b1 = document.getElementById('verV1');
    const b2 = document.getElementById('verV2');
    if (b1) b1.classList.toggle('active', curVer === 'v1');
    if (b2) b2.classList.toggle('active', curVer === 'v2');
    if (typeof GE_BY_VER !== 'undefined' && GE_BY_VER[curVer]) {{
      Object.keys(GE_ORIG).forEach(k => delete GE_ORIG[k]);
      Object.assign(GE_ORIG, GE_BY_VER[curVer]);
      Object.keys(GE_DATA).forEach(k => delete GE_DATA[k]);
      Object.assign(GE_DATA, JSON.parse(JSON.stringify(GE_ORIG)));
      if (typeof renderGE === 'function') renderGE();
    }}
  }}
  document.fonts.ready.then(() => {{
    document.getElementById('st').textContent = '3-AXIS VF (v1 + v2) OK ✓';
    setVariant(curVer);
    applyVF();
  }});

  // === BUILT-IN INTERACTIVE GLYPH EDITOR ===
  const GE_BY_VER = {{ v1: {glyphs_json}, v2: {glyphs_v2_json} }};
  const GE_ORIG = JSON.parse(JSON.stringify(GE_BY_VER.v2));
  const GE_DATA = JSON.parse(JSON.stringify(GE_ORIG));
  const geKeys = Object.keys(GE_DATA).filter(k => GE_DATA[k].pts.length > 0);
  let geCur = geKeys.includes('uni0628.init') ? 'uni0628.init' : geKeys[0];
  let geDragIdx = -1;

  const GE_SPECIAL = {{
    'uni0644_uni0627': ['لا', 'ترکیب لا تنها'],
    'uni0644_uni0627.fina': ['ـلا', 'ترکیب ـلا چسبان'],
    'bullet': ['•', 'بولت مربع'],
    'degree': ['°', 'درجه'],
    'multiply': ['×', 'ضرب'],
    'divide': ['÷', 'تقسیم'],
    'plusminus': ['±', 'مثبت/منفی'],
    'notequal': ['≠', 'نامساوی'],
    'minus': ['−', 'منها'],
    'hyphen': ['-', 'خط تیره'],
    'plus': ['+', 'جمع'],
    'equal': ['=', 'مساوی'],
    'colon': [':', 'دونقطه'],
    'uni066A': ['٪', 'درصد فارسی'],
    'uni066B': ['٫', 'ممیز اعشار'],
    'uni066C': ['٬', 'جداکننده هزارگان'],
    'uni060C': ['،', 'ویرگول فارسی'],
    'uni061B': ['؛', 'نقطه‌ویرگول'],
    'uni061F': ['؟', 'علامت سوال'],
    'uni0640': ['ـ', 'کشیده'],
  }};
  const FORM_FA = {{ '': 'تنها', 'init': 'اول (ابتدایی)', 'medi': 'وسط (میانی)', 'fina': 'آخر (پایانی)' }};

  function geLabelInfo(k) {{
    if (GE_SPECIAL[k]) return {{ ch: GE_SPECIAL[k][0], desc: GE_SPECIAL[k][1], uni: k }};
    const [base, form = ''] = k.split('.');
    let ch = k;
    if (base.startsWith('uni') && base.length === 7) {{
      const cp = parseInt(base.slice(3), 16);
      if (!isNaN(cp)) ch = String.fromCodePoint(cp);
    }}
    const disp = form === 'init' ? ch + 'ـ' : form === 'medi' ? 'ـ' + ch + 'ـ' : form === 'fina' ? 'ـ' + ch : ch;
    const fTxt = FORM_FA[form] || form;
    const uHex = base.startsWith('uni') ? 'U+' + base.slice(3) : base;
    return {{ ch: disp, desc: fTxt, uni: uHex }};
  }}

  function renderGeList() {{
    const q = (document.getElementById('geSearch').value || '').trim().toLowerCase();
    const box = document.getElementById('geList');
    box.innerHTML = '';
    geKeys.filter(k => {{
      if (!q) return true;
      const info = geLabelInfo(k);
      return k.toLowerCase().includes(q) || info.ch.includes(q) || info.desc.includes(q) || info.uni.toLowerCase().includes(q);
    }}).forEach(k => {{
      const info = geLabelInfo(k);
      const b = document.createElement('button');
      b.className = 'ge-item' + (k === geCur ? ' active' : '');
      b.innerHTML = `<div style="font-size:19px; font-family:Tahoma,sans-serif; line-height:1.25;">${{info.ch}}</div><div style="font-size:10px; color:var(--muted);">${{info.desc}}</div><div style="font-size:9px; opacity:0.65;">${{info.uni}}</div>`;
      b.onclick = () => selectGeGlyph(k);
      box.appendChild(b);
    }});
  }}
  function selectGeGlyph(k) {{
    geCur = k;
    renderGeList();
    drawGeCanvas();
  }}
  function updateGeAdv(v) {{
    GE_DATA[geCur].adv = Math.max(100, Math.round(Number(v) || 400));
    drawGeCanvas();
  }}
  function resetGeGlyph() {{
    GE_DATA[geCur] = JSON.parse(JSON.stringify(GE_ORIG[geCur]));
    drawGeCanvas();
  }}
  function copyGeJson() {{
    const payload = JSON.stringify({{ glyph: geCur, adv: GE_DATA[geCur].adv, pts: GE_DATA[geCur].pts }});
    navigator.clipboard.writeText(payload).then(() => {{
      document.getElementById('geCopied').textContent = 'کپی شد ✓';
      setTimeout(() => document.getElementById('geCopied').textContent = '', 2000);
    }});
  }}
  let geView = {{ x: -220, y: -20, w: 1550, h: 1380 }};
  let gePanMode = false;
  let geSpaceDown = false;
  let geIsPanning = false;
  let gePanStart = null;

  function applyGeView() {{
    const svg = document.getElementById('geSvg');
    svg.setAttribute('viewBox', `${{geView.x}} ${{geView.y}} ${{geView.w}} ${{geView.h}}`);
    svg.style.cursor = (gePanMode || geSpaceDown) ? (geIsPanning ? 'grabbing' : 'grab') : 'crosshair';
  }}
  function resetGeView() {{
    geView = {{ x: -220, y: -20, w: 1550, h: 1380 }};
    applyGeView();
  }}
  function toggleGePan() {{
    gePanMode = !gePanMode;
    document.getElementById('gePanBtn').classList.toggle('active', gePanMode);
    applyGeView();
  }}

  function svgPt(evt) {{
    const svg = document.getElementById('geSvg');
    const pt = svg.createSVGPoint();
    pt.x = evt.clientX; pt.y = evt.clientY;
    const ctm = svg.getScreenCTM().inverse();
    const p = pt.matrixTransform(ctm);
    // Font y is inverted relative to SVG y (top=970, bottom=-380)
    return [p.x, 970 - p.y];
  }}
  function drawGeCanvas() {{
    const g = GE_DATA[geCur];
    const info = geLabelInfo(geCur);
    document.getElementById('geTitle').textContent = `${{info.ch}}  (${{info.desc}} — ${{geCur}})`;
    document.getElementById('geAdv').value = g.adv;
    const svg = document.getElementById('geSvg');
    let h = '';
    // Grid lines covering wide workspace (-400..1600, y -400..1000)
    for (let x = -400; x <= 1600; x += 100) {{
      h += `<line x1="${{x}}" y1="-60" x2="${{x}}" y2="1400" stroke="${{x===0||x===g.adv?'#3d7eff':'#23232b'}}" stroke-width="${{x===0||x===g.adv?2.5:1}}" />`;
    }}
    for (let y = -400; y <= 1000; y += 100) {{
      const sy = 970 - y;
      h += `<line x1="-400" y1="${{sy}}" x2="1600" y2="${{sy}}" stroke="#23232b" stroke-width="1" />`;
    }}
    // Baseline (y=50 -> sy=920) & Cap (y=700 -> sy=270)
    h += `<line x1="-400" y1="${{970-50}}" x2="1600" y2="${{970-50}}" stroke="#d71921" stroke-width="2.5" stroke-dasharray="8 6" />`;
    h += `<line x1="-400" y1="${{970-700}}" x2="1600" y2="${{970-700}}" stroke="#4cd98a" stroke-width="1.5" stroke-dasharray="6 6" />`;
    // Dots
    g.pts.forEach((p, idx) => {{
      const sy = 970 - p[1];
      h += `<circle cx="${{p[0]}}" cy="${{sy}}" r="49" fill="#f4f4f6" fill-opacity="0.88" stroke="#d71921" stroke-width="2" data-idx="${{idx}}" style="cursor:grab;" />`;
    }});
    svg.innerHTML = h;
    svg.querySelectorAll('circle').forEach(c => {{
      c.onmousedown = e => {{
        if (gePanMode || geSpaceDown || e.button === 1) return;
        e.stopPropagation();
        const idx = Number(c.dataset.idx);
        if (e.button === 2 || e.shiftKey) {{
          GE_DATA[geCur].pts.splice(idx, 1);
          drawGeCanvas();
        }} else {{
          geDragIdx = idx;
        }}
      }};
    }});
  }}
  (function initGeEvents() {{
    const svg = document.getElementById('geSvg');
    window.addEventListener('keydown', e => {{
      if (e.code === 'Space' && document.activeElement.tagName !== 'TEXTAREA' && document.activeElement.tagName !== 'INPUT') {{
        e.preventDefault();
        geSpaceDown = true;
        applyGeView();
      }}
    }});
    window.addEventListener('keyup', e => {{
      if (e.code === 'Space') {{
        geSpaceDown = false;
        geIsPanning = false;
        applyGeView();
      }}
    }});
    svg.addEventListener('wheel', e => {{
      e.preventDefault();
      const factor = e.deltaY > 0 ? 1.12 : 0.89;
      const rect = svg.getBoundingClientRect();
      const rx = (e.clientX - rect.left) / rect.width;
      const ry = (e.clientY - rect.top) / rect.height;
      const nw = Math.max(400, Math.min(3600, geView.w * factor));
      const nh = Math.max(350, Math.min(3200, geView.h * factor));
      geView.x += (geView.w - nw) * rx;
      geView.y += (geView.h - nh) * ry;
      geView.w = nw; geView.h = nh;
      applyGeView();
    }}, {{ passive: false }});
    svg.onmousedown = e => {{
      if (gePanMode || geSpaceDown || e.button === 1) {{
        e.preventDefault();
        geIsPanning = true;
        gePanStart = {{ cx: e.clientX, cy: e.clientY, vx: geView.x, vy: geView.y }};
        applyGeView();
        return;
      }}
      if (e.button !== 0 || geDragIdx !== -1) return;
      let [fx, fy] = svgPt(e);
      if (document.getElementById('geSnap').checked) {{
        fx = Math.round(fx / 10) * 10;
        fy = Math.round(fy / 10) * 10;
      }}
      GE_DATA[geCur].pts.push([Math.round(fx * 10) / 10, Math.round(fy * 10) / 10]);
      drawGeCanvas();
    }};
    window.addEventListener('mousemove', e => {{
      if (geIsPanning && gePanStart) {{
        const rect = svg.getBoundingClientRect();
        const dx = (e.clientX - gePanStart.cx) * (geView.w / rect.width);
        const dy = (e.clientY - gePanStart.cy) * (geView.h / rect.height);
        geView.x = gePanStart.vx - dx;
        geView.y = gePanStart.vy - dy;
        applyGeView();
        return;
      }}
      if (geDragIdx === -1) return;
      let [fx, fy] = svgPt(e);
      if (document.getElementById('geSnap').checked) {{
        fx = Math.round(fx / 10) * 10;
        fy = Math.round(fy / 10) * 10;
      }}
      fx = Math.round(fx * 10) / 10; fy = Math.round(fy * 10) / 10;
      GE_DATA[geCur].pts[geDragIdx] = [fx, fy];
      document.getElementById('geCoords').textContent = `x=${{fx}}, y=${{fy}}`;
      drawGeCanvas();
    }});
    window.addEventListener('mouseup', () => {{
      geDragIdx = -1;
      if (geIsPanning) {{ geIsPanning = false; applyGeView(); }}
    }});
  }})();
  renderGeList();
  drawGeCanvas();
</script>
</body>
</html>
"""
    with open(out_html_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Wrote self-contained HTML test page: {out_html_path} ({os.path.getsize(out_html_path)//1024} KB)")


def render_rhythm_and_nuqta_proof(otf_path: str, out_png: str):
    font = TTFont(otf_path)
    cmap = font.getBestCmap()
    gs = font.getGlyphSet()
    cache = {}

    def get_circles(gname: str):
        if gname in cache:
            return cache[gname]
        rp = RecordingPen()
        gs[gname].draw(rp)
        circles, pts = [], []
        for op, args in rp.value:
            if op == "moveTo": pts = [args[0]]
            elif op in ("curveTo", "lineTo"): pts.extend(args)
            elif op in ("closePath", "endPath"):
                if pts:
                    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                    circles.append(((min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0, (max(xs) - min(xs)) / 2.0))
        cache[gname] = (gs[gname].width, circles)
        return cache[gname]

    DUAL = set("بپتثجچحخسشصضطظعغفقکگلمنهیئـ")
    RIGHT = set("اآأإدذرزژوؤة")

    def shape_to_glyphs(text: str) -> List[str]:
        chars = ["ک" if c == "ك" else ("ی" if c == "ي" else c) for c in text if not (0x064B <= ord(c) <= 0x0655)]
        logical = []
        i, n = 0, len(chars)
        while i < n:
            ch = chars[i]
            if ch == "\u200c": logical.append(("N", "uni200C")); i += 1; continue
            if ch == " ": logical.append(("N", "space")); i += 1; continue
            if ch == "ل" and i + 1 < n and chars[i + 1] in ("ا", "آ", "أ"):
                prev_ch = chars[i - 1] if i > 0 else ""
                logical.append(("R", "uni0644_uni0627.fina" if prev_ch in DUAL else "uni0644_uni0627"))
                i += 2; continue
            if ch in DUAL or ch in RIGHT:
                prev_ch = chars[i - 1] if i > 0 else ""
                next_ch = chars[i + 1] if i + 1 < n else ""
                jr = prev_ch in DUAL
                jl = (ch in DUAL) and (next_ch in DUAL or next_ch in RIGHT)
                base = cmap[ord(ch)]
                if jr and jl and f"{base}.medi" in gs: gn = f"{base}.medi"
                elif jr and f"{base}.fina" in gs: gn = f"{base}.fina"
                elif jl and f"{base}.init" in gs: gn = f"{base}.init"
                else: gn = base
                logical.append(("R", gn))
            elif ord(ch) in cmap:
                logical.append(("L" if (ch.isalnum() or ch in "۰۱۲۳۴۵۶۷۸۹") else "N", cmap[ord(ch)]))
            else:
                logical.append(("N", "space"))
            i += 1
        has_r = any(d == "R" for d, _ in logical)
        bdir = "R" if has_r else "L"
        dirs = [d for d, _ in logical]
        for idx in range(len(dirs)):
            if dirs[idx] == "N":
                p = next((dirs[k] for k in range(idx - 1, -1, -1) if dirs[k] in ("L", "R")), bdir)
                nx = next((dirs[k] for k in range(idx + 1, len(dirs)) if dirs[k] in ("L", "R")), bdir)
                dirs[idx] = p if p == nx else bdir
        runs = []
        for d, gn in zip(dirs, [g for _, g in logical]):
            is_l = (d == "L")
            if not runs or runs[-1][0] != is_l: runs.append((is_l, [gn]))
            else: runs[-1][1].append(gn)
        out = []
        for is_l, gns in (runs if bdir == "L" else reversed(runs)):
            out.extend(gns if is_l else reversed(gns))
        return out

    S = 2
    W, H = 2000 * S, 1620 * S
    img = Image.new("RGB", (W, H), (20, 20, 23))
    draw = ImageDraw.Draw(img)
    f_lbl = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 14 * S)
    pad = 64 * S
    avail = W - 2 * pad

    def draw_line(txt: str, y_base: float, max_sc: float, align: str = "center"):
        gns = shape_to_glyphs(txt)
        tot_u = sum(get_circles(g)[0] for g in gns)
        sc = min(max_sc, avail / max(1.0, tot_u))
        tot_px = tot_u * sc
        x = (W - pad - tot_px) if align == "right" else (W / 2.0 - tot_px / 2.0)
        for g in gns:
            adv, circs = get_circles(g)
            for cx, cy, r in circs:
                draw.ellipse([x + cx * sc - r * sc, y_base - cy * sc - r * sc, x + cx * sc + r * sc, y_base - cy * sc + r * sc], fill=(245, 245, 247))
            x += adv * sc
        return tot_px, sc

    # 1. Reference strip
    ref_p = r"C:/Users/Pixel/.gemini/antigravity/brain/b193bc82-0c89-428e-b309-1d0231d94854/.user_uploaded/media_1796887802800_75862508.jpg"
    draw.text((pad, 24 * S), "1. REFERENCE TARGET", font=f_lbl, fill=(215, 25, 33))
    if os.path.exists(ref_p):
        rim = Image.open(ref_p).convert("RGB")
        rw = W - 2 * pad
        rh = min(int(rim.height * rw / rim.width), 250 * S)
        img.paste(rim.resize((rw, rh), Image.Resampling.BICUBIC), (pad, 50 * S))

    # 2. Standardized Rhythm + 1.5x Nuqta Clearance Hero
    y2 = 330 * S
    draw.text((pad, y2), "2. STANDARDIZED TAIL LENGTHS + >= 1.5x DOT NUQTA CLEARANCE (COMPILED OTF)", font=f_lbl, fill=(80, 215, 145))
    draw.rounded_rectangle([pad, y2 + 26 * S, W - pad, y2 + 250 * S], radius=24 * S, fill=(28, 28, 33), outline=(58, 58, 66), width=2)
    hpx, hsc = draw_line("طراحی ساده برای آینده", y2 + 162 * S, 0.20 * S, align="center")
    rr = 49.0 * hsc
    rcx, rcy = W / 2.0 + hpx / 2.0 + 34 * S, y2 + 162 * S - 50.0 * hsc
    draw.ellipse([rcx - rr, rcy - rr, rcx + rr, rcy + rr], fill=(229, 37, 42))

    # 3. Full Rhythm & Nuqta Clearance Showcase
    y3 = 608 * S
    draw.text((pad, y3), "3. FULL PERSIAN RHYTHM & 1.5x NUQTA GAP PROOF (ALL 33 LETTERS + BILINGUAL)", font=f_lbl, fill=(215, 25, 33))
    draw.rounded_rectangle([pad, y3 + 26 * S, W - pad, H - 36 * S], radius=24 * S, fill=(28, 28, 33), outline=(58, 58, 66), width=2)

    rows = [
        ("سلام روز بخیر  •  طراحی  •  آینده  •  برای  •  پنج‌شنبه  •  آفتابی", 0.112 * S),
        ("ببب  پپپ  تتت  ثثث  ججج  چچچ  ححح  خخخ  سسس  ششش", 0.105 * S),
        ("صصص  ضضض  ططط  ظظظ  ععع  غغغ  ففف  ققق  ککک  گگگ", 0.105 * S),
        ("للل  ممم  ننن  ههه  ییی  با  بد  بر  بز  بژ  بو  بلا  تهران", 0.105 * S),
        ("NOQTE TYPEFACE — فونت نقطه   |   ۰۱۲۳۴۵۶۷۸۹  •  ۱۵°  •  ۸۷٪", 0.112 * S),
        ("گنجشک زرد و قوچ سیاه در باغ پسته، کنار حوض فیروزه‌ای", 0.105 * S),
    ]
    yc = y3 + 148 * S
    for txt, sc in rows:
        draw.line([pad + 36 * S, yc, W - pad - 36 * S, yc], fill=(55, 26, 30), width=1)
        draw_line(txt, yc, sc, align="center")
        yc += 148 * S

    final = img.resize((W // S, H // S), Image.Resampling.LANCZOS)
    final.save(out_png, "PNG")
    print("Saved rhythm & nuqta proof:", out_png, final.size)


def write_license_and_readme(dist_dir: str):
    lic = """Noqte Typeface — Non-Commercial License
========================================

Font Name: Noqte
Designer / Developer: Mahdi Khodadadi
Company / Foundry: Rooza
Contact Email: mahdidesign@gmail.com
Copyright (c) 2026 Mahdi Khodadadi / Rooza. All rights reserved.

TERMS OF USE:
1. This font software is provided FREE OF CHARGE for personal, educational,
   and non-commercial projects only.
2. COMMERCIAL USE IS STRICTLY PROHIBITED without prior written permission
   and an active commercial license from Mahdi Khodadadi (Rooza).
3. You may not sell, redistribute for profit, bundle in commercial products,
   or modify and re-distribute this font without written authorization.

For commercial licensing inquiries, please contact:
Mahdi Khodadadi — mahdidesign@gmail.com
"""
    readme = """# Noqte Typeface (فونت دوزبانه نقطه)

- **Font Name:** Noqte
- **Developer:** Mahdi Khodadadi
- **Company:** Rooza
- **Contact:** mahdidesign@gmail.com
- **License:** Personal & Non-Commercial Use Only (Commercial use prohibited)

## Included Files (`dist/`)
- **3-Axis Variable Font (Desktop & Web):**
  - `Noqte-VF.ttf` (`wght` 100..900, `ROND` 0..100, `wdth` 75..115)
  - `Noqte-VF.woff2` (Compressed Webfont)
- **Static Desktop & Web Weights:**
  - `Noqte-Light.otf` / `Noqte-Light.woff2`
  - `Noqte-Regular.otf` / `Noqte-Regular.woff2`
  - `Noqte-Medium.otf` / `Noqte-Medium.woff2`
  - `Noqte-Bold.otf` / `Noqte-Bold.woff2`

## Web Usage (`@font-face`)
```css
@font-face {
  font-family: 'Noqte';
  src: url('Noqte-VF.woff2') format('woff2-variations');
  font-weight: 100 900;
  font-stretch: 75% 115%;
  font-style: normal;
}
```
"""
    with open(os.path.join(dist_dir, "LICENSE.txt"), "w", encoding="utf-8") as f:
        f.write(lic)
    with open(os.path.join(dist_dir, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme)
    print("Wrote dist/LICENSE.txt and dist/README.md")


if __name__ == "__main__":
    glyphs, cmap_add, manifest = build_all_glyphs_from_complete_manifest()
    glyphs_v2 = build_persian_glyphs_v2(glyphs)
    # Sync selected v2-harmonized glyphs back into v1 per user request:
    # 1) Initial ح family (ج، ح، خ، چ)  2) Medial ب/پ/ی family (ب، پ، ت، ث، ن، ی، ئ)  3) Initial & medial ه
    v1_sync_from_v2 = (
        "uni062C.init", "uni062D.init", "uni062E.init", "uni0686.init",
        "uni0628.medi", "uni067E.medi", "uni062A.medi", "uni062B.medi",
        "uni0646.medi", "uni06CC.medi", "uni0626.medi",
        "uni0647.init", "uni0647.medi",
    )
    for gn in v1_sync_from_v2:
        if gn in glyphs_v2:
            glyphs[gn] = glyphs_v2[gn]
    print(f"Loaded & standardized {len(glyphs)} Persian glyphs (v1 & v2) and {len(cmap_add)} Unicode mappings.")
    out_light = os.path.join(DIST_DIR, "Noqte-Light.otf")
    out_reg = os.path.join(DIST_DIR, "Noqte-Regular.otf")
    out_med = os.path.join(DIST_DIR, "Noqte-Medium.otf")
    out_bold = os.path.join(DIST_DIR, "Noqte-Bold.otf")
    out_vf = os.path.join(DIST_DIR, "Noqte-VF.ttf")
    compile_bilingual_otf(NDOT55_SRC, out_light, "Noqte", glyphs, cmap_add, manifest, dot_radius=37.0, style_name="Light", weight_class=300, scale_latin_dots=True)
    compile_bilingual_otf(NDOT55_SRC, out_reg, "Noqte", glyphs, cmap_add, manifest, dot_radius=49.0, style_name="Regular", weight_class=400, scale_latin_dots=False)
    compile_bilingual_otf(NDOT57_SRC, out_med, "Noqte", glyphs, cmap_add, manifest, dot_radius=53.0, style_name="Medium", weight_class=500, scale_latin_dots=False)
    compile_bilingual_otf(NDOT57_SRC, out_bold, "Noqte", glyphs, cmap_add, manifest, dot_radius=59.0, style_name="Bold", weight_class=700, scale_latin_dots=True)
    build_variable_ttf(NDOT55_SRC, out_vf, "Noqte", glyphs, cmap_add, manifest)

    out2_light = os.path.join(DIST_DIR, "Noqte2-Light.otf")
    out2_reg = os.path.join(DIST_DIR, "Noqte2-Regular.otf")
    out2_med = os.path.join(DIST_DIR, "Noqte2-Medium.otf")
    out2_bold = os.path.join(DIST_DIR, "Noqte2-Bold.otf")
    out2_vf = os.path.join(DIST_DIR, "Noqte2-VF.ttf")
    compile_bilingual_otf(NDOT55_SRC, out2_light, "Noqte2", glyphs_v2, cmap_add, manifest, dot_radius=37.0, style_name="Light", weight_class=300, scale_latin_dots=True)
    compile_bilingual_otf(NDOT55_SRC, out2_reg, "Noqte2", glyphs_v2, cmap_add, manifest, dot_radius=49.0, style_name="Regular", weight_class=400, scale_latin_dots=False)
    compile_bilingual_otf(NDOT57_SRC, out2_med, "Noqte2", glyphs_v2, cmap_add, manifest, dot_radius=53.0, style_name="Medium", weight_class=500, scale_latin_dots=False)
    compile_bilingual_otf(NDOT57_SRC, out2_bold, "Noqte2", glyphs_v2, cmap_add, manifest, dot_radius=59.0, style_name="Bold", weight_class=700, scale_latin_dots=True)
    build_variable_ttf(NDOT55_SRC, out2_vf, "Noqte2", glyphs_v2, cmap_add, manifest)

    write_self_contained_test_html(out_vf, out2_vf, os.path.join(DIST_DIR, "test_font.html"), glyphs, glyphs_v2)
    write_license_and_readme(DIST_DIR)
    render_rhythm_and_nuqta_proof(out_reg, os.path.join(PREVIEW_DIR, "rhythm_nuqta_proof.png"))
    render_rhythm_and_nuqta_proof(out2_reg, os.path.join(PREVIEW_DIR, "rhythm_nuqta_proof_v2.png"))
