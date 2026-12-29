# Forge (天工)

[![CI](https://github.com/xu-language/forge/actions/workflows/ci.yml/badge.svg)](https://github.com/xu-language/forge/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/xu-language/forge)](https://github.com/xu-language/forge/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)
[![Website](https://img.shields.io/badge/website-forge.xulang.org-FB923C)](https://forge.xulang.org)

English | [简体中文](README.zh-CN.md) | [Website](https://forge.xulang.org) | [Releases](https://github.com/xu-language/forge/releases/latest)

**Forge** (`org.xulang.forge`, Chinese brand **天工**) is a standalone, pure-Xu cross-platform GPU/framebuffer code and text editor extracted from XUOS with zero external repository coupling, part of the [Xu Ecosystem](https://xulang.org/ecosystem/).

> Academic papers, protocols, and standards acknowledgments: see [REFERENCES.md](REFERENCES.md).

## Architecture

Forge enforces a strict 10-package acyclic dependency DAG (`< 800` lines per `.xu` source file, zero `#xuos/*` or `../xuos` coupling):

1. `core/`: Zero-GC primitives, `u8x16` SIMD byte scanner, UTF-8 / UAX #11 East Asian Width / UAX #29 grapheme-aware visual columns, 10 built-in curated skins (`obsidian-dark`, `paper-light`, `midnight-jade`, `warm-parchment`, `tokyo-night`, `catppuccin-mocha`, `dracula`, `nord`, `solarized-dark`, `gruvbox-dark`), declarative `.skin.xun` parser/serializer (`core/skin.xu`), named scene profiles, and lossless `config.xun` round-trip serialization.
2. `i18n/`: Built-in `en-US`, `zh-CN`, and `ja-JP` localization catalog.
3. `platform/`: Hosted desktop window (`#window`), Metal GPU swapchain presenter (`#gpu`) with software dirty-row fallback, PNG headless export (`#image/png`), hosted filesystem & `#os/exec` runner, and self-contained XUOS Ring-3 `XuRing` + `XuDisplayD` ChaCha20-Poly1305 AEAD input + VMO zero-copy framebuffer backend.
4. `text/`: Line-indexed Piece Table (`orig_buf` + `add_buf` + piece list with sequential insert coalescing and automatic compaction), coalescing Undo/Redo `EditHistory`, and multi-cursor `TextDocument` with auto-close pairs, auto-indent, word motion, indent/dedent, line duplication/deletion/move, and comment toggling.
5. `syntax/`: **30-language syntax highlighting engine** (`Xu`, `XUN`, `C`, `C++`, `Rust`, `Go`, `Zig`, `Python`, `JavaScript`, `TypeScript`, `Java`, `Kotlin`, `C#`, `Swift`, `JSON/JSONC`, `YAML`, `TOML`, `Markdown` with **embedded fenced code-block highlighting**, `HTML/XML/SVG`, `CSS/SCSS/Less`, `SQL`, `Shell`, `Makefile/CMake`, `Lua`, `Ruby`, `PHP`, `Dockerfile`, `Diff/Patch`, `Assembly`, `GLSL/WGSL/Metal/HLSL`) with multi-line state tracking (`/* ... */`, `<!-- ... -->`, Python `"""..."""`/`'''...'''`, Lua `--[[...]]`, Go/JS/TS backtick strings), shebang detection, comment toggling, and cross-line bracket matching. Override syntax manually via Command Palette (`Language: ...`) or `--lang <name>`.
6. `search/`: Case-sensitive and whole-word in-buffer search, atomic undoable Replace All, and recursive workspace search.
7. `tools/`: Structural syntax analyzer with exact line/column diagnostics, brace-aware formatter (ignoring braces inside strings and comments), and `xu check` / `xu run` / `xu build` integration with compiler diagnostic parsing.
8. `render/`: `#ui/font` monospace + CJK + UI + `XuIcons` font stack, gutter (line numbers / relative numbers / diagnostic dots), indent guides, multi-cursor selection highlights, search & bracket highlights, diagnostic squiggles, optional code minimap, and scrollbar.
9. `editor/`: Embeddable `EditorPane` widget managing document state, block-comment cache, search state, scrolling, double/triple-click selection, keyboard shortcuts, and JSON diagnostics export.
10. `app/`: Multi-tab workbench with rounded anti-aliased chrome, unified vector + `XuIcons` toolbar, seamless sidebar-to-tabbar layout, horizontal split-pane editing, collapsible Output/Problems panel (click-to-jump), floating Find/Replace & Go-to-Line overlays, Quick Open (`Cmd+P`), Fuzzy Command Palette (`Cmd+Shift+P`), toast notifications, and a 2-tab docked Studio Drawer (**Skin Studio** + **Editor Settings**).

## Skin Customization (`.skin.xun`)

Forge ships with 10 built-in skins plus 3 example custom skins in [`skins/`](skins/) (`sakura-glass.skin.xun`, `cyber-amber.skin.xun`, `aurora-grid.skin.xun`). Click the active skin pill in the titlebar (or the palette toolbar icon) to open the **Skin Studio** (docked side-by-side by default, or toggle pin to float):

- **Presets**: Browse built-in and user-discovered skins via 2×4 miniature IDE preview cards, toggle **Lock Style** to mix-and-match palettes without overwriting your geometry/surface settings, rename/save/clone/delete custom skins, or open `.skin.xun` directly for live `Cmd+S` hot-reload
- **Palette**: Edit all **24 semantic color tokens** (`Chrome` / `Editor` / `Syntax`, 8 each) using dual **HSL** (true 360° rainbow Hue bar) / **RGB** sliders, `#RRGGBB` hex input, **32-step Undo/Redo**, 1-click **Harmonize**, and **Invert** (Dark ↔ Light)
- **Surface**: Switch backdrop styles (`Solid`, `Gradient`, `Dots`, `Grid`, or custom **PNG Wallpaper** via `#image/png`), tune continuous **Strength (`0–100%`)** and **Corner Radius (`0–14px`)** sliders, choose gutter (`Normal`, `Minimal`, `Accent`) & scrollbar (`Pill`, `Thin`, `Classic`, `Hidden`) styles, flip **Sidebar Left / Right**, toggle **Docked / Floating** Studio, and load custom `.ttf` fonts via `[typography]`

CLI helpers:

```bash
./build/forge --list-skins
./build/forge --skin skins/aurora-grid.skin.xun --sidebar-side right --chrome compact main.xu
./build/forge --generate-skin "#8B5CF6" --bg-style dots --bg-strength 55 main.xu
./build/forge --skin-studio --skin-tab palette main.xu
./build/forge --skin tokyo-night --export-skin my-skin.skin.xun
```

## Desktop App Installation & Launch

Install **Forge** as a native desktop app and launch directly from **Launchpad / Spotlight / `/Applications` / Finder "Open With"** (macOS), **double-click `forge.exe`** with zero console popup (Windows `WINDOWS_GUI`), or your desktop **Application Menu** (Linux):

- **macOS (recommended)**:
  ```bash
  brew install --cask xu-language/tap/forge
  ```
  Or download `Forge-*-macos-*.dmg` / `Forge-*-macos-*.pkg` (or `forge-*-macos-*-app.tar.gz`) from [GitHub Releases](https://github.com/xu-language/forge/releases/latest). To build & install locally: `make install-app` (installs `/Applications/Forge.app` with `Forge.icns` and file associations).
- **Windows (`x64` / `arm64`)**: Download `Forge-*-windows-*-setup.exe` (native Inno Setup installer with Start Menu shortcut, optional Desktop icon, `PATH`, Explorer *"Open with Forge"* context menu, `.xu`/`.xun` associations, and uninstaller), or use portable `forge-*-windows-*.zip` (includes `forge.exe` with `IMAGE_SUBSYSTEM_WINDOWS_GUI` plus `install-windows.ps1` / `uninstall-windows.ps1`).
- **Linux (`x64` / `arm64` / `riscv64` / `loongarch64`)**: Download `forge-*-linux-*.tar.gz`, extract, and run `./install-desktop.sh` to install `forge.svg` and `forge.desktop`.
- **XUOS (`x64` / `arm64`)**: Download `forge-*-xuos-*.tar.gz` (`.xex` + `manifest.xun`).

For full artifact tables and checksums, visit [forge.xulang.org/install/](https://forge.xulang.org/install/).

## Build & Verification

```bash
make build              # Build host binary: build/forge
make install-app        # Build & install /Applications/Forge.app on macOS
make test               # Run editor, workbench, and large-file perf suites
make bench              # Build & run native large-file efficiency benchmarks
make smoke              # Run headless smoke test & CLI --check / --fmt checks
make screenshot         # Export build/screenshot.png
make check              # Typecheck all 10 targets
make verify-standalone  # Isolated /tmp zero-coupling 10-target check
make xuos-x64 xuos-arm64
python3 scripts/check_layering.py
python3 scripts/check_version.py
```

## Contributing & License

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

MIT License — see [LICENSE](LICENSE). Bundled fonts in `assets/` are licensed under SIL OFL 1.1 / Apache 2.0 (see [assets/FONT_LICENSE.txt](assets/FONT_LICENSE.txt)).
