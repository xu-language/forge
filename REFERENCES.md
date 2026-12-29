# Technical Standards & Academic References

Forge (`org.xulang.forge`) implements published text-buffer data structures, Unicode segmentation standards, and AEAD transport specifications cleanly from primary references:

1. **Piece Table Text Buffer Data Structure**:
   - Charles Crowley, *Data Structures for Text Sequences*, University of New Mexico Technical Report / *Dr. Dobb's Journal* (1998): https://www.cs.unm.edu/~crowley/papers/sds.pdf
   - Applied in: `text/piece_table.xu` (`orig_buf`, append-only `add_buf`, piece descriptors with per-piece LF counts, sequential append coalescing, and threshold compaction).
2. **Unicode Standard Annex #11 (East Asian Width) & Annex #29 (Unicode Text Segmentation)**:
   - Ken Lunde, *Unicode Standard Annex #11: East Asian Width*, Unicode Consortium: https://www.unicode.org/reports/tr11/
   - Mark Davis & Laurențiu Iancu, *Unicode Standard Annex #29: Unicode Text Segmentation*, Unicode Consortium: https://www.unicode.org/reports/tr29/
   - Applied in: `core/unicode.xu` (`cp_display_width`, `is_grapheme_extend`, `line_visual_col`, `visual_col_to_byte`).
3. **ChaCha20 and Poly1305 for Authenticated Encryption (IETF RFC 8439)**:
   - Y. Nir & A. Langley, *ChaCha20 and Poly1305 for IETF Protocols*, RFC 8439 (May 2018): https://datatracker.ietf.org/doc/html/rfc8439
   - Applied in: `platform/xuos_abi.xu` (`xuos_cc_block`, `xuos_comp_open_input` for XUOS `XuDisplayD` authenticated input packets).
4. **WHATWG Encoding Standard (UTF-8 Decoder Maximal Subpart Rule)**:
   - WHATWG, *Encoding Living Standard — UTF-8 decoder*: https://encoding.spec.whatwg.org/#utf-8-decoder
   - Applied in: `core/unicode.xu` (`utf8_decode_at`).
5. **Portable Network Graphics (PNG) Specification (ISO/IEC 15948 / RFC 2083)**:
   - Used via Xu stdlib `#image/png` in `platform/desktop.xu` (`host_desktop_encode_png_bytes`, `host_desktop_save_png`) and `platform/image_bg.xu` (`platform_load_bg_image`).
6. **W3C CSS Color Module Level 4 (HSL Color Model)**:
   - W3C CSS Working Group, *CSS Color Module Level 4 — HSL Colors*: https://www.w3.org/TR/css-color-4/#the-hsl-notation
   - Applied in: `core/color_math.xu` (`rgb_to_hsl`, `hsl_to_rgb`, `generate_harmonized_skin`, `invert_skin_mode`).
