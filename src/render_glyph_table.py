"""
Render High-Resolution Persian Dot-Matrix Specimen Sheets (2x Supersampled)
===========================================================================
1. preview/ndot57_persian_glyph_table.png
   -> Clean Editorial Engineering Specimen Sheet (matching user's white specimen reference,
      covering ALL 32+ Persian letters, ALL 4 positional joining states + live joined words,
      and numerals/punctuation).
2. preview/ndot57_persian_connections_specimen.png
   -> Dark Nothing OS UI & Bilingual Specimen (reproducing "طراحی ساده برای آینده." +
      Nothing OS 2x2 Tehran Clock & Weather widgets + Bilingual English/Persian pangram).
"""

import os
import sys
from typing import Dict, List, Set, Tuple

import arabic_reshaper
from bidi.algorithm import get_display
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
import persian_glyphs as pg

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
NDOT57_PATH = os.path.join(ROOT_DIR, "nothingfont", "fonts", "Ndot57-Regular.otf")
PREVIEW_DIR = os.path.join(ROOT_DIR, "preview")


def rtl(text: str) -> str:
    return get_display(arabic_reshaper.reshape(text))


def load_font(size: int, mono: bool = False, bold: bool = False) -> ImageFont.FreeTypeFont:
    if mono:
        cands = [
            r"C:\Windows\Fonts\consolab.ttf" if bold else r"C:\Windows\Fonts\consola.ttf",
            r"C:\Windows\Fonts\courbd.ttf" if bold else r"C:\Windows\Fonts\cour.ttf",
        ]
    else:
        cands = [
            r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\tahomabd.ttf" if bold else r"C:\Windows\Fonts\tahoma.ttf",
        ]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def extract_ndot57_latin_grids() -> Dict[str, Tuple[int, Set[Tuple[int, int]]]]:
    f = TTFont(NDOT57_PATH)
    cmap = f.getBestCmap()
    gs = f.getGlyphSet()
    latin: Dict[str, Tuple[int, Set[Tuple[int, int]]]] = {}
    for cp, gn in cmap.items():
        ch = chr(cp)
        rp = RecordingPen()
        gs[gn].draw(rp)
        dots: Set[Tuple[int, int]] = set()
        pts = []
        for op, args in rp.value:
            if op == "moveTo":
                pts = [args[0]]
            elif op in ("curveTo", "lineTo"):
                pts.extend(args)
            elif op in ("closePath", "endPath"):
                if pts:
                    cx = round(((min(p[0] for p in pts) + max(p[0] for p in pts)) / 2 - 100) / 100)
                    cy = round(((min(p[1] for p in pts) + max(p[1] for p in pts)) / 2 - 50) / 100)
                    dots.add((cx, cy))
        latin[ch] = (gs[gn].width, dots)
    return latin


LATIN_GRIDS = extract_ndot57_latin_grids()


def draw_circle(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color: Tuple[int, int, int]):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)


def draw_glyph_centered(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    glyph: pg.GlyphTuple,
    pitch: float,
    dot_color: Tuple[int, int, int],
    nuqta_color: Tuple[int, int, int],
    grid_sub_color: Tuple[int, int, int],
    border_color: Tuple[int, int, int],
    bg_color: Tuple[int, int, int],
    baseline_color: Tuple[int, int, int] = None,
    baseline_offset_rows: float = 7.0,
    join_form: str = "isol",
    join_tick_color: Tuple[int, int, int] = None,
):
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=bg_color, outline=border_color, width=2)

    # Draw subtle engineering sub-grid inside cell
    sub_step = max(8, int(round(pitch)))
    gx = x0 + ((x1 - x0) % sub_step) // 2
    while gx < x1:
        if x0 + 2 < gx < x1 - 2:
            draw.line([gx, y0 + 2, gx, y1 - 2], fill=grid_sub_color, width=1)
        gx += sub_step

    baseline_y = y0 + baseline_offset_rows * pitch
    # Align horizontal grid lines to baseline_y!
    gy = baseline_y - int((baseline_y - y0) // sub_step) * sub_step
    while gy < y1:
        if y0 + 2 < gy < y1 - 2:
            draw.line([x0 + 2, gy, x1 - 2, gy], fill=grid_sub_color, width=1)
        gy += sub_step

    if baseline_color is not None:
        draw.line([x0 + 4, baseline_y, x1 - 4, baseline_y], fill=baseline_color, width=2)

    w_grid, body, nuqta = glyph
    left_px = (x0 + x1) / 2.0 - (w_grid * pitch) / 2.0

    if join_tick_color is not None:
        if join_form in ("init", "medi"):
            draw.line([x0 + 6, baseline_y, left_px + 0.5 * pitch, baseline_y], fill=join_tick_color, width=3)
        if join_form in ("medi", "fina"):
            draw.line([left_px + (w_grid - 0.5) * pitch, baseline_y, x1 - 6, baseline_y], fill=join_tick_color, width=3)

    r = pitch * pg.DOT_RADIUS_GRID
    for px, py in body:
        cx = left_px + px * pitch
        cy = baseline_y - py * pitch
        draw_circle(draw, cx, cy, r, dot_color)
    for px, py in nuqta:
        cx = left_px + px * pitch
        cy = baseline_y - py * pitch
        draw_circle(draw, cx, cy, r, nuqta_color)


def measure_shaped_tokens(tokens: List[Dict]) -> int:
    total = 0
    for tok in tokens:
        if tok["type"] in ("persian", "persian_num", "persian_punct", "space", "zwnj"):
            total += tok["width"]
        elif tok["type"] == "latin":
            w, _ = LATIN_GRIDS.get(tok["char"], (260, set()))
            total += w
    return total


def draw_shaped_line(
    draw: ImageDraw.ImageDraw,
    text: str,
    x_anchor: float,
    baseline_y: float,
    pitch: float,
    align: str = "right",
    body_color: Tuple[int, int, int] = (245, 245, 247),
    nuqta_color: Tuple[int, int, int] = (245, 245, 247),
    red_trailing_dot: bool = False,
):
    tokens = pg.shape_persian_word_tokens(text)
    total_u = measure_shaped_tokens(tokens)
    total_px = (total_u / 100.0) * pitch

    if align == "right":
        start_px = x_anchor - total_px
    elif align == "center":
        start_px = x_anchor - total_px / 2.0
    else:
        start_px = x_anchor

    r = pitch * pg.DOT_RADIUS_GRID
    cur_u = 0.0
    for idx, tok in enumerate(tokens):
        ttype = tok["type"]
        if ttype in ("space", "zwnj"):
            cur_u += tok["width"]
        elif ttype in ("persian", "persian_num", "persian_punct"):
            is_red_dot = red_trailing_dot and idx == 0 and tok.get("char") == "."
            c_body = (229, 37, 42) if is_red_dot else body_color
            c_nq = (229, 37, 42) if is_red_dot else nuqta_color
            for px, py in tok["body"]:
                cx = start_px + (cur_u / 100.0 + px) * pitch
                cy = baseline_y - py * pitch
                draw_circle(draw, cx, cy, r, c_body)
            for px, py in tok["nuqta"]:
                cx = start_px + (cur_u / 100.0 + px) * pitch
                cy = baseline_y - py * pitch
                draw_circle(draw, cx, cy, r, c_nq)
            cur_u += tok["width"]
        elif ttype == "latin":
            w, dots = LATIN_GRIDS.get(tok["char"], (260, set()))
            for gx, gy in dots:
                cx = start_px + ((cur_u + 100 + 100 * gx) / 100.0) * pitch
                cy = baseline_y - gy * pitch
                draw_circle(draw, cx, cy, r, body_color)
            cur_u += w


# ==============================================================================
# SHEET 1: WHITE EDITORIAL SPECIMEN POSTER (ALL 32 LETTERS + ALL 4 JOINING FORMS)
# ==============================================================================
def render_editorial_glyph_table(out_path: str):
    S = 2
    W, H = 2400 * S, 3720 * S

    PAPER_BG = (245, 245, 242)
    CELL_BG = (250, 250, 248)
    PAGE_GRID = (234, 234, 230)
    SUB_GRID = (235, 235, 231)
    CELL_BORDER = (206, 206, 200)
    BASE_GUIDE = (236, 198, 198)
    JOIN_TICK = (220, 55, 60)
    INK_BLACK = (18, 18, 20)
    INK_MUTED = (105, 105, 112)
    ACCENT_RED = (215, 25, 33)

    img = Image.new("RGB", (W, H), PAPER_BG)
    draw = ImageDraw.Draw(img)

    # Subtle full-page architectural background grid
    bg_step = 48 * S
    for gx in range(0, W, bg_step):
        draw.line([gx, 0, gx, H], fill=PAGE_GRID, width=1)
    for gy in range(0, H, bg_step):
        draw.line([0, gy, W, gy], fill=PAGE_GRID, width=1)

    f_title = load_font(34 * S, mono=True, bold=True)
    f_meta = load_font(15 * S, mono=True, bold=False)
    f_sec = load_font(20 * S, mono=True, bold=True)
    f_sec_fa = load_font(20 * S, mono=False, bold=True)
    f_lbl = load_font(14 * S, mono=True, bold=False)
    f_fa_lbl = load_font(16 * S, mono=False, bold=True)

    pad = 72 * S

    # --- TOP HEADER ---
    draw.text((pad, 58 * S), "NOTHING DOT MATRIX TYPEFACE // PERSIAN / FARSI SPECIMEN SHEET", font=f_title, fill=INK_BLACK)
    draw.text((pad, 104 * S), "CIRCULAR DOTS ONLY  •  ZERO MERGING DOTS  •  ORGANIC PERSIAN CURVES + SEAMLESS BASELINE JOINING", font=f_meta, fill=INK_MUTED)
    draw.text((W - pad, 104 * S), "RIGHT-TO-LEFT LAYOUT (RTL)", font=f_meta, fill=INK_MUTED, anchor="ra")
    draw.line([pad, 134 * S, W - pad, 134 * S], fill=INK_BLACK, width=2 * S)

    # ==========================================================================
    # SECTION 01: ISOLATED PERSIAN ALPHABET (Exact 8x4 RTL Grid = 32 Persian Letters matching Reference Sheet!)
    # ==========================================================================
    y_cur = 162 * S
    draw.text((pad, y_cur), "01 / ISOLATED PERSIAN ALPHABET", font=f_sec, fill=INK_BLACK)
    draw.text((pad + 410 * S, y_cur - 2 * S), rtl("(۳۲ حرف الفبای فارسی)"), font=f_sec_fa, fill=INK_MUTED)

    y_cur += 42 * S
    by_char = {e["char"]: e for e in pg.PERSIAN_LETTERS}
    sec1_order = [
        "\u0627", "\u0628", "\u067E", "\u062A", "\u062B", "\u062C", "\u0686", "\u062D",
        "\u062E", "\u062F", "\u0630", "\u0631", "\u0632", "\u0698", "\u0633", "\u0634",
        "\u0635", "\u0636", "\u0637", "\u0638", "\u0639", "\u063A", "\u0641", "\u0642",
        "\u06A9", "\u06AF", "\u0644", "\u0645", "\u0646", "\u0648", "\u0647", "\u06CC",
    ]
    cols_s1 = 8
    gap_s1 = 10 * S
    cell_w_s1 = (W - 2 * pad - (cols_s1 - 1) * gap_s1) // cols_s1
    cell_h_s1 = 192 * S
    pitch_s1 = 18.0 * S

    for idx, ch_code in enumerate(sec1_order):
        entry = by_char[ch_code]
        r_idx = idx // cols_s1
        c_rtl = idx % cols_s1  # 0 is rightmost column!
        cx1 = W - pad - c_rtl * (cell_w_s1 + gap_s1)
        cx0 = cx1 - cell_w_s1
        cy0 = y_cur + r_idx * (cell_h_s1 + gap_s1)
        cy1 = cy0 + cell_h_s1

        draw_glyph_centered(
            draw,
            (cx0, cy0, cx1, cy1),
            entry["forms"]["isol"],
            pitch=pitch_s1,
            dot_color=INK_BLACK,
            nuqta_color=INK_BLACK,
            grid_sub_color=SUB_GRID,
            border_color=CELL_BORDER,
            bg_color=CELL_BG,
            baseline_color=BASE_GUIDE,
            baseline_offset_rows=7.2,
        )
        draw.text((cx1 - 10 * S, cy0 + 8 * S), entry["name_en"], font=f_lbl, fill=INK_MUTED, anchor="ra")
        draw.text((cx0 + 12 * S, cy0 + 6 * S), rtl(entry["label"]), font=f_fa_lbl, fill=INK_MUTED)

    # ==========================================================================
    # SECTION 02: POSITIONAL & CONNECTED GLYPH FORMS (ALL LETTER GROUPS + LIVE CONNECTED WORDS!)
    # ==========================================================================
    y_cur += 4 * (cell_h_s1 + gap_s1) + 34 * S
    draw.text((pad, y_cur), "02 / POSITIONAL & CONNECTED GLYPH FORMS", font=f_sec, fill=INK_BLACK)
    draw.text((pad + 530 * S, y_cur - 2 * S), rtl("(جدول کامل حالات اتصال: آغازین، میانی، پایانی + کلمه متصل)"), font=f_sec_fa, fill=INK_MUTED)

    y_cur += 42 * S
    # Show 21 key representative letter rows across 3 columns x 7 rows!
    # Every dual-joining skeleton & dotted representative + right-joining group is shown with Initial | Medial | Final | Connected Sample!
    pos_Showcase = [
        ("\u0628", "ببب"),    # ب
        ("\u067E", "پپپ"),    # پ
        ("\u062A", "تتت"),    # ت
        ("\u062C", "ججج"),    # ج
        ("\u0686", "چچچ"),    # چ
        ("\u062E", "خخخ"),    # خ
        ("\u0633", "سسس"),    # س
        ("\u0634", "ششش"),    # ش
        ("\u0635", "صصص"),    # ص
        ("\u0637", "ططط"),    # ط
        ("\u0639", "ععع"),    # ع
        ("\u0641", "ففف"),    # ف
        ("\u0642", "ققق"),    # ق
        ("\u06A9", "ککک"),    # ک
        ("\u06AF", "گگگ"),    # گ
        ("\u0644", "للل"),    # ل
        ("\u0645", "ممم"),    # م
        ("\u0646", "ننن"),    # ن
        ("\u0647", "ههه"),    # ه (ه دوچشم!)
        ("\u06CC", "ییی"),    # ی
        ("\u0626", "ئئئ"),    # ئ (همزه متصل!)
    ]
    # Also add a dedicated 3-group row right below for Right-Joining letters & Lam-Alef ligature:
    rjoin_groups = [
        ("ا / آ / لا", ("\u0627", "isol", "Alef"), ("\u0622", "fina", "Madda Final"), ("\uFEFB", "fina", "Lam-Alef"), "سلام آفتاب"),
        ("د / ذ", ("\u062F", "isol", "Dal Isol"), ("\u062F", "fina", "Dal Final"), ("\u0630", "fina", "Zal Final"), "بذسد"),
        ("ر / ز / ژ / و", ("\u0631", "fina", "Re Final"), ("\u0698", "fina", "Jhe Final"), ("\u0648", "fina", "Vav Final"), "پژوهش"),
    ]

    cols_s2 = 3
    group_gap = 24 * S
    group_w = (W - 2 * pad - (cols_s2 - 1) * group_gap) // cols_s2
    sub_gap = 6 * S
    # Inside each group (RTL): Initial (170) | Medial (170) | Final (185) | Joined Word (remaining ~205)
    w_init = int(group_w * 0.22)
    w_medi = int(group_w * 0.22)
    w_fina = int(group_w * 0.25)
    w_word = group_w - w_init - w_medi - w_fina - 3 * sub_gap
    row_h_s2 = 166 * S
    row_gap_s2 = 14 * S
    pitch_s2 = 13.0 * S

    for idx, (ch_code, sample_w) in enumerate(pos_Showcase):
        entry = by_char[ch_code]
        r_idx = idx // cols_s2
        c_rtl = idx % cols_s2
        gx1 = W - pad - c_rtl * (group_w + group_gap)
        gx0 = gx1 - group_w
        gy0 = y_cur + r_idx * (row_h_s2 + row_gap_s2)
        gy1 = gy0 + row_h_s2

        # 4 sub-cells from Right to Left:
        b_init = (gx1 - w_init, gy0, gx1, gy1)
        b_medi = (b_init[0] - sub_gap - w_medi, gy0, b_init[0] - sub_gap, gy1)
        b_fina = (b_medi[0] - sub_gap - w_fina, gy0, b_medi[0] - sub_gap, gy1)
        b_word = (gx0, gy0, b_fina[0] - sub_gap, gy1)

        forms = entry["forms"]
        for f_key, f_title_en, box in [
            ("init" if "init" in forms else "isol", "Initial" if "init" in forms else "Isolated", b_init),
            ("medi" if "medi" in forms else "fina", "Medial" if "medi" in forms else "Final", b_medi),
            ("fina", "Final", b_fina),
        ]:
            draw_glyph_centered(
                draw,
                box,
                forms[f_key],
                pitch=pitch_s2,
                dot_color=INK_BLACK,
                nuqta_color=INK_BLACK,
                grid_sub_color=SUB_GRID,
                border_color=CELL_BORDER,
                bg_color=CELL_BG,
                baseline_color=BASE_GUIDE,
                baseline_offset_rows=7.4,
                join_form=f_key,
                join_tick_color=JOIN_TICK,
            )
            draw.text((box[2] - 8 * S, box[1] + 6 * S), f_title_en, font=f_lbl, fill=INK_MUTED, anchor="ra")

        # Joined word cell on left of group!
        draw.rectangle(b_word, fill=CELL_BG, outline=CELL_BORDER, width=2)
        w_base_y = gy0 + 7.4 * pitch_s2
        draw.line([b_word[0] + 4, w_base_y, b_word[2] - 4, w_base_y], fill=BASE_GUIDE, width=2)
        toks = pg.shape_persian_word_tokens(sample_w)
        uw = measure_shaped_tokens(toks)
        avail_w = (b_word[2] - b_word[0]) - 20 * S
        wpitch = min(pitch_s2 * 0.92, avail_w / max(1.0, uw / 100.0))
        draw_shaped_line(
            draw,
            sample_w,
            (b_word[0] + b_word[2]) / 2.0,
            w_base_y,
            pitch=wpitch,
            align="center",
            body_color=INK_BLACK,
            nuqta_color=ACCENT_RED,
        )
        draw.text((b_word[2] - 8 * S, b_word[1] + 6 * S), "Joined", font=f_lbl, fill=ACCENT_RED, anchor="ra")
        draw.text((b_word[0] + 8 * S, b_word[1] + 5 * S), rtl(entry["label"]), font=f_fa_lbl, fill=INK_BLACK)

    # Extra row 8 of Section 02: Right-joining letters & Lam-Alef (ا/آ/لا، د/ذ، ر/ز/ژ/و)
    gy0 = y_cur + 7 * (row_h_s2 + row_gap_s2)
    gy1 = gy0 + row_h_s2
    for c_rtl, (g_lbl, g1, g2, g3, sword) in enumerate(rjoin_groups):
        gx1 = W - pad - c_rtl * (group_w + group_gap)
        gx0 = gx1 - group_w
        b1 = (gx1 - w_init, gy0, gx1, gy1)
        b2 = (b1[0] - sub_gap - w_medi, gy0, b1[0] - sub_gap, gy1)
        b3 = (b2[0] - sub_gap - w_fina, gy0, b2[0] - sub_gap, gy1)
        bw = (gx0, gy0, b3[0] - sub_gap, gy1)

        for box, (ch_k, f_k, lbl_k) in [(b1, g1), (b2, g2), (b3, g3)]:
            draw_glyph_centered(draw, box, by_char[ch_k]["forms"][f_k], pitch_s2, INK_BLACK, INK_BLACK, SUB_GRID, CELL_BORDER, CELL_BG, BASE_GUIDE, 7.6, f_k, JOIN_TICK)
            draw.text((box[2] - 8 * S, box[1] + 6 * S), lbl_k, font=f_lbl, fill=INK_MUTED, anchor="ra")

        draw.rectangle(bw, fill=CELL_BG, outline=CELL_BORDER, width=2)
        w_base_y = gy0 + 7.4 * pitch_s2
        draw.line([bw[0] + 4, w_base_y, bw[2] - 4, w_base_y], fill=BASE_GUIDE, width=2)
        toks = pg.shape_persian_word_tokens(sword)
        wpitch = min(pitch_s2 * 0.92, ((bw[2] - bw[0]) - 20 * S) / max(1.0, measure_shaped_tokens(toks) / 100.0))
        draw_shaped_line(draw, sword, (bw[0] + bw[2]) / 2.0, w_base_y, pitch=wpitch, align="center", body_color=INK_BLACK, nuqta_color=ACCENT_RED)
        draw.text((bw[2] - 8 * S, bw[1] + 6 * S), "Joined", font=f_lbl, fill=ACCENT_RED, anchor="ra")
        draw.text((bw[0] + 8 * S, bw[1] + 5 * S), rtl(g_lbl), font=f_fa_lbl, fill=INK_BLACK)

    # ==========================================================================
    # SECTION 03: NUMERALS & PUNCTUATION (اعداد فارسی ۰-۹ و علائم نگارشی)
    # ==========================================================================
    y_cur = gy1 + 36 * S
    draw.text((pad, y_cur), "03 / NUMERALS & PUNCTUATION", font=f_sec, fill=INK_BLACK)
    draw.text((pad + 385 * S, y_cur - 2 * S), rtl("(اعداد فارسی و علائم نگارشی)"), font=f_sec_fa, fill=INK_MUTED)
    y_cur += 40 * S

    cols_s3 = 10
    gap_s3 = 10 * S
    cw_s3 = (W - 2 * pad - (cols_s3 - 1) * gap_s3) // cols_s3
    ch_s3 = 178 * S
    pitch_s3 = 15.5 * S

    # Row 1 (RTL right-to-left: ۰ ۱ ۲ ۳ ۴ ۵ ۶ ۷ ۸ ۹ matching user's Image 2!)
    digits_rtl = ["۰", "۱", "۲", "۳", "۴", "۵", "۶", "۷", "۸", "۹"]
    for idx, dch in enumerate(digits_rtl):
        cx1 = W - pad - idx * (cw_s3 + gap_s3)
        cx0 = cx1 - cw_s3
        draw_glyph_centered(
            draw,
            (cx0, y_cur, cx1, y_cur + ch_s3),
            pg.PERSIAN_DIGITS[dch],
            pitch=pitch_s3,
            dot_color=INK_BLACK,
            nuqta_color=INK_BLACK,
            grid_sub_color=SUB_GRID,
            border_color=CELL_BORDER,
            bg_color=CELL_BG,
            baseline_color=BASE_GUIDE,
            baseline_offset_rows=8.2,
        )
        draw.text((cx1 - 10 * S, y_cur + 8 * S), dch, font=f_fa_lbl, fill=INK_MUTED, anchor="ra")

    # Row 2: Punctuation
    y_cur += ch_s3 + gap_s3
    punct_rtl = ["،", "؛", "؟", ".", "!", ":", "«", "»", ")", "("]
    for idx, pch in enumerate(punct_rtl):
        cx1 = W - pad - idx * (cw_s3 + gap_s3)
        cx0 = cx1 - cw_s3
        draw_glyph_centered(
            draw,
            (cx0, y_cur, cx1, y_cur + ch_s3),
            pg.PERSIAN_PUNCTUATION[pch],
            pitch=pitch_s3,
            dot_color=INK_BLACK,
            nuqta_color=INK_BLACK,
            grid_sub_color=SUB_GRID,
            border_color=CELL_BORDER,
            bg_color=CELL_BG,
            baseline_color=BASE_GUIDE,
            baseline_offset_rows=8.2,
        )

    # Footer
    fy = H - 34 * S
    draw.line([pad, fy - 18 * S, W - pad, fy - 18 * S], fill=CELL_BORDER, width=2)
    draw.text(
        (pad, fy),
        "NOTHING (PERSIAN) DOT MATRIX SPECIMEN  •  ALL GLYPHS BUILT WITH CIRCULAR DOTS ONLY  •  RIGHT-TO-LEFT DIRECTION  •  ZERO MERGING DOTS",
        font=f_meta,
        fill=INK_MUTED,
    )

    final_img = img.resize((W // S, H // S), Image.Resampling.LANCZOS)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    final_img.save(out_path, "PNG")
    print("Saved editorial glyph table:", out_path, final_img.size)


# ==============================================================================
# SHEET 2: DARK NOTHING OS WIDGET & BILINGUAL CONNECTED SHOWCASE (MATCHING IMAGE 1!)
# ==============================================================================
def draw_dot_sun_icon(draw: ImageDraw.ImageDraw, cx: float, cy: float, pitch: float, color: Tuple[int, int, int]):
    """Exact Nothing OS dot-matrix weather sun icon from Reference Image 1 (5x5 rounded core + 8 single-dot rays)!"""
    r = pitch * 0.35
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            if abs(dx) == 2 and abs(dy) == 2:
                continue
            draw_circle(draw, cx + dx * pitch * 0.76, cy + dy * pitch * 0.76, r, color)
    import math
    for deg in range(0, 360, 45):
        rad = math.radians(deg)
        draw_circle(draw, cx + math.cos(rad) * 3.85 * pitch * 0.76, cy + math.sin(rad) * 3.85 * pitch * 0.76, r * 0.90, color)


def render_dark_nothing_showcase(out_path: str):
    S = 2
    W, H = 2000 * S, 2150 * S

    BG = (22, 22, 24)
    GRID_BG = (33, 33, 36)
    CARD_FILL = (35, 35, 38)
    CARD_BORDER = (62, 62, 68)
    WHITE = (244, 244, 246)
    MUTED = (145, 145, 154)
    RED = (229, 37, 42)

    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Subtle dark Nothing matrix background grid
    gstep = 44 * S
    for gx in range(0, W, gstep):
        draw.line([gx, 0, gx, H], fill=GRID_BG, width=1)
    for gy in range(0, H, gstep):
        draw.line([0, gy, W, gy], fill=GRID_BG, width=1)

    f_meta = load_font(15 * S, mono=True, bold=False)
    f_cap = load_font(22 * S, mono=False, bold=False)

    pad = 90 * S
    draw.text((pad, 36 * S), "GRID: CIRCULAR DOTS  •  TYPEFACE DESIGN: NDOT PERSIAN + ENGLISH  •  LIVE VECTOR SHAPER", font=f_meta, fill=MUTED)
    draw.text((W - pad, 36 * S), "RIGHT-TO-LEFT LAYOUT (RTL)", font=f_meta, fill=MUTED, anchor="ra")

    # 1. HERO SENTENCE FROM IMAGE 1: "طراحی ساده برای آینده" + decorative red Nothing dot on right matching Ref Image 1!
    hero_txt = "طراحی ساده برای آینده"
    hero_pitch = 25.0 * S
    hero_u = measure_shaped_tokens(pg.shape_persian_word_tokens(hero_txt))
    hero_px = (hero_u / 100.0) * hero_pitch
    hero_base_y = 295 * S
    draw_shaped_line(
        draw,
        hero_txt,
        W / 2.0 - 14 * S,
        hero_base_y,
        pitch=hero_pitch,
        align="center",
        body_color=WHITE,
        nuqta_color=WHITE,
    )
    # Place the iconic Nothing Red dot right next to ط on the baseline (matching Reference Image 1!)
    draw_circle(draw, (W / 2.0 - 14 * S) + hero_px / 2.0 + 1.15 * hero_pitch, hero_base_y - 0.1 * hero_pitch, hero_pitch * 0.45, RED)

    # 2. TWO NOTHING OS 2x2 WIDGET CARDS (Exact match to Image 1!)
    card_top = 460 * S
    card_gap = 76 * S
    card_w = (W - 2 * pad - card_gap) // 2
    card_h = 760 * S

    # Left Card: Weather & Date ("پنج‌شنبه / ۲۹ مهر / آفتابی / ۱۵°")
    lx0, lx1 = pad, pad + card_w
    draw.rounded_rectangle([lx0, card_top, lx1, card_top + card_h], radius=64 * S, fill=CARD_FILL, outline=CARD_BORDER, width=2 * S)
    wx_left_align = lx0 + 96 * S
    # Notice in Image 1's left card, lines are aligned inside the widget: let's check Image 1!
    # In Image 1, "پنج‌شنبه", "۲۹ مهر", "آفتابی" are left-aligned inside the left card (x = lx0 + 95)!
    draw_shaped_line(draw, "پنج‌شنبه", wx_left_align, card_top + 145 * S, pitch=11.5 * S, align="left", body_color=WHITE, nuqta_color=WHITE)
    draw_shaped_line(draw, "۲۹ مهر", wx_left_align, card_top + 265 * S, pitch=11.5 * S, align="left", body_color=WHITE, nuqta_color=WHITE)
    draw_shaped_line(draw, "آفتابی", wx_left_align, card_top + 388 * S, pitch=11.5 * S, align="left", body_color=WHITE, nuqta_color=WHITE)

    draw_dot_sun_icon(draw, lx0 + 145 * S, card_top + 625 * S, pitch=11.0 * S, color=WHITE)
    draw_shaped_line(draw, "۱۵°", lx0 + 235 * S, card_top + 655 * S, pitch=13.5 * S, align="left", body_color=WHITE, nuqta_color=WHITE)
    draw.text(((lx0 + lx1) // 2, card_top + card_h + 38 * S), rtl("نمای سریع • ۲×۲"), font=f_cap, fill=MUTED, anchor="mm")

    # Right Card: Tehran World Clock ("تهران" + huge "۲۲:۱۰")
    rx0, rx1 = lx1 + card_gap, W - pad
    draw.rounded_rectangle([rx0, card_top, rx1, card_top + card_h], radius=64 * S, fill=CARD_FILL, outline=CARD_BORDER, width=2 * S)
    draw_shaped_line(draw, "تهران", rx0 + 96 * S, card_top + 155 * S, pitch=13.0 * S, align="left", body_color=WHITE, nuqta_color=WHITE)
    draw_shaped_line(draw, "۲۲:۱۰", rx0 + 96 * S, card_top + 655 * S, pitch=24.0 * S, align="left", body_color=WHITE, nuqta_color=WHITE)
    draw.text(((rx0 + rx1) // 2, card_top + card_h + 38 * S), rtl("ساعت تهران • ۲×۲"), font=f_cap, fill=MUTED, anchor="mm")

    # 3. BOTTOM CARD: BILINGUAL ENGLISH (NDOT-57) + PERSIAN CONNECTED PANGRAM SHOWCASE
    b_top = card_top + card_h + 105 * S
    b_bot = H - 64 * S
    draw.rounded_rectangle([pad, b_top, W - pad, b_bot], radius=48 * S, fill=CARD_FILL, outline=CARD_BORDER, width=2 * S)
    draw.ellipse([W - pad - 54 * S, b_top + 36 * S, W - pad - 36 * S, b_top + 54 * S], fill=RED)
    draw.text((pad + 48 * S, b_top + 36 * S), "BILINGUAL SPECIMEN // ENGLISH NDOT-57 + PERSIAN NDOT (ALL 32 LETTERS)", font=f_meta, fill=MUTED)

    bx_r = W - pad - 60 * S
    bx_l = pad + 60 * S
    avail = bx_r - bx_l

    def fit_p(txt: str, target: float) -> float:
        u = measure_shaped_tokens(pg.shape_persian_word_tokens(txt))
        return min(target, avail / max(1.0, u / 100.0))

    s1 = "NOTHING PHONE (3a)  //  ناتینگ فون ۳"
    draw_shaped_line(draw, s1, bx_r, b_top + 165 * S, pitch=fit_p(s1, 13.0 * S), align="right", body_color=WHITE, nuqta_color=WHITE)

    s2 = "پژوهش • چشم‌انداز • گرافیک • معماری • لایه • مسئله • تکنولوژی"
    draw_shaped_line(draw, s2, bx_r, b_top + 295 * S, pitch=fit_p(s2, 10.0 * S), align="right", body_color=WHITE, nuqta_color=RED)

    s3 = "«گنجشک زرد و قوچ سیاه در باغ پسته، کنار حوض فیروزه‌ای"
    s4 = "چرخیدند و ثمر شیرین صبحگاهی را با لذت چشیدند؟!»"
    p34 = min(fit_p(s3, 9.6 * S), fit_p(s4, 9.6 * S))
    draw_shaped_line(draw, s3, bx_r, b_top + 425 * S, pitch=p34, align="right", body_color=WHITE, nuqta_color=WHITE)
    draw_shaped_line(draw, s4, bx_r, b_top + 540 * S, pitch=p34, align="right", body_color=WHITE, nuqta_color=WHITE)

    s5 = "Designed for Nothing OS — تایپوگرافی نقطه‌ای دوزبانه فارسی و انگلیسی."
    draw_shaped_line(draw, s5, bx_r, b_top + 668 * S, pitch=fit_p(s5, 9.8 * S), align="right", body_color=WHITE, nuqta_color=WHITE, red_trailing_dot=True)

    final_img = img.resize((W // S, H // S), Image.Resampling.LANCZOS)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    final_img.save(out_path, "PNG")
    print("Saved dark Nothing showcase:", out_path, final_img.size)


if __name__ == "__main__":
    render_editorial_glyph_table(os.path.join(PREVIEW_DIR, "ndot57_persian_glyph_table.png"))
    render_dark_nothing_showcase(os.path.join(PREVIEW_DIR, "ndot57_persian_connections_specimen.png"))
