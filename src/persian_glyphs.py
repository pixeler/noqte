"""
Ndot-57 Persian (فارسی) — Precision Dot-Matrix Glyph System (v2 — Reference-Calibrated)
=======================================================================================
Calibrated dot-by-dot against:
1. The user's Nano Banana 3 isolated, positional, numeral, and dark Nothing OS widget sheets
2. English Ndot57-Regular.otf metrics & geometric language (UPM = 1000, pure verticals,
   flat horizontal bases, 45° corner chamfers, and bold circular dots).

Key Harmonized Proportions:
- Dot radius: 0.465 grid units (diameter = 93 UPM on 100 UPM nominal pitch) => bold, luminous
  Nothing OS presence matching Ndot57 English while keeping every dot distinctly circular (Zero Merging).
- Vertical hierarchy (aligned with Ndot57 English):
    * Baseline (خط کرسی): y = 0.0 (maps to y_font = 50 UPM, identical to Ndot57 baseline row)
    * Tooth / x-body height: y = 0.0 .. 1.9 (2-3 rows, nimble & punchy)
    * Loop / Dal / Heh / Ain head height: y = 0.0 .. 3.2 (matches Ndot57 x-height visual center)
    * Tall ascenders (ا، ط، ظ، ل): 6 bold dots (y = 0.0 .. 4.9), and آ Madda / ک، گ Sarkash / Digits ۰-۹
      reaching y = 5.4 .. 5.8 (matching Ndot57 Cap-Height visual weight without spindly stretching!)
    * Bowl descenders (س، ص، ل، ن، ق، ی، ح، ع): crisp flat horizontal bottoms at y = -1.5 .. -2.1
      with vertical side walls, echoing Ndot57's geometric architecture.
- Seamless Horizontal Baseline Joining:
    * Left-connecting glyphs ('init', 'medi') terminate at (0.50, 0.0).
    * Right-connecting glyphs ('medi', 'fina') originate at (width - 0.50, 0.0).
    * Every connected pair has an exact 1.00-unit (100 UPM) center-to-center pitch across the join!
"""

import math
from typing import Dict, List, Tuple

Point = Tuple[float, float]
GlyphTuple = Tuple[float, List[Point], List[Point]]

# Bold circular dot radius matching reference sheets & harmonizing with English Ndot57!
DOT_RADIUS_GRID = 0.436


def lerp_pt(a: Point, b: Point, t: float) -> Point:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def sample_line(p0: Point, p1: Point, n: int) -> List[Point]:
    if n <= 1:
        return [p0]
    return [lerp_pt(p0, p1, i / (n - 1)) for i in range(n)]


def ring_beads(cx: float, cy: float, rx: float, ry: float, n: int, start_deg: float = 90.0) -> List[Point]:
    return [
        (
            round(cx + rx * math.cos(math.radians(start_deg + 360.0 * i / n)), 3),
            round(cy + ry * math.sin(math.radians(start_deg + 360.0 * i / n)), 3),
        )
        for i in range(n)
    ]


def dedup_dots(pts: List[Point], min_dist: float = 0.90) -> List[Point]:
    kept: List[Point] = []
    for p in pts:
        if all(math.hypot(p[0] - q[0], p[1] - q[1]) >= min_dist for q in kept):
            kept.append((round(p[0], 3), round(p[1], 3)))
    return kept


# ==============================================================================
# NUQTA (DIACRITIC) CLUSTERS — Calibrated to ref_s1 / ref_s2 / ref_dark_hero
# ==============================================================================
def nuqta_1(cx: float, cy: float) -> List[Point]:
    return [(round(cx, 3), round(cy, 3))]


def nuqta_2(cx: float, cy: float, dx: float = 0.52) -> List[Point]:
    return [(round(cx - dx, 3), round(cy, 3)), (round(cx + dx, 3), round(cy, 3))]


def nuqta_3_up(cx: float, cy: float, dx: float = 0.52, dy: float = 0.88) -> List[Point]:
    return [
        (round(cx - dx, 3), round(cy, 3)),
        (round(cx + dx, 3), round(cy, 3)),
        (round(cx, 3), round(cy + dy, 3)),
    ]


def nuqta_3_down(cx: float, cy: float, dx: float = 0.52, dy: float = 0.88) -> List[Point]:
    return [
        (round(cx - dx, 3), round(cy, 3)),
        (round(cx + dx, 3), round(cy, 3)),
        (round(cx, 3), round(cy - dy, 3)),
    ]


def mini_hamza(cx: float, cy: float) -> List[Point]:
    return [
        (round(cx + 0.45, 3), round(cy + 1.12, 3)),
        (round(cx - 0.48, 3), round(cy + 0.82, 3)),
        (round(cx - 0.25, 3), round(cy - 0.08, 3)),
        (round(cx + 0.68, 3), round(cy, 3)),
    ]


def with_nuqta(base: GlyphTuple, extra: List[Point]) -> GlyphTuple:
    w, body, nq = base
    return (w, list(body), list(nq) + list(extra))


# ==============================================================================
# 1. DOT-BY-DOT REFERENCE-CALIBRATED LETTER SKELETONS
# ==============================================================================

# --- ALEF & ALEF MADDA (ا / آ) ---
# Cap-height aligned (y = 0..5.80, 7 bold dots at 0.967 step) so Persian ا / ل / ط / ۰-۹ match English Ndot57 Cap-Height!
ALEF_ISOL: GlyphTuple = (1.9, sample_line((0.95, 0.0), (0.95, 5.80), 7), [])
ALEF_FINA: GlyphTuple = (
    2.45,
    [(1.95, 0.0)] + sample_line((0.98, 0.0), (0.98, 5.80), 7),
    [],
)

# آ: 6-dot stem (0..4.80) + 3-dot gently waved Madda cap at y = 6.0..6.25!
_MADDA_CAP = [(-0.94, 5.95), (0.0, 6.22), (0.95, 6.05)]
ALEF_MADDA_ISOL: GlyphTuple = (
    2.6,
    sample_line((1.30, 0.0), (1.30, 4.80), 6),
    [(round(1.30 + dx, 3), round(dy, 3)) for dx, dy in _MADDA_CAP],
)
ALEF_MADDA_FINA: GlyphTuple = (
    2.9,
    [(2.40, 0.0)] + sample_line((1.42, 0.0), (1.42, 4.80), 6),
    [(round(1.42 + dx, 3), round(dy, 3)) for dx, dy in _MADDA_CAP],
)

# --- BEH FAMILY (ب / پ / ت / ث / نـ / یـ) ---
# Exact 7-dot chamfered stadium boat from ref_s1 (Be, pe, Te, Se):
BEHLESS_ISOL: GlyphTuple = (
    5.5,
    [
        (0.95, 1.84), (0.95, 0.88),                 # Left vertical wall (2 dots)
        (1.80, 0.0), (2.75, 0.0), (3.70, 0.0),      # Flat horizontal pan (3 dots)
        (4.55, 0.88), (4.55, 1.84),                 # Right vertical wall (2 dots)
    ],
    [],
)

# Exact Initial بـ / تـ / یـ from ref_s2 (top-right & bottom-left) & آینده / برای (ref_dark_hero):
# Crisp upright 3-dot right tooth curving onto flat leftward baseline!
BEHLESS_INIT: GlyphTuple = (
    2.95,
    [
        (0.50, 0.0), (1.45, 0.0),                   # Flat horizontal baseline going left
        (2.28, 0.35), (2.35, 1.28), (2.35, 2.20),   # Upright right tooth matching آینده & ref_s2!
    ],
    [],
)

# Exact Medial ـبـ / ـتـ from ref_s2 (top-right & bottom-left):
BEHLESS_MEDI: GlyphTuple = (
    2.9,
    [
        (2.40, 0.0), (1.45, 0.0), (0.50, 0.0),      # Continuous horizontal baseline
        (1.45, 0.96), (1.45, 1.90),                 # Crisp 2-dot vertical center tooth
    ],
    [],
)

# Exact Final ـب / ـت from ref_s2 (top-right & bottom-left) & آفتابی:
BEHLESS_FINA: GlyphTuple = (
    5.8,
    [
        (5.30, 0.0), (4.42, 0.45), (4.42, 1.40),    # Right entry + compact right tooth
        (3.62, 0.0), (2.68, 0.0), (1.75, 0.0),      # Flat 3-dot horizontal pan
        (0.95, 0.82), (0.95, 1.78),                 # Left vertical wall (2 dots)
    ],
    [],
)

# --- HAH FAMILY (ح / ج / چ / خ) ---
# Exact architectural silhouette from ref_s1 (Jin, Che, He, Khe):
# 4-dot arched eyebrow + diagonal down-left sweep + vertical left wall + 3-dot FLAT bottom!
_HAH_BODY = [
    (1.35, 2.75), (2.15, 3.25), (3.05, 2.98), (3.85, 2.45),  # 4-dot eyebrow & right beak
    (3.00, 1.92), (2.15, 1.42), (1.35, 0.88),                # Straight diagonal sweep
    (0.95, 0.0), (0.95, -0.95), (1.12, -1.85),               # Vertical left belly wall
    (2.02, -2.15), (2.95, -2.15), (3.88, -2.15),             # Signature 3-dot flat bottom!
]
HAH_ISOL: GlyphTuple = (4.9, _HAH_BODY, [])

# Low, sleek Initial حـ / جـ matching طراحی (ref_dark_hero) & ref_s2 bottom-right!
HAH_INIT: GlyphTuple = (
    4.6,
    [
        (1.55, 1.72), (2.38, 2.18), (3.28, 1.90), (4.02, 1.32),  # Sleek low eyebrow wedge
        (3.18, 0.82), (2.35, 0.35),                              # Diagonal sweep onto baseline
        (1.45, 0.0), (0.50, 0.0),                                # Flat leftward exit
    ],
    [],
)

# Exact Medial ـجـ / ـحـ from ref_s2 bottom-right & پنج‌شنبه:
# Continuous flat baseline running straight underneath the 4-dot arched eyebrow!
HAH_MEDI: GlyphTuple = (
    4.8,
    [
        (4.30, 0.0), (3.35, 0.0), (2.40, 0.0), (1.45, 0.0), (0.50, 0.0),
        (1.50, 1.42), (2.30, 1.98), (3.20, 1.75), (3.88, 1.12), (3.02, 0.88),
    ],
    [],
)

# Exact Final ـج / ـح / ـچ / ـخ matching ref_s2 (bottom-right) & پنج‌شنبه (ref_dark_cards):
# Baseline enters directly into the right beak at y=0..1.75 while the C-bowl hangs below y=0!
HAH_FINA: GlyphTuple = (
    5.2,
    [
        (4.70, 0.0), (3.78, 0.05),                                  # Right baseline connection
        (1.45, 1.45), (2.25, 1.95), (3.18, 1.72), (3.92, 1.12),     # Compact eyebrow head at tooth height!
        (2.85, 0.68), (1.95, 0.15),                                 # Diagonal sweep down-left
        (1.12, -0.45), (0.95, -1.38), (1.18, -2.28),                # Vertical left belly wall
        (2.10, -2.55), (3.04, -2.55), (3.98, -2.42),                # Crisp 3-dot flat bottom!
    ],
    [],
)

# --- DAL & THAL (د / ذ) ---
# Exact 6-dot compact Dal from ref_s1 & ساده (ref_dark_hero):
DAL_ISOL: GlyphTuple = (
    3.6,
    [
        (1.55, 2.22), (2.38, 1.72), (2.82, 0.88),
        (2.48, 0.0), (1.52, 0.0), (0.56, 0.0),
    ],
    [],
)

# Exact Final ـد from آینده (ref_dark_hero): compact & tight right entry + angled back + flat foot!
DAL_FINA: GlyphTuple = (
    3.55,
    [
        (3.05, 0.0), (2.35, 0.62),
        (2.05, 1.52), (1.72, 2.40),                 # Angled upper arm
        (1.68, 0.0), (0.74, 0.0),                   # Flat baseline foot
    ],
    [],
)

# --- REH FAMILY (ر / ز / ژ) ---
# Exact 5-dot Reh from ref_s1 (3 vertical dots + 2 curved lower-left tail dots):
REH_ISOL: GlyphTuple = (
    3.2,
    [
        (2.25, 1.58), (2.25, 0.64), (2.20, -0.30),
        (1.64, -1.06), (0.80, -1.48),
    ],
    [],
)

# Exact Final ـر from طراحی / برای / تهران / مهر (ref_dark_hero & ref_dark_cards):
# Subtle wrist turn (2.25, 0.48) then smooth 3-dot sweep below baseline!
REH_FINA: GlyphTuple = (
    3.65,
    [
        (3.15, 0.0), (2.25, 0.48), (2.25, -0.46), (1.78, -1.30), (0.98, -1.82),
    ],
    [],
)

# --- SEEN & SHEEN (س / ش) ---
# Exact Initial سـ from ref_s2 (top-center) & ساده / پنج‌شنبه (ref_dark_hero):
# Right & middle teeth 2 dots high, 3rd tooth 1 dot high, flat baseline valleys!
SEEN_INIT: GlyphTuple = (
    5.5,
    [
        (4.65, 1.86), (4.65, 0.92), (4.50, 0.0),    # Tooth 1 (right)
        (3.52, 0.0),
        (3.15, 1.84), (3.15, 0.90),                 # Tooth 2 (middle)
        (2.50, 0.0),
        (1.80, 0.92),                               # Tooth 3 (compact left tooth!)
        (1.48, 0.0), (0.50, 0.0),                   # Leftward baseline exit
    ],
    [],
)

SEEN_MEDI: GlyphTuple = (
    5.9,
    dedup_dots(
        [(5.40, 0.0), (0.50, 0.0)]
        + [(4.48, 1.86), (4.48, 0.92), (4.45, 0.0), (3.50, 0.0), (3.12, 1.84), (3.12, 0.90), (2.50, 0.0), (1.78, 0.92), (1.48, 0.0)]
    ),
    [],
)

# Crisp Ndot-style U-bowl for س / ش / ص / ض (vertical walls + flat bottom from ref_s1!):
_SEEN_BOWL = [
    (3.35, 0.90), (3.35, -0.05), (3.18, -0.98),
    (2.50, -1.65), (1.56, -1.65),
    (0.92, -0.98), (0.92, -0.05), (0.92, 0.90),
]

SEEN_ISOL: GlyphTuple = (
    7.0,
    dedup_dots([
        (6.05, 1.86), (6.05, 0.92), (5.85, 0.0),
        (4.90, 0.0),
        (4.62, 1.84), (4.62, 0.90),
        (4.05, 0.0),
    ] + _SEEN_BOWL),
    [],
)

SEEN_FINA: GlyphTuple = (
    7.5,
    dedup_dots(
        [(7.00, 0.0)]
        + [(6.05, 1.86), (6.05, 0.92), (5.98, 0.0), (5.00, 0.0), (4.65, 1.84), (4.65, 0.90), (4.08, 0.0)]
        + _SEEN_BOWL
    ),
    [],
)

# --- SAD & DAD (ص / ض) ---
# Exact Sad loop + tooth + U-bowl from ref_s1 (row 3 right):
_SAD_LOOP = [
    (2.60, 0.0), (3.55, 0.0), (4.48, 0.25), (5.05, 1.05),
    (4.65, 1.92), (3.72, 1.92), (2.92, 1.25),
]

SAD_INIT: GlyphTuple = (
    6.0,
    dedup_dots(
        [(0.50, 0.0), (1.45, 0.0), (1.72, 0.95), (2.35, 0.0)]
        + [(x + 0.10, y) for x, y in _SAD_LOOP]
    ),
    [],
)

SAD_MEDI: GlyphTuple = (
    6.6,
    dedup_dots(
        [(6.10, 0.0), (5.18, 0.05), (0.50, 0.0), (1.45, 0.0), (1.72, 0.95), (2.35, 0.0)]
        + [(x + 0.05, y) for x, y in _SAD_LOOP]
    ),
    [],
)

SAD_ISOL: GlyphTuple = (
    7.9,
    dedup_dots(
        [(x + 1.85, y) for x, y in _SAD_LOOP]
        + [(3.98, 0.0)]
        + _SEEN_BOWL
    ),
    [],
)

SAD_FINA: GlyphTuple = (
    8.5,
    dedup_dots([(8.00, 0.0), (7.05, 0.05)] + SAD_ISOL[1]),
    [],
)

# --- TAH & ZAH (ط / ظ) ---
# Cap-height aligned 7-dot vertical pillar (0..5.75) + flat baseline + 4-dot arched D-loop!
_TAH_STEM_AND_ARCH = (
    sample_line((1.55, 0.0), (1.55, 5.75), 7)
    + [(2.50, 0.0), (3.45, 0.0), (4.35, 0.25), (4.55, 1.18), (3.85, 1.92), (2.90, 1.85), (2.25, 1.18)]
)
TAH_ISOL: GlyphTuple = (5.4, dedup_dots([(0.62, 0.0)] + _TAH_STEM_AND_ARCH), [])
TAH_INIT: GlyphTuple = (5.3, dedup_dots([(0.50, 0.0)] + _TAH_STEM_AND_ARCH), [])
TAH_MEDI: GlyphTuple = (5.9, dedup_dots([(5.40, 0.0), (4.45, 0.0), (0.50, 0.0)] + _TAH_STEM_AND_ARCH), [])
TAH_FINA: GlyphTuple = (5.9, dedup_dots([(5.40, 0.0), (4.45, 0.0), (0.62, 0.0)] + _TAH_STEM_AND_ARCH), [])

# --- AIN & GHAIN (ع / غ) ---
# Exact architectural Ain from ref_s1 (flat 2-dot top, vertical left, flat mid-chin, flat 3-dot bottom!)
AIN_ISOL: GlyphTuple = (
    4.6,
    [
        (2.15, 3.15), (3.08, 3.15),                 # Flat 2-dot top
        (1.48, 2.42), (1.48, 1.52),                 # Vertical upper-left back
        (2.35, 1.32), (3.25, 1.42),                 # Signature 2-dot middle chin!
        (1.65, 0.60),                               # Neck transition
        (1.10, -0.25), (1.10, -1.20),               # Vertical lower-left wall
        (1.80, -1.98), (2.75, -1.98), (3.68, -1.98),  # Flat 3-dot horizontal bottom!
    ],
    [],
)

# Exact Initial عـ from ref_s2 (top-left):
AIN_INIT: GlyphTuple = (
    4.3,
    [
        (2.45, 2.48), (3.38, 2.32),
        (1.68, 1.88), (1.72, 0.92),
        (3.38, 0.18), (2.42, 0.0), (1.46, 0.0), (0.50, 0.0),
    ],
    [],
)

# Exact Medial ـعـ from ref_s2 (top-left): flat continuous baseline + neat 4-dot closed arch!
AIN_MEDI: GlyphTuple = (
    4.8,
    [
        (4.30, 0.0), (3.36, 0.0), (2.40, 0.0), (1.45, 0.0), (0.50, 0.0),
        (3.25, 0.92), (2.85, 1.78), (1.95, 1.78), (1.55, 0.92),
    ],
    [],
)

# Exact Final ـع from ref_s2 (top-left):
AIN_FINA: GlyphTuple = (
    5.0,
    [
        (4.50, 0.0), (3.54, 0.0), (2.58, 0.25),
        (3.28, 1.12), (2.92, 2.02), (1.96, 2.05), (1.48, 1.18),
        (1.20, 0.18), (1.10, -0.80), (1.15, -1.72),
        (2.05, -2.02), (3.00, -2.02), (3.92, -2.02),
    ],
    [],
)

# --- FEH & QAF (ف / ق) ---
# Exact Fe & Ghaf from ref_s1 (row 3 left), ref_s2 (row 3 center) & آفتابی (ref_dark_cards):
FEHLESS_ISOL: GlyphTuple = (
    5.9,
    dedup_dots(
        [(0.95, 1.80), (0.95, 0.85), (1.80, 0.0), (2.75, 0.0), (3.70, 0.0), (4.65, 0.22)]
        + ring_beads(4.15, 1.65, 0.82, 0.82, 5, start_deg=-55)
    ),
    [],
)

FEHLESS_INIT: GlyphTuple = (
    4.3,
    dedup_dots(
        [(0.50, 0.0), (1.45, 0.0), (2.40, 0.0), (3.35, 0.22)]
        + ring_beads(2.75, 1.62, 0.82, 0.82, 5, start_deg=-55)
    ),
    [],
)

FEHLESS_MEDI: GlyphTuple = (
    4.64,
    [
        (4.14, 0.0), (3.22, 0.0), (2.30, 0.0), (1.40, 0.0), (0.50, 0.0),
        (2.88, 1.02), (2.78, 1.96), (1.82, 1.96), (1.72, 1.02),
    ],
    [],
)

FEHLESS_FINA: GlyphTuple = (
    6.48,
    [
        (5.98, 0.0), (5.06, 0.0), (4.14, 0.0), (3.22, 0.0), (2.30, 0.0), (1.38, 0.18),
        (0.92, 1.06), (0.95, 2.00),
        (4.72, 1.02), (4.62, 1.96), (3.66, 1.96), (3.56, 1.02),
    ],
    [],
)

QAFLESS_ISOL: GlyphTuple = (
    5.3,
    dedup_dots(
        ring_beads(3.60, 1.88, 0.82, 0.82, 5, start_deg=-45)
        + [(4.30, 0.42), (4.12, -0.55), (3.42, -1.38), (2.48, -1.50), (1.54, -1.35), (1.02, -0.52), (1.02, 0.42), (1.02, 1.38)]
    ),
    [],
)

QAFLESS_FINA: GlyphTuple = (
    6.0,
    dedup_dots(
        [(5.50, 0.0), (4.58, 0.08)]
        + [(x + 0.05, y) for x, y in QAFLESS_ISOL[1]]
    ),
    [],
)

# --- KAF & GAF (ک / گ) ---
# Exact S-neck + straight 3-dot diagonal Sarkash from ref_s1 (row 4 right) & ref_s2 (row 2 right)!
KAF_INIT: GlyphTuple = (
    4.6,
    [
        (0.50, 0.0), (1.45, 0.0), (2.40, 0.0), (3.32, 0.25),
        (3.15, 1.18), (2.52, 1.92),                 # Inward S-neck waist!
        (2.45, 2.85), (3.28, 3.32), (4.10, 3.80),   # Straight 3-dot diagonal Sarkash!
    ],
    [],
)

KAF_MEDI: GlyphTuple = (
    4.9,
    [
        (4.40, 0.0), (3.42, 0.0), (2.45, 0.0), (1.48, 0.0), (0.50, 0.0),
        (2.98, 0.95), (2.42, 1.75),
        (2.38, 2.68), (3.20, 3.16), (4.02, 3.65),
    ],
    [],
)

KAF_ISOL: GlyphTuple = (
    6.4,
    [
        (0.95, 1.80), (0.95, 0.85),                             # Left vertical wall (2 dots)
        (1.80, 0.0), (2.75, 0.0), (3.70, 0.0), (4.62, 0.22),    # Flat horizontal pan (4 dots)
        (4.78, 1.15), (4.15, 1.90),                             # Inward S-neck waist!
        (4.02, 2.82), (4.85, 3.30), (5.68, 3.78),               # Straight 3-dot diagonal Sarkash!
    ],
    [],
)

KAF_FINA: GlyphTuple = (
    7.0,
    [
        (6.50, 0.0), (5.55, 0.0),
        (0.95, 1.80), (0.95, 0.85),
        (1.80, 0.0), (2.75, 0.0), (3.70, 0.0), (4.65, 0.0),
        (4.92, 0.95), (4.25, 1.75),
        (4.12, 2.68), (4.95, 3.16), (5.78, 3.65),
    ],
    [],
)

# Gaf adds the exact parallel 3-dot upper Sarkash from ref_s1 (Gaf)!
GAF_INIT = with_nuqta(KAF_INIT, [(2.15, 3.82), (2.98, 4.30), (3.80, 4.78)])
GAF_MEDI = with_nuqta(KAF_MEDI, [(2.08, 3.66), (2.90, 4.14), (3.72, 4.62)])
GAF_ISOL = with_nuqta(KAF_ISOL, [(3.72, 3.80), (4.55, 4.28), (5.38, 4.76)])
GAF_FINA = with_nuqta(KAF_FINA, [(3.82, 3.66), (4.65, 4.14), (5.48, 4.62)])

# --- LAM & LAM-ALEF (ل / لا) ---
# Cap-height aligned Lam (0..5.75) matching English Ndot57 ascenders!
_LAM_CORE = (
    sample_line((3.65, 5.75), (3.65, 0.0), 7)
    + [(3.48, -0.92), (2.75, -1.55), (1.82, -1.55), (1.15, -0.92), (1.15, 0.0)]
)
LAM_ISOL: GlyphTuple = (4.7, _LAM_CORE, [])
LAM_INIT: GlyphTuple = (
    2.9,
    [(0.50, 0.0), (1.45, 0.0)] + sample_line((2.05, 0.72), (2.05, 5.75), 6),
    [],
)
LAM_MEDI: GlyphTuple = (
    2.9,
    [(2.40, 0.0), (0.50, 0.0)] + sample_line((1.45, 0.0), (1.45, 5.75), 7),
    [],
)
LAM_FINA: GlyphTuple = (
    5.3,
    dedup_dots([(4.80, 0.0)] + _LAM_CORE),
    [],
)

LAM_ALEF_ISOL: GlyphTuple = (
    4.9,
    dedup_dots(
        sample_line((3.85, 5.75), (2.15, 0.85), 6)
        + [(1.70, 0.0), (2.68, 0.0)]
        + sample_line((3.10, 0.90), (1.05, 5.75), 6)
    ),
    [],
)
LAM_ALEF_FINA: GlyphTuple = (
    5.5,
    dedup_dots([(5.00, 0.0), (4.10, 0.35)] + LAM_ALEF_ISOL[1]),
    [],
)
LAM_ALEF_MADDA_ISOL = with_nuqta(LAM_ALEF_ISOL, [(0.75, 5.75), (1.68, 5.95)])
LAM_ALEF_MADDA_FINA = with_nuqta(LAM_ALEF_FINA, [(0.75, 5.75), (1.68, 5.95)])

# --- MEEM (م) ---
# Exact Mim from ref_s1 (row 4 center) & ref_s2 (row 2 center) & مهر (ref_dark_cards):
MEEM_ISOL: GlyphTuple = (
    4.4,
    [
        (2.05, 0.55), (2.98, 0.45), (3.52, 1.18), (3.18, 2.05), (2.25, 2.15), (1.58, 1.45),
        (1.12, 0.62), (1.05, -0.32), (1.05, -1.26), (1.05, -2.20),
    ],
    [],
)

MEEM_INIT: GlyphTuple = (
    4.1,
    [
        (0.50, 0.0), (1.45, 0.0), (2.38, 0.12),
        (3.25, 0.45), (3.35, 1.38), (2.52, 1.72), (1.88, 1.02),
    ],
    [],
)

# Exact clean arch-on-baseline Medial ـمـ from ref_s2 (row 2 center)!
MEEM_MEDI: GlyphTuple = (
    4.8,
    [
        (4.30, 0.0), (3.35, 0.0), (2.40, 0.0), (1.45, 0.0), (0.50, 0.0),
        (3.02, 0.88), (2.40, 1.55), (1.78, 0.88),
    ],
    [],
)

MEEM_FINA: GlyphTuple = (
    4.9,
    [
        (4.40, 0.0), (3.45, 0.0), (2.50, 0.08),
        (3.15, 0.92), (2.55, 1.62), (1.78, 1.05),
        (1.22, 0.25), (1.15, -0.70), (1.15, -1.65),
    ],
    [],
)

# --- NOON (ن) ---
# Exact 10-dot symmetric Nun from ref_s1 (3 vertical right + 3 bottom + 3 vertical left + 1 center dot):
_NOON_BOWL = [
    (3.75, 1.52), (3.75, 0.58), (3.75, -0.38),
    (3.15, -1.22), (2.22, -1.28), (1.30, -1.22),
    (0.85, -0.38), (0.85, 0.58), (0.85, 1.52),
]
NOON_ISOL: GlyphTuple = (4.7, _NOON_BOWL, nuqta_1(2.30, 1.98))
NOON_FINA: GlyphTuple = (
    5.4,
    dedup_dots([(4.90, 0.0), (4.05, 0.35)] + _NOON_BOWL),
    nuqta_1(2.30, 1.98),
)

# --- WAW (و) ---
# Continuous unbroken 9-dot Waw loop + curved tail matching Yav in ref_s1!
_WAW_CORE = [
    (1.58, 1.46), (1.82, 2.38), (2.76, 2.40), (3.22, 1.54), (2.34, 0.88),
    (3.22, 0.56), (2.78, -0.34), (2.02, -1.00), (1.08, -1.30),
]
WAW_ISOL: GlyphTuple = (4.1, _WAW_CORE, [])
WAW_FINA: GlyphTuple = (4.85, dedup_dots([(4.35, 0.0), (3.42, 0.0)] + _WAW_CORE), [])

# --- HEH (ه) ---
# Exact 7-dot asymmetric Persian teardrop ه from ساده / آینده (ref_dark_hero) & ref_s1!
HEH_ISOL: GlyphTuple = (
    3.9,
    [
        (1.70, 2.68),                               # Signature top-left Persian teardrop tip!
        (1.12, 1.82), (1.00, 0.88),                 # Left curve
        (1.72, 0.12), (2.66, 0.35),                 # Bottom curve
        (2.88, 1.28), (2.28, 2.00),                 # Right closure
    ],
    [],
)

# Exact double-eye pretzel هـ (Initial) from ref_s2 (row 2 left):
HEH_INIT: GlyphTuple = (
    4.9,
    [
        (0.50, 0.0), (1.45, 0.0), (2.40, 0.0), (3.35, 0.05), (4.22, 0.42),
        (4.32, 1.35), (3.65, 1.98), (2.75, 1.48),
        (2.25, 2.28), (1.45, 1.65), (1.85, 0.82),
    ],
    [],
)

# Compact symmetric figure-8 ـهـ (Medial) matching تهران & مهر (ref_dark_cards) & ref_s2!
HEH_MEDI: GlyphTuple = (
    3.8,
    [
        (3.30, 0.0), (2.38, 0.0), (1.42, 0.0), (0.50, 0.0),
        (2.42, 0.90), (1.90, 1.66), (1.38, 0.90),      # Upper eye
        (2.42, -0.90), (1.90, -1.66), (1.38, -0.90),   # Lower eye
    ],
    [],
)

# Exact Final ـه from ref_s2 (row 2 left) & پنج‌شنبه (ref_dark_cards):
HEH_FINA: GlyphTuple = (
    4.25,
    [
        (3.75, 0.0), (2.78, 0.05),
        (2.62, 1.02), (2.55, 1.96), (2.45, 2.88),      # Upright right spine
        (1.55, 2.35), (1.25, 1.42), (1.68, 0.55),      # Left closed teardrop flag
    ],
    [],
)

# --- PERSIAN YEH (ی) ---
# Smooth graceful semi-circular bowl + S-hook matching برای (ref_dark_hero) & Ye (ref_s1)!
YEH_ISOL: GlyphTuple = (
    5.2,
    [
        (3.95, 2.40), (3.00, 2.22), (2.68, 1.32), (3.48, 0.78), (4.22, 0.18),
        (3.98, -0.75), (3.35, -1.45), (2.42, -1.65), (1.50, -1.40),
        (0.95, -0.68), (0.88, 0.25), (0.95, 1.18),
    ],
    [],
)

# Exact sleek saucer Final ـی from طراحی (ref_dark_hero) & آفتابی (ref_dark_cards):
YEH_FINA: GlyphTuple = (
    5.3,
    [
        (4.80, 0.0), (3.85, -0.05), (4.15, -0.92),     # Right tuck under baseline
        (3.45, -1.62), (2.50, -1.68), (1.55, -1.52),   # Sleek saucer bottom
        (0.92, -0.78), (0.92, 0.18),                   # Left upturned rim
    ],
    [],
)

# --- HAMZA (ء) ---
HAMZA_ISOL: GlyphTuple = (
    3.5,
    [(2.42, 2.38), (1.48, 2.48), (1.02, 1.62), (1.75, 0.98), (2.68, 1.05), (1.52, 0.08)],
    [],
)

TATWEEL_GLYPH: GlyphTuple = (2.0, [(1.50, 0.0), (0.50, 0.0)], [])


# ==============================================================================
# 2. COMPLETE PERSIAN LETTER TABLE
# ==============================================================================
PERSIAN_LETTERS: List[Dict] = [
    {"char": "\u0622", "label": "آ", "name_fa": "آ", "name_en": "Alef Madda", "join": "R", "forms": {"isol": ALEF_MADDA_ISOL, "fina": ALEF_MADDA_FINA}},
    {"char": "\u0627", "label": "ا", "name_fa": "الف", "name_en": "alef", "join": "R", "forms": {"isol": ALEF_ISOL, "fina": ALEF_FINA}},
    {
        "char": "\u0628", "label": "ب", "name_fa": "ب", "name_en": "Be", "join": "D",
        "forms": {
            "isol": with_nuqta(BEHLESS_ISOL, nuqta_1(2.75, -1.25)),
            "init": with_nuqta(BEHLESS_INIT, nuqta_1(2.05, -1.25)),
            "medi": with_nuqta(BEHLESS_MEDI, nuqta_1(1.45, -1.25)),
            "fina": with_nuqta(BEHLESS_FINA, nuqta_1(2.68, -1.25)),
        },
    },
    {
        "char": "\u067E", "label": "پ", "name_fa": "پ", "name_en": "pe", "join": "D",
        "forms": {
            "isol": with_nuqta(BEHLESS_ISOL, nuqta_3_down(2.75, -1.22)),
            "init": with_nuqta(BEHLESS_INIT, nuqta_3_down(1.85, -1.22)),
            "medi": with_nuqta(BEHLESS_MEDI, nuqta_3_down(1.45, -1.22)),
            "fina": with_nuqta(BEHLESS_FINA, nuqta_3_down(2.68, -1.22)),
        },
    },
    {
        "char": "\u062A", "label": "ت", "name_fa": "ت", "name_en": "Te", "join": "D",
        "forms": {
            "isol": with_nuqta(BEHLESS_ISOL, nuqta_2(2.75, 2.35)),
            "init": with_nuqta(BEHLESS_INIT, nuqta_2(1.95, 3.35)),
            "medi": with_nuqta(BEHLESS_MEDI, nuqta_2(1.45, 3.05)),
            "fina": with_nuqta(BEHLESS_FINA, nuqta_2(2.68, 2.35)),
        },
    },
    {
        "char": "\u062B", "label": "ث", "name_fa": "ث", "name_en": "Se", "join": "D",
        "forms": {
            "isol": with_nuqta(BEHLESS_ISOL, nuqta_3_up(2.75, 2.30)),
            "init": with_nuqta(BEHLESS_INIT, nuqta_3_up(1.95, 3.30)),
            "medi": with_nuqta(BEHLESS_MEDI, nuqta_3_up(1.45, 3.00)),
            "fina": with_nuqta(BEHLESS_FINA, nuqta_3_up(2.68, 2.30)),
        },
    },
    {
        "char": "\u062C", "label": "ج", "name_fa": "ج", "name_en": "Jim", "join": "D",
        "forms": {
            "isol": with_nuqta(HAH_ISOL, nuqta_1(2.55, -0.55)),
            "init": with_nuqta(HAH_INIT, nuqta_1(2.55, -1.22)),
            "medi": with_nuqta(HAH_MEDI, nuqta_1(2.40, -1.22)),
            "fina": with_nuqta(HAH_FINA, nuqta_1(2.55, -1.15)),
        },
    },
    {
        "char": "\u0686", "label": "چ", "name_fa": "چ", "name_en": "Che", "join": "D",
        "forms": {
            "isol": with_nuqta(HAH_ISOL, nuqta_3_down(2.85, -0.12)),
            "init": with_nuqta(HAH_INIT, nuqta_3_down(2.55, -1.20)),
            "medi": with_nuqta(HAH_MEDI, nuqta_3_down(2.40, -1.20)),
            "fina": with_nuqta(HAH_FINA, nuqta_3_down(2.88, -0.74)),
        },
    },
    {
        "char": "\u062D", "label": "ح", "name_fa": "ح", "name_en": "He", "join": "D",
        "forms": {"isol": HAH_ISOL, "init": HAH_INIT, "medi": HAH_MEDI, "fina": HAH_FINA},
    },
    {
        "char": "\u062E", "label": "خ", "name_fa": "خ", "name_en": "Khe", "join": "D",
        "forms": {
            "isol": with_nuqta(HAH_ISOL, nuqta_1(2.55, 4.38)),
            "init": with_nuqta(HAH_INIT, nuqta_1(2.55, 3.35)),
            "medi": with_nuqta(HAH_MEDI, nuqta_1(2.50, 3.15)),
            "fina": with_nuqta(HAH_FINA, nuqta_1(2.55, 3.15)),
        },
    },
    {"char": "\u062F", "label": "د", "name_fa": "د", "name_en": "Dal", "join": "R", "forms": {"isol": DAL_ISOL, "fina": DAL_FINA}},
    {
        "char": "\u0630", "label": "ذ", "name_fa": "ذ", "name_en": "Zal", "join": "R",
        "forms": {
            "isol": with_nuqta(DAL_ISOL, nuqta_1(1.85, 3.35)),
            "fina": with_nuqta(DAL_FINA, nuqta_1(1.95, 3.35)),
        },
    },
    {"char": "\u0631", "label": "ر", "name_fa": "ر", "name_en": "Re", "join": "R", "forms": {"isol": REH_ISOL, "fina": REH_FINA}},
    {
        "char": "\u0632", "label": "ز", "name_fa": "ز", "name_en": "Ze", "join": "R",
        "forms": {
            "isol": with_nuqta(REH_ISOL, nuqta_1(2.22, 2.80)),
            "fina": with_nuqta(REH_FINA, nuqta_1(2.22, 1.75)),
        },
    },
    {
        "char": "\u0698", "label": "ژ", "name_fa": "ژ", "name_en": "Jhe", "join": "R",
        "forms": {
            "isol": with_nuqta(REH_ISOL, nuqta_3_up(2.15, 2.75)),
            "fina": with_nuqta(REH_FINA, nuqta_3_up(2.20, 1.72)),
        },
    },
    {
        "char": "\u0633", "label": "س", "name_fa": "س", "name_en": "Sin", "join": "D",
        "forms": {"isol": SEEN_ISOL, "init": SEEN_INIT, "medi": SEEN_MEDI, "fina": SEEN_FINA},
    },
    {
        "char": "\u0634", "label": "ش", "name_fa": "ش", "name_en": "Shin", "join": "D",
        "forms": {
            "isol": with_nuqta(SEEN_ISOL, nuqta_3_up(4.65, 2.85)),
            "init": with_nuqta(SEEN_INIT, nuqta_3_up(3.25, 2.85)),
            "medi": with_nuqta(SEEN_MEDI, nuqta_3_up(3.20, 2.85)),
            "fina": with_nuqta(SEEN_FINA, nuqta_3_up(4.68, 2.85)),
        },
    },
    {
        "char": "\u0635", "label": "ص", "name_fa": "ص", "name_en": "Sad", "join": "D",
        "forms": {"isol": SAD_ISOL, "init": SAD_INIT, "medi": SAD_MEDI, "fina": SAD_FINA},
    },
    {
        "char": "\u0636", "label": "ض", "name_fa": "ض", "name_en": "Zad", "join": "D",
        "forms": {
            "isol": with_nuqta(SAD_ISOL, nuqta_1(5.85, 3.15)),
            "init": with_nuqta(SAD_INIT, nuqta_1(4.15, 3.15)),
            "medi": with_nuqta(SAD_MEDI, nuqta_1(4.10, 3.15)),
            "fina": with_nuqta(SAD_FINA, nuqta_1(5.85, 3.15)),
        },
    },
    {
        "char": "\u0637", "label": "ط", "name_fa": "ط", "name_en": "Ta", "join": "D",
        "forms": {"isol": TAH_ISOL, "init": TAH_INIT, "medi": TAH_MEDI, "fina": TAH_FINA},
    },
    {
        "char": "\u0638", "label": "ظ", "name_fa": "ظ", "name_en": "Za", "join": "D",
        "forms": {
            "isol": with_nuqta(TAH_ISOL, nuqta_1(3.40, 3.18)),
            "init": with_nuqta(TAH_INIT, nuqta_1(3.40, 3.18)),
            "medi": with_nuqta(TAH_MEDI, nuqta_1(3.40, 3.18)),
            "fina": with_nuqta(TAH_FINA, nuqta_1(3.40, 3.18)),
        },
    },
    {
        "char": "\u0639", "label": "ع", "name_fa": "ع", "name_en": "Ayn", "join": "D",
        "forms": {"isol": AIN_ISOL, "init": AIN_INIT, "medi": AIN_MEDI, "fina": AIN_FINA},
    },
    {
        "char": "\u063A", "label": "غ", "name_fa": "غ", "name_en": "Ghayn", "join": "D",
        "forms": {
            "isol": with_nuqta(AIN_ISOL, nuqta_1(2.55, 4.35)),
            "init": with_nuqta(AIN_INIT, nuqta_1(2.55, 3.55)),
            "medi": with_nuqta(AIN_MEDI, nuqta_1(2.40, 3.05)),
            "fina": with_nuqta(AIN_FINA, nuqta_1(2.45, 3.25)),
        },
    },
    {
        "char": "\u0641", "label": "ف", "name_fa": "ف", "name_en": "Fe", "join": "D",
        "forms": {
            "isol": with_nuqta(FEHLESS_ISOL, nuqta_1(4.15, 3.60)),
            "init": with_nuqta(FEHLESS_INIT, nuqta_1(2.75, 3.55)),
            "medi": with_nuqta(FEHLESS_MEDI, nuqta_1(2.30, 3.22)),
            "fina": with_nuqta(FEHLESS_FINA, nuqta_1(4.14, 3.22)),
        },
    },
    {
        "char": "\u0642", "label": "ق", "name_fa": "ق", "name_en": "Ghaf", "join": "D",
        "forms": {
            "isol": with_nuqta(QAFLESS_ISOL, nuqta_2(3.60, 3.78)),
            "init": with_nuqta(FEHLESS_INIT, nuqta_2(2.75, 3.55)),
            "medi": with_nuqta(FEHLESS_MEDI, nuqta_2(2.30, 3.22)),
            "fina": with_nuqta(QAFLESS_FINA, nuqta_2(3.65, 3.78)),
        },
    },
    {
        "char": "\u06A9", "label": "ک", "name_fa": "ک", "name_en": "Kaf", "join": "D",
        "forms": {"isol": KAF_ISOL, "init": KAF_INIT, "medi": KAF_MEDI, "fina": KAF_FINA},
    },
    {
        "char": "\u06AF", "label": "گ", "name_fa": "گ", "name_en": "Gaf", "join": "D",
        "forms": {"isol": GAF_ISOL, "init": GAF_INIT, "medi": GAF_MEDI, "fina": GAF_FINA},
    },
    {
        "char": "\u0644", "label": "ل", "name_fa": "ل", "name_en": "Lam", "join": "D",
        "forms": {"isol": LAM_ISOL, "init": LAM_INIT, "medi": LAM_MEDI, "fina": LAM_FINA},
    },
    {
        "char": "\u0645", "label": "م", "name_fa": "م", "name_en": "Mim", "join": "D",
        "forms": {"isol": MEEM_ISOL, "init": MEEM_INIT, "medi": MEEM_MEDI, "fina": MEEM_FINA},
    },
    {
        "char": "\u0646", "label": "ن", "name_fa": "ن", "name_en": "Nun", "join": "D",
        "forms": {
            "isol": NOON_ISOL,
            "init": with_nuqta(BEHLESS_INIT, nuqta_1(2.15, 3.35)),
            "medi": with_nuqta(BEHLESS_MEDI, nuqta_1(1.45, 3.05)),
            "fina": NOON_FINA,
        },
    },
    {"char": "\u0648", "label": "و", "name_fa": "و", "name_en": "Yav", "join": "R", "forms": {"isol": WAW_ISOL, "fina": WAW_FINA}},
    {
        "char": "\u0647", "label": "ه", "name_fa": "ه", "name_en": "He", "join": "D",
        "forms": {"isol": HEH_ISOL, "init": HEH_INIT, "medi": HEH_MEDI, "fina": HEH_FINA},
    },
    {
        "char": "\u06CC", "label": "ی", "name_fa": "ی", "name_en": "Ye", "join": "D",
        "forms": {
            "isol": YEH_ISOL,
            "init": with_nuqta(BEHLESS_INIT, nuqta_2(1.85, -1.25)),
            "medi": with_nuqta(BEHLESS_MEDI, nuqta_2(1.45, -1.25)),
            "fina": YEH_FINA,
        },
    },
    # Extra essential Persian forms
    {
        "char": "\u0626", "label": "ئ", "name_fa": "ئ", "name_en": "Ye Hamza", "join": "D",
        "forms": {
            "isol": with_nuqta(YEH_ISOL, mini_hamza(2.15, 3.35)),
            "init": with_nuqta(BEHLESS_INIT, mini_hamza(1.90, 3.35)),
            "medi": with_nuqta(BEHLESS_MEDI, mini_hamza(1.45, 3.05)),
            "fina": with_nuqta(YEH_FINA, mini_hamza(2.55, 1.45)),
        },
    },
    {
        "char": "\u0624", "label": "ؤ", "name_fa": "ؤ", "name_en": "Vav Hamza", "join": "R",
        "forms": {
            "isol": with_nuqta(WAW_ISOL, mini_hamza(2.35, 3.45)),
            "fina": with_nuqta(WAW_FINA, mini_hamza(2.35, 3.45)),
        },
    },
    {"char": "\u0621", "label": "ء", "name_fa": "ء", "name_en": "Hamza", "join": "U", "forms": {"isol": HAMZA_ISOL}},
    {"char": "\uFEFB", "label": "لا", "name_fa": "لا", "name_en": "Lam-Alef", "join": "R", "forms": {"isol": LAM_ALEF_ISOL, "fina": LAM_ALEF_FINA}},
]

EXTRA_CHAR_ALIASES = {
    "\u0643": "\u06A9",
    "\u064A": "\u06CC",
    "\u0623": "\u0627",
    "\u0625": "\u0627",
}


# ==============================================================================
# 3. PERSIAN NUMERALS (۰..۹) & PUNCTUATION — Cap-Height Matched (0..5.8) to Ndot57!
# ==============================================================================
PERSIAN_DIGITS: Dict[str, GlyphTuple] = {
    # Compact 6-dot hexagonal ring matching ۲۲:۱۰ (ref_dark_cards)!
    "۰": (3.6, ring_beads(1.80, 2.15, 0.94, 0.94, 6, start_deg=0), []),
    # 7-dot gently curved ۱ matching ۲۲:۱۰ & English Ndot57 Cap-Height!
    "۱": (
        2.7,
        [(1.10, 5.76), (1.26, 4.80), (1.38, 3.84), (1.45, 2.88), (1.49, 1.92), (1.50, 0.96), (1.50, 0.0)],
        [],
    ),
    # Smooth curved U-cup + left stem ۲ matching ۲۲:۱۰ & ۲۹ & ref_s3!
    "۲": (
        4.4,
        [
            (1.05, 5.75), (1.18, 4.78), (1.68, 3.92), (2.62, 3.95), (3.25, 4.72), (3.32, 5.68),
            (1.48, 2.94), (1.50, 1.96), (1.52, 0.98), (1.52, 0.0),
        ],
        [],
    ),
    # Exact double-cup ۳ from ref_s3 at Cap-Height!
    "۳": (
        5.1,
        [
            (1.02, 5.75), (1.18, 4.78), (1.82, 4.08),
            (2.52, 4.80), (2.58, 5.74),
            (3.26, 4.18), (4.02, 4.82), (4.10, 5.76),
            (1.46, 3.00), (1.49, 2.00), (1.50, 1.00), (1.50, 0.0),
        ],
        [],
    ),
    # Exact open-right C-hook + flat 3-dot crossbar ۴ from ref_s3 at Cap-Height!
    "۴": (
        4.6,
        [
            (1.16, 5.76), (1.38, 4.80), (1.48, 3.84), (1.48, 2.88), (1.48, 1.92), (1.48, 0.96), (1.48, 0.0),
            (2.36, 5.76), (3.32, 5.76), (2.38, 4.80),   # Open-right upper C-arm!
            (2.44, 3.84), (3.38, 3.84),                 # Crisp flat horizontal crossbar!
        ],
        [],
    ),
    # Exact compact rounded ۵ from ref_s3 & ۱۵° (ref_dark_cards)!
    "۵": (
        4.8,
        [
            (2.40, 5.65),                               # Top apex
            (1.75, 4.82), (1.22, 3.92), (0.95, 2.95), (0.92, 1.95), (1.08, 0.98), (1.68, 0.22),
            (2.40, 0.95),                               # Center dimple!
            (3.12, 0.22), (3.72, 0.98), (3.88, 1.95), (3.85, 2.95), (3.58, 3.92), (3.05, 4.82),
        ],
        [],
    ),
    # Exact sleek ۶ from ref_s3 at Cap-Height!
    "۶": (
        4.5,
        [
            (2.08, 5.72), (3.02, 5.72), (1.58, 4.82), (2.22, 3.98), (3.22, 4.28),
            (2.72, 3.12), (2.15, 2.30), (1.62, 1.50), (1.12, 0.72), (0.92, -0.18),
        ],
        [],
    ),
    # Exact punchy ۷ from ref_s3 at Cap-Height!
    "۷": (
        4.5,
        dedup_dots(
            sample_line((0.92, 5.75), (2.25, 0.0), 7)
            + sample_line((3.58, 5.75), (2.25, 0.0), 7)
        ),
        [],
    ),
    # Exact punchy ۸ from ref_s3 at Cap-Height!
    "۸": (
        4.5,
        dedup_dots(
            sample_line((0.92, 0.0), (2.25, 5.75), 7)
            + sample_line((3.58, 0.0), (2.25, 5.75), 7)
        ),
        [],
    ),
    # Exact flat-chin ۹ from ref_s3 & ۲۹ at Cap-Height!
    "۹": (
        4.4,
        [
            (1.78, 5.75), (2.74, 5.75),
            (1.18, 4.88), (1.48, 3.92), (2.42, 3.78),
            (3.28, 4.85), (3.34, 3.85), (3.36, 2.88), (3.36, 1.92), (3.36, 0.96), (3.36, 0.0),
        ],
        [],
    ),
}

PERSIAN_PUNCTUATION: Dict[str, GlyphTuple] = {
    ".": (2.0, [(1.0, 0.12)], []),
    ":": (2.2, [(1.1, 0.18), (1.1, 2.85)], []),
    "!": (2.2, [(1.1, 5.65), (1.1, 4.68), (1.1, 3.70), (1.1, 2.72), (1.1, 0.12)], []),
    "،": (2.3, [(1.10, 0.15), (1.18, 1.12), (1.68, 1.92)], []),
    "؛": (2.3, [(1.10, 1.95), (1.18, 2.92), (1.68, 3.72)], [(1.15, 0.15)]),
    "؟": (
        4.1,
        [
            (3.08, 4.65), (2.70, 5.60), (1.72, 5.60), (1.20, 4.72),
            (1.70, 3.84), (2.18, 2.95), (2.20, 1.98),
        ],
        [(2.20, 0.15)],
    ),
    "٪": (
        5.6,
        sample_line((1.10, 0.10), (4.50, 5.65), 7),
        ring_beads(1.60, 4.65, 0.68, 0.68, 4, start_deg=45) + ring_beads(4.00, 1.10, 0.68, 0.68, 4, start_deg=45),
    ),
    "«": (
        4.6,
        [(1.95, 3.75), (1.28, 3.05), (0.62, 2.35), (1.28, 1.65), (1.95, 0.95)]
        + [(3.85, 3.75), (3.18, 3.05), (2.52, 2.35), (3.18, 1.65), (3.85, 0.95)],
        [],
    ),
    "»": (
        4.6,
        [(0.75, 3.75), (1.42, 3.05), (2.08, 2.35), (1.42, 1.65), (0.75, 0.95)]
        + [(2.65, 3.75), (3.32, 3.05), (3.98, 2.35), (3.32, 1.65), (2.65, 0.95)],
        [],
    ),
    "(": (2.9, [(1.95, 5.7), (1.35, 4.65), (1.05, 3.5), (0.98, 2.35), (1.05, 1.2), (1.35, 0.05), (1.95, -1.0)], []),
    ")": (2.9, [(0.95, 5.7), (1.55, 4.65), (1.85, 3.5), (1.92, 2.35), (1.85, 1.2), (1.55, 0.05), (0.95, -1.0)], []),
    "°": (2.4, ring_beads(1.20, 5.35, 0.64, 0.64, 4, start_deg=45), []),
    "×": (3.6, [(1.0, 1.1), (1.8, 1.9), (2.6, 2.7), (1.0, 2.7), (2.6, 1.1)], []),
    "•": (2.4, [(1.20, 2.15)], []),
    "ـ": TATWEEL_GLYPH,
}


# ==============================================================================
# 4. CONTEXTUAL JOINING & BIDI SHAPER
# ==============================================================================
LETTER_MAP: Dict[str, Dict] = {entry["char"]: entry for entry in PERSIAN_LETTERS}
LETTER_MAP["\u0640"] = {
    "char": "\u0640", "label": "ـ", "name_fa": "کشیده", "name_en": "Tatweel", "join": "D",
    "forms": {"isol": TATWEEL_GLYPH, "init": TATWEEL_GLYPH, "medi": TATWEEL_GLYPH, "fina": TATWEEL_GLYPH},
}
LETTER_MAP["\uFEFC"] = {
    "char": "\uFEFC", "label": "لآ", "name_fa": "لآ", "name_en": "Lam-Alef Madda", "join": "R",
    "forms": {"isol": LAM_ALEF_MADDA_ISOL, "fina": LAM_ALEF_MADDA_FINA},
}


def get_join_type(ch: str) -> str:
    ch = EXTRA_CHAR_ALIASES.get(ch, ch)
    if ch in LETTER_MAP:
        return LETTER_MAP[ch]["join"]
    return "U"


def shape_persian_word_tokens(text: str) -> List[Dict]:
    chars = [EXTRA_CHAR_ALIASES.get(c, c) for c in text if not (0x064B <= ord(c) <= 0x0655)]

    ligated: List[str] = []
    i = 0
    while i < len(chars):
        if chars[i] == "\u0644" and i + 1 < len(chars) and chars[i + 1] in ("\u0627", "\u0622"):
            ligated.append("\uFEFB" if chars[i + 1] == "\u0627" else "\uFEFC")
            i += 2
        else:
            ligated.append(chars[i])
            i += 1

    shaped_logical = []
    n = len(ligated)
    for idx, ch in enumerate(ligated):
        if ch == "\u200c":
            shaped_logical.append({"type": "zwnj", "char": ch, "width": 0})
            continue
        if ch == " ":
            shaped_logical.append({"type": "space", "char": ch, "width": 235})
            continue
        if ch in LETTER_MAP:
            j_cur = get_join_type(ch)
            prev_ch = ligated[idx - 1] if idx > 0 else ""
            next_ch = ligated[idx + 1] if idx + 1 < n else ""
            joins_right = (j_cur in ("D", "R")) and (get_join_type(prev_ch) == "D")
            joins_left = (j_cur == "D") and (get_join_type(next_ch) in ("D", "R"))

            if joins_right and joins_left:
                form = "medi"
            elif joins_right:
                form = "fina"
            elif joins_left:
                form = "init"
            else:
                form = "isol"

            w_grid, body, nuqta = LETTER_MAP[ch]["forms"][form]
            shaped_logical.append({
                "type": "persian",
                "char": ch,
                "form": form,
                "w_grid": w_grid,
                "width": round(w_grid * 100),
                "body": body,
                "nuqta": nuqta,
            })
        elif ch in PERSIAN_DIGITS:
            w_grid, body, nuqta = PERSIAN_DIGITS[ch]
            shaped_logical.append({
                "type": "persian_num",
                "char": ch,
                "form": "isol",
                "w_grid": w_grid,
                "width": round(w_grid * 100),
                "body": body,
                "nuqta": nuqta,
            })
        elif ch in PERSIAN_PUNCTUATION:
            w_grid, body, nuqta = PERSIAN_PUNCTUATION[ch]
            shaped_logical.append({
                "type": "persian_punct",
                "char": ch,
                "form": "isol",
                "w_grid": w_grid,
                "width": round(w_grid * 100),
                "body": body,
                "nuqta": nuqta,
            })
        else:
            shaped_logical.append({"type": "latin", "char": ch})

    def token_dir(tok: Dict) -> str:
        t = tok["type"]
        if t == "persian":
            return "R"
        if t == "persian_num":
            return "L"
        if t == "latin":
            if tok["char"].isalnum():
                return "L"
            return "N"
        return "N"

    dirs = [token_dir(tok) for tok in shaped_logical]
    has_rtl = any(d == "R" for d in dirs)
    base_dir = "R" if has_rtl else "L"

    resolved = list(dirs)
    open_l_paren = False
    for idx in range(len(resolved)):
        ch = shaped_logical[idx].get("char", "")
        if ch == "(":
            prev_s = next((dirs[k] for k in range(idx - 1, -1, -1) if dirs[k] in ("L", "R")), base_dir)
            next_s = next((dirs[k] for k in range(idx + 1, len(dirs)) if dirs[k] in ("L", "R")), base_dir)
            if prev_s == "L" or next_s == "L":
                resolved[idx] = "L"
                open_l_paren = True
        elif ch == ")" and open_l_paren:
            resolved[idx] = "L"
            open_l_paren = False

    for idx in range(len(resolved)):
        if resolved[idx] == "N":
            prev_strong = next((resolved[k] for k in range(idx - 1, -1, -1) if resolved[k] in ("L", "R")), base_dir)
            next_strong = next((resolved[k] for k in range(idx + 1, len(resolved)) if resolved[k] in ("L", "R")), base_dir)
            if shaped_logical[idx].get("char") == "°" and prev_strong == "L":
                resolved[idx] = "L"
            else:
                resolved[idx] = prev_strong if prev_strong == next_strong else base_dir

    runs = []
    cur_run = []
    cur_is_ltr = None
    for tok, d in zip(shaped_logical, resolved):
        is_ltr = (d == "L")
        if cur_is_ltr is None or is_ltr == cur_is_ltr:
            cur_run.append(tok)
            cur_is_ltr = is_ltr
        else:
            runs.append((cur_is_ltr, cur_run))
            cur_run = [tok]
            cur_is_ltr = is_ltr
    if cur_run:
        runs.append((cur_is_ltr, cur_run))

    BIDI_MIRROR = {"«": "»", "»": "«", "(": ")", ")": "("}
    visual_tokens = []
    run_seq = runs if base_dir == "L" else list(reversed(runs))
    for is_ltr, run_tokens in run_seq:
        if is_ltr:
            visual_tokens.extend(run_tokens)
        else:
            for tok in reversed(run_tokens):
                ch = tok.get("char", "")
                if ch in BIDI_MIRROR and ch in PERSIAN_PUNCTUATION:
                    mch = BIDI_MIRROR[ch]
                    wg, body, nuqta = PERSIAN_PUNCTUATION[mch]
                    tok = dict(tok, char=mch, w_grid=wg, body=body, nuqta=nuqta, width=round(wg * 100))
                visual_tokens.append(tok)
    return visual_tokens
