# Noqte Typeface (فونت دوزبانه نقطه)

A bilingual **Persian / Arabic + English dot-matrix & pixel variable typeface** designed by **Mahdi Khodadadi (Rooza)**, inspired by Nothing's dot-matrix aesthetic and engineered for crisp, authentic Persian/Arabic typography.

فونت دوزبانه نقطه‌ای و پیکسلی **نقطه (Noqte)** — طراحی‌شده توسط **مهدی خدادادی (شرکت روزا)** با الهام از تایپوگرافی نقطه‌ای ناتینگ و استانداردسازی‌شده بر اساس ریتم و اتصالات اصیل فارسی و عربی.

🌐 **Live Interactive Tester & Variable Font Demo / تست زنده فونت:** https://pixeler.github.io/noqte/

![Noqte Persian & English Specimen](preview/rhythm_nuqta_proof.png)

---

## Features / ویژگی‌ها

- **3-Axis Variable Font (`Noqte-VF.ttf` / `.woff2`):**
  - `wght` (`100..900`): From **Thin** (`r=30`) to **Black** (`r=72`)
  - `ROND` (`0..100`): Smoothly morphs from **razor-sharp square pixels** (`0`) to **circular dots** (`100`)
  - `wdth` (`75..115`): From **Condensed** (`75%`) to **Expanded** (`115%`)
- **4 Static Weights (`.otf` + `.woff2`):** `Light` (300), `Regular` (400), `Medium` (500), `Bold` (700)
- **Complete Persian & Arabic Shaping (`GSUB` + `GDEF`):**
  - Full `init`, `medi`, `fina`, `rlig`, `calt` joining for all 33 Persian letters + Arabic forms (`ي`, `ى`, `ك`, `ة`, `ٱ`)
  - `IgnoreMarks` + `GDEF` `@MARKS` so diacritics never break cursive joining
- **Half-Size (`0.5x`) Harakat & Connected Hamza:**
  - All 12 Arabic diacritics (`َ ً ِ ٍ ُ ٌ ّ ْ ٓ ٔ ٕ ٰ`) and connected Hamza forms (`ئـ`, `ـئـ`, `ـئ`, `ـأ`, `ـإ`, `ـؤ`) use `0.5x` dots with standard dot-to-dot clearance
- **Interactive Test & Built-In Glyph Editor:** Open `dist/test_font.html` in any browser to test live 3-axis VF sliders, Persian/Arabic/English specimens, and edit glyph dots interactively.

![Flight Board Specimen](preview/flight_board_noqte.png)

---

## Quick Start / استفاده سریع

### Desktop Installation
Install `dist/Noqte-VF.ttf` (recommended for variable axes) or the static `.otf` files in `dist/`:
- `dist/Noqte-Light.otf`
- `dist/Noqte-Regular.otf`
- `dist/Noqte-Medium.otf`
- `dist/Noqte-Bold.otf`

### Web Usage (`@font-face`)
```css
@font-face {
  font-family: 'Noqte';
  src: url('dist/Noqte-VF.woff2') format('woff2-variations');
  font-weight: 100 900;
  font-stretch: 75% 115%;
  font-style: normal;
}

.noqte-dots {
  font-family: 'Noqte', sans-serif;
  font-variation-settings: 'wght' 400, 'ROND' 100, 'wdth' 100;
}

.noqte-bitmap {
  font-family: 'Noqte', sans-serif;
  font-variation-settings: 'wght' 700, 'ROND' 0, 'wdth' 100;
}
```

---

## Building from Source / ساخت از سورس

### Requirements
- Python 3.10+
- `fonttools`, `brotli`, `pillow`

```bash
pip install fonttools brotli pillow
python src/build_persian_font.py
```

This compiles all `.otf`, `.woff2`, `Noqte-VF.ttf`, `Noqte-VF.woff2`, `dist/test_font.html`, and `preview/rhythm_nuqta_proof.png`.

---

## Repository Structure / ساختار مخزن

- `src/build_persian_font.py` — Master font compiler (OTF, 3-axis VF TTF, WOFF2, GSUB/GDEF/GPOS, HTML tester)
- `src/persian_glyphs.py` — Persian glyph & shaping definitions
- `src/render_glyph_table.py`, `src/render_step1_numerals.py` — Specimen & proof renderers
- `ref_svg_complete/` — Reference SVG dot-matrix glyph inputs
- `nothingfont/` — Base Latin/English dot-matrix glyph source
- `dist/` — Compiled fonts (`.otf`, `.ttf`, `.woff2`), `test_font.html`, `LICENSE.txt`, `README.md`
- `preview/` — Rendered specimen & proof images

---

## Contributing / مشارکت در بهبود

Community contributions, bug reports, kerning/spacing refinements, and glyph improvements are welcome under the repository's **Non-Commercial Source-Available License**. See [CONTRIBUTING.md](CONTRIBUTING.md) for details.

---

## License / لایسنس

**Non-Commercial Source-Available License** — Free for **personal, educational, research, and non-commercial use**, and open for **community improvements & Pull Requests**.
**Commercial / economic use is strictly prohibited** without a written commercial license. See [LICENSE](LICENSE) for full terms.

- **Designer & Developer:** Mahdi Khodadadi (`مهدی خدادادی`)
- **Company / Foundry:** Rooza (`روزا`)
- **Commercial Licensing & Contact:** `mahdidesign@gmail.com`
