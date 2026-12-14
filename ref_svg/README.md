# Nothing Persian Dot Matrix — Vector SVG Glyph Pack

This package contains **79 clean vector SVG glyphs** extracted from the Persian dot-matrix typeface specimen sheet, prepared for compilation into `.ttf`, `.otf`, and `.woff2` fonts (e.g., via Antigravity, FontForge, or `fontTools`).

## Contents
- `glyphs/*.svg` — 79 vector SVG files (pure `<path>` Bezier circles, 1000 UPM coordinate system, `viewBox="0 0 <advance_width> 1000"`).
- `manifest.json` — Complete metadata mapping every SVG to its glyph name, Unicode codepoint (`U+XXXX`), Persian character, positional form (`isolated`, `init`, `medi`, `fina`), advance width, and exact `(x, y)` dot coordinates.
- `preview.html` — Open in any browser to visually inspect all 79 extracted vector glyphs.

## Instructions for Antigravity (SVG → TTF / WOFF2)
1. Use `manifest.json` to map each `glyphs/<glyph_name>.svg` to its `unicode_dec` (for isolated, numeral, and punctuation glyphs) and OpenType positional glyph names (`.init`, `.medi`, `.fina`).
2. Set font metrics: `unitsPerEm = 1000`, `ascender = 800`, `descender = -200`, `baseline` at SVG `y = 800`.
3. For missing positional forms of letters sharing the same skeleton (e.g., پ/ت/ث/ن/ی share بـ/ـبـ; چ/ح/خ share جـ/ـجـ/ـج; ش shares س; غ shares ع; گ shares ک; ق shares ف), clone the base positional glyph and adjust dot positions using the same `dot_radius = 33.5`.
4. Add OpenType `GSUB` features (`isol`, `init`, `medi`, `fina`, `rlig` for `لا`) for RTL Arabic/Persian script (`arab` / `FAR `).
5. Export to `.ttf` and `.woff2`.
