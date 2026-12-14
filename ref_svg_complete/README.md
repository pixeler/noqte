# Nothing Persian Dot Matrix — Complete Persian SVG Glyph Pack (139 Glyphs)

This package contains the **complete Persian typeface** in clean vector SVG format (139 glyphs total), including all **86 positional, joining, kashida, and Lam-Alef ligature glyphs**, ready for direct compilation into `.ttf` and `.woff2` via Antigravity or `fontTools`.

## Folder Structure
- `glyphs/` — All **139 vector SVG glyphs** (33 isolated + 25 `.init` + 25 `.medi` + 33 `.fina` + 2 `لا`/`ـلا` ligatures + 1 `ـ` kashida + 10 Persian numerals + 10 punctuation).
- `joining_only/` — Only the **86 joining/positional/ligature SVG glyphs** (`.init`, `.medi`, `.fina`, `ـ`, `لا`, `ـلا`) for quick isolated access.
- `manifest.json` — Full metadata + ready-to-compile **`opentype_gsub`** mapping (`init`, `medi`, `fina`, `rlig` for `arab`/`FAR `).
- `preview.html` — Open in any browser to visually inspect every glyph grouped by positional form.

## Instructions for Antigravity (SVG -> TTF / WOFF2)
1. Import all SVGs from `glyphs/` using `manifest.json` (`unitsPerEm = 1000`, `ascender = 800`, `descender = -200`, `baseline` at SVG `y = 800`).
2. Map isolated letters, numerals, punctuation, `آ` (`U+0622`), and `ـ` (`U+0640`) to their `unicode_dec` in the `cmap` table.
3. Compile the OpenType `GSUB` table directly from `manifest.json["opentype_gsub"]` (`init`, `medi`, `fina`, and `rlig` for `لا` / `ـلا`) under script `arab` and language `FAR `.
4. Optional kerning/spacing tip: Joining stems sit at `y = 592` with dot pitch `93.5` and radius `33.5`. To make adjacent connected letters join at exact single-dot spacing, tighten the connecting sidebearing (`sb_left` on `.init`/`.medi`, `sb_right` on `.medi`/`.fina`) to `13.25` units.
5. Export `.ttf` and `.woff2`.
