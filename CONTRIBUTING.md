# Contributing to Pixeli Typeface

We welcome improvements to glyph geometry, Arabic/Persian shaping, kerning, Harakat alignment, and build tooling!

## How to Contribute
1. Fork this repository and create a feature branch.
2. Install build dependencies:
   ```bash
   pip install fonttools brotli pillow
   ```
3. Edit glyph coordinates or rules in `src/build_persian_font.py` (you can also use the built-in **Glyph Editor** inside `dist/test_font.html` to visually adjust dot positions and copy the JSON coordinates).
4. Rebuild and verify:
   ```bash
   python src/build_persian_font.py
   ```
   Check `preview/rhythm_nuqta_proof.png` and `dist/test_font.html`.
5. Open a Pull Request describing your changes and attach a screenshot if visual glyphs changed.

## License Agreement
By submitting a Pull Request or contribution to this repository, you agree that your contribution is licensed under the repository's [Non-Commercial Source-Available License](LICENSE).
