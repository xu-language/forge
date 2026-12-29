# Forge (天工)

[![CI](https://github.com/xu-language/forge/actions/workflows/ci.yml/badge.svg)](https://github.com/xu-language/forge/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/xu-language/forge)](https://github.com/xu-language/forge/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)
[![Website](https://img.shields.io/badge/website-forge.xulang.org-FB923C)](https://forge.xulang.org/zh/)

[English](README.md) | 简体中文 | [官方网站](https://forge.xulang.org/zh/) | [下载发行版](https://github.com/xu-language/forge/releases/latest)

**Forge**（`org.xulang.forge`，中文名 **天工**）是从 XUOS 独立出来的纯 Xu 跨平台代码与文本编辑器，具备零外部仓库耦合、Piece Table 编辑引擎、多语言语法高亮和原生 GPU/帧缓冲工作台，隶属 [Xu 生态系统](https://xulang.org/zh/ecosystem/)。

> 学术论文、协议与技术标准致谢：见 [REFERENCES.md](REFERENCES.md)。

## 分层架构

Forge 严格遵循 10 包无环依赖 DAG（每个 `.xu` 文件 `< 800` 行，零 `#xuos/*` 与 `../xuos` 耦合）：

1. `core/`：基础原语、`u8x16` SIMD 字节扫描、UTF-8 / UAX #11 东亚宽度 / UAX #29 字素感知视觉列换算、10 套内置精致皮肤（`obsidian-dark`、`paper-light`、`midnight-jade`、`warm-parchment`、`tokyo-night`、`catppuccin-mocha`、`dracula`、`nord`、`solarized-dark`、`gruvbox-dark`）、声明式 `.skin.xun` 自定义皮肤解析与序列化（`core/skin.xu`）、场景预设与 `config.xun` 无损往返解析序列化。
2. `i18n/`：内置 `en-US`、`zh-CN`、`ja-JP` 三语界面字典。
3. `platform/`：宿主原生窗口（`#window`）、Metal GPU 呈现器（`#gpu`，带软件回退）、PNG 无头导出（`#image/png`）、宿主文件系统与 `#os/exec` 工具执行，以及完全自包含的 XUOS Ring-3 `XuRing` + `XuDisplayD` ChaCha20-Poly1305 AEAD 输入 + VMO 零拷贝帧缓冲后端。
4. `text/`：按行计数的 Piece Table（`orig_buf` + `add_buf` + 连续追加合并与自动压缩）、可合并撤销/重做历史（`EditHistory`）与多光标 `TextDocument`（括号/引号自动闭合、自动缩进、按词移动、缩进/反缩进、复制/删除/移动行与行注释切换）。
5. `syntax/`：**30 种语言语法高亮引擎**（`Xu`、`XUN`、`C`、`C++`、`Rust`、`Go`、`Zig`、`Python`、`JavaScript`、`TypeScript`、`Java`、`Kotlin`、`C#`、`Swift`、`JSON/JSONC`、`YAML`、`TOML`、`Markdown`（含**围栏代码块内嵌高亮**）、`HTML/XML/SVG`、`CSS/SCSS/Less`、`SQL`、`Shell`、`Makefile/CMake`、`Lua`、`Ruby`、`PHP`、`Dockerfile`、`Diff/Patch`、`Assembly`、`GLSL/WGSL/Metal/HLSL`），支持跨行状态追踪（`/* ... */`、`<!-- ... -->`、Python `"""..."""`/`'''...'''`、Lua `--[[...]]`、Go/JS/TS 反引号多行字符串）、Shebang 自动识别、行注释切换及跨行括号匹配，并可通过命令面板（`Language: ...`）或 `--lang <name>` 手动切换。
6. `search/`：区分大小写/全词匹配的文档查找、原子可撤销的全部替换与工作区递归搜索。
7. `tools/`：带精确行列号的静态结构分析器、跳过字符串与注释的花括号感知格式化器，以及 `xu check` / `xu run` / `xu build` 编译器诊断解析与运行集成。
8. `render/`：基于 `#ui/font` 的等宽 + 中日韩 CJK + UI + `XuIcons` 字体栈，渲染行号/相对行号/诊断圆点、缩进参考线、多光标选区、查找与括号匹配高亮、波浪下划线、可选代码缩略图（Minimap）及滚动条。
9. `editor/`：可嵌入的 `EditorPane` 组件，管理文档、块注释缓存、搜索状态、滚动、双击选词/三击选行、快捷键和 JSON 诊断导出。
10. `app/`：抗锯齿圆角与柔和阴影精修的多标签页工作台、统一矢量 + `XuIcons` 工具栏、侧边栏与标签栏无缝布局、左右分屏编辑、可折叠输出/问题面板（点击跳转）、浮动查找替换与跳转行、快速打开（`Cmd+P`）、模糊命令面板（`Cmd+Shift+P`）、通知横幅，以及双页签 **皮肤工坊 / 编辑器设置** 抽屉。

## 皮肤自定义（`.skin.xun`）

Forge 内置 10 套主题皮肤，并在 [`skins/`](skins/) 目录附带 3 套自定义示例皮肤（`sakura-glass.skin.xun`、`cyber-amber.skin.xun`、`aurora-grid.skin.xun`）。点击标题栏右侧的当前皮肤胶囊或调色板图标即可打开 **皮肤工坊（Skin Studio）**（默认侧边停靠并排实时预览，可点击图钉切换浮层）：

- **预设（Presets）**：2×4 微缩 IDE 预览卡片浏览内置与自定义皮肤，支持 **锁定形态（Lock Style）** 混搭配色与几何质感，并支持自定义命名保存、克隆、删除及打开 `.skin.xun` 源码 `Cmd+S` 热重载
- **调色（Palette）**：全部 **24 个语义色槽**（界面 / 编辑 / 语法各 8 个）自由编辑，支持 **HSL（360° 彩虹色相条）/ RGB** 双模式切换、`#RRGGBB` 输入、**32 步撤销/重做**、**一键配色（Harmonize）** 与 **深浅反转（Invert）**
- **材质（Surface）**：支持 5 种背景质感（`Solid` / `Gradient` / `Dots` / `Grid` / 自定义 **PNG 壁纸**）、连续可调的 **背景强度（0–100%）** 与 **圆角半径（0–14px）** 滑条、行号栏风格（`Normal` / `Minimal` / `Accent`）、滚动条形态（`Pill` / `Thin` / `Classic` / `Hidden`）、侧边栏 **左/右切换**、工坊 **停靠/浮层** 以及 `[typography]` 自定义 `.ttf` 字体

命令行选项：

```bash
./build/forge --list-skins
./build/forge --skin skins/aurora-grid.skin.xun --sidebar-side right --chrome compact main.xu
./build/forge --generate-skin "#8B5CF6" --bg-style dots --bg-strength 55 main.xu
./build/forge --skin-studio --skin-tab palette main.xu
./build/forge --skin tokyo-night --export-skin my-skin.skin.xun
```

## 桌面应用安装与启动

将 **Forge（天工）** 作为原生桌面应用安装，可直接从 **启动台 / 聚焦搜索 / `/Applications` / 访达右键「打开方式」**（macOS）、**双击无黑框 `forge.exe`**（Windows `WINDOWS_GUI`）或 **系统应用菜单**（Linux）启动：

- **macOS（推荐）**：
  ```bash
  brew install --cask xu-language/tap/forge
  ```
  或前往 [GitHub Releases](https://github.com/xu-language/forge/releases/latest) 下载 `Forge-*-macos-*.dmg` / `Forge-*-macos-*.pkg`（或 `forge-*-macos-*-app.tar.gz`）。源码本地直装：`make install-app`（安装带 `Forge.icns` 图标与文件关联的 `/Applications/Forge.app`）。
- **Windows（`x64` / `arm64`）**：下载原生安装向导 `Forge-*-windows-*-setup.exe`（基于 Inno Setup 6，含开始菜单/桌面图标、可选加入 `PATH`、资源管理器右键「Open with Forge」、`.xu`/`.xun` 关联与卸载程序），或下载便携版 `forge-*-windows-*.zip`（无黑框 `WINDOWS_GUI` 子系统 `forge.exe`，附带 `install-windows.ps1` / `uninstall-windows.ps1`）。
- **Linux（`x64` / `arm64` / `riscv64` / `loongarch64`）**：下载 `forge-*-linux-*.tar.gz` 解压后执行 `./install-desktop.sh` 注册 `forge.svg` 图标与 `forge.desktop`。
- **XUOS（`x64` / `arm64`）**：下载 `forge-*-xuos-*.tar.gz`（`.xex` + `manifest.xun`）。

完整产物与校验说明请访问 [forge.xulang.org/zh/install/](https://forge.xulang.org/zh/install/)。

## 构建与验证

```bash
make build              # 构建宿主程序 build/forge
make install-app        # 构建并安装 /Applications/Forge.app（macOS）
make test               # 运行编辑引擎、工作台与大文件性能回归测试
make bench              # 构建并运行原生大文件效率基准测试
make smoke              # 运行无头自检与 CLI --check / --fmt 检查
make screenshot         # 导出 build/screenshot.png
make check              # 执行全部 10 目标跨平台类型检查
make verify-standalone  # 在 /tmp 隔离目录验证零耦合 10 目标检查
make xuos-x64 xuos-arm64
python3 scripts/check_layering.py
python3 scripts/check_version.py
```

## 参与贡献与开源许可

欢迎提交 Issue 与 Pull Request，详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

代码采用 MIT 许可证发布（见 [LICENSE](LICENSE)）。`assets/` 内置字体遵循 SIL OFL 1.1 / Apache 2.0 协议（详见 [assets/FONT_LICENSE.txt](assets/FONT_LICENSE.txt)）。
