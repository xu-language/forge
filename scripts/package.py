#!/usr/bin/env python3
"""Package Forge binaries, assets, skins, and platform bundles cleanly."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]

TARGET_BINS = {
    "macos-arm64": ("forge", "build/forge-macos-arm64"),
    "macos-x64": ("forge", "build/forge-macos-x64"),
    "linux-x64": ("forge", "build/forge-linux-x64"),
    "linux-arm64": ("forge", "build/forge-linux-arm64"),
    "linux-riscv64": ("forge", "build/forge-linux-riscv64"),
    "linux-loongarch64": ("forge", "build/forge-linux-loongarch64"),
    "windows-x64": ("forge.exe", "build/forge-windows-x64.exe"),
    "windows-arm64": ("forge.exe", "build/forge-windows-arm64.exe"),
    "xuos-x64": ("forge.xex", "build/forge.xex"),
    "xuos-arm64": ("forge-arm64.xex", "build/forge-arm64.xex"),
}

TARGET_LABELS = {
    "macos-arm64": "macOS Apple Silicon (arm64)",
    "macos-x64": "macOS Intel (x86_64)",
    "linux-x64": "Linux x86_64",
    "linux-arm64": "Linux AArch64 (arm64)",
    "linux-riscv64": "Linux RISC-V 64 (riscv64)",
    "linux-loongarch64": "Linux LoongArch64 (loongarch64)",
    "windows-x64": "Windows x86_64",
    "windows-arm64": "Windows ARM64",
    "xuos-x64": "XUOS x86_64 (.xex)",
    "xuos-arm64": "XUOS AArch64 (.xex)",
}


def host_target() -> str:
    sys_map = {"Darwin": "macos", "Linux": "linux", "Windows": "windows"}
    arch_map = {"arm64": "arm64", "ARM64": "arm64", "aarch64": "arm64", "x86_64": "x64", "AMD64": "x64"}
    s = sys_map.get(platform.system())
    a = arch_map.get(platform.machine())
    if not s or not a:
        raise SystemExit(f"Unsupported host: {platform.system()} {platform.machine()}")
    return f"{s}-{a}"


def read_forge_version() -> str:
    text = (ROOT / "xu.xun").read_text(encoding="utf-8")
    m = re.search(r"^version:\s*!ver\s+([^\s]+)$", text, re.MULTILINE)
    if not m:
        raise SystemExit("Unable to read `version: !ver ...` from xu.xun")
    return m.group(1)


def read_xu_version() -> str:
    text = (ROOT / "xu.xun").read_text(encoding="utf-8")
    m = re.search(r"^xu:\s*!ver\s+([^\s]+)$", text, re.MULTILINE)
    if not m:
        raise SystemExit("Unable to read `xu: !ver ...` from xu.xun")
    return m.group(1)


def find_xu_compiler() -> str:
    env_xu = os.environ.get("XU")
    if env_xu and Path(env_xu).is_file():
        return env_xu
    local_xu = ROOT.parent / "xu" / "bin" / ("xu.exe" if platform.system() == "Windows" else "xu")
    if local_xu.is_file():
        return str(local_xu)
    which_xu = shutil.which("xu")
    if which_xu:
        return which_xu
    raise SystemExit("Xu compiler not found; set XU or add xu to PATH")


def ensure_binary(target: str, explicit_bin: Path | None) -> Path:
    if explicit_bin is not None:
        if not explicit_bin.is_file():
            raise SystemExit(f"Specified binary does not exist: {explicit_bin}")
        return explicit_bin
    _, rel_out = TARGET_BINS[target]
    out_path = ROOT / rel_out
    host_bin = ROOT / "build" / ("forge.exe" if target.startswith("windows-") else "forge")
    if target == host_target() and host_bin.is_file():
        return host_bin
    out_path.parent.mkdir(parents=True, exist_ok=True)
    xu_bin = find_xu_compiler()
    env = os.environ.copy()
    local_xu_root = ROOT.parent / "xu"
    if local_xu_root.is_dir() and "XU_ROOT" not in env:
        env["XU_ROOT"] = str(local_xu_root)
        env["XU_STDLIB_ROOT"] = str(local_xu_root / "src")
        env["XUPATH"] = str(local_xu_root / "src")
    subprocess.run([xu_bin, "build", f"--target={target}", ".", "-o", str(out_path)], cwd=ROOT, env=env, check=True)
    return out_path


def copy_assets(dest_assets: Path) -> None:
    if dest_assets.exists():
        shutil.rmtree(dest_assets)
    dest_assets.mkdir(parents=True, exist_ok=True)
    src_assets = ROOT / "assets"
    for item in ("font.ttf", "mono.ttf", "cjk.ttf", "icons.ttf", "gbk_u16.bin", "FONT_LICENSE.txt"):
        p = src_assets / item
        if p.is_file():
            shutil.copy2(p, dest_assets / item)


def copy_skins(dest_skins: Path) -> None:
    if dest_skins.exists():
        shutil.rmtree(dest_skins)
    src_skins = ROOT / "skins"
    if not src_skins.is_dir():
        return
    dest_skins.mkdir(parents=True, exist_ok=True)
    for p in sorted(src_skins.glob("*.skin.xun")):
        if p.is_file():
            shutil.copy2(p, dest_skins / p.name)


def archive_name_for_target(version: str, target: str) -> str:
    ext = "zip" if target.startswith("windows-") else "tar.gz"
    return f"forge-{version}-{target}.{ext}"


def macos_app_archive_name(version: str, target: str) -> str:
    return f"forge-{version}-{target}-app.tar.gz"


def macos_dmg_name(version: str, target: str) -> str:
    return f"Forge-{version}-{target}.dmg"


def macos_pkg_name(version: str, target: str) -> str:
    return f"Forge-{version}-{target}.pkg"


ICNS_PNG_TYPES = (
    (16, b"icp4"),
    (32, b"icp5"),
    (64, b"icp6"),
    (128, b"ic07"),
    (256, b"ic08"),
    (512, b"ic09"),
    (1024, b"ic10"),
)


def build_icns_from_svg(svg_path: Path, icns_out: Path) -> bool:
    """Render an SVG mark to a valid Apple .icns bundle (PNG chunks)."""
    if not svg_path.is_file():
        return False
    rsvg = shutil.which("rsvg-convert")
    if not rsvg:
        return False
    chunks = bytearray()
    with tempfile.TemporaryDirectory(prefix="xu-icns-") as tmp:
        for size, ostype in ICNS_PNG_TYPES:
            png_path = Path(tmp) / f"icon_{size}.png"
            subprocess.run(
                [rsvg, "-w", str(size), "-h", str(size), str(svg_path), "-o", str(png_path)],
                check=True,
            )
            data = png_path.read_bytes()
            chunks += ostype + struct.pack(">I", 8 + len(data)) + data
    icns_out.write_bytes(b"icns" + struct.pack(">I", 8 + len(chunks)) + bytes(chunks))
    return True


def set_pe_gui_subsystem(exe_path: Path) -> None:
    """Switch a PE32/PE32+ GUI executable from WINDOWS_CUI (3) to WINDOWS_GUI (2)."""
    buf = bytearray(exe_path.read_bytes())
    if len(buf) < 0x40 or buf[:2] != b"MZ":
        raise SystemExit(f"Not a valid PE/MZ executable: {exe_path}")
    pe_off = int.from_bytes(buf[0x3C:0x40], "little")
    if pe_off + 24 + 70 > len(buf) or buf[pe_off:pe_off + 4] != b"PE\x00\x00":
        raise SystemExit(f"Invalid PE header in {exe_path}")
    opt_off = pe_off + 24
    magic = int.from_bytes(buf[opt_off:opt_off + 2], "little")
    if magic not in (0x10B, 0x20B):
        raise SystemExit(f"Unsupported PE optional header magic {hex(magic)} in {exe_path}")
    buf[opt_off + 64:opt_off + 68] = b"\x00\x00\x00\x00"
    buf[opt_off + 68:opt_off + 70] = (2).to_bytes(2, "little")
    exe_path.write_bytes(bytes(buf))


def file_sha256(artifact: Path) -> str:
    h = hashlib.sha256()
    with artifact.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def write_sha256_entry(sums_file: Path, artifact: Path) -> None:
    digest = file_sha256(artifact)
    entries: dict[str, str] = {}
    if sums_file.is_file():
        for line in sums_file.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split(None, 1)
            if len(parts) == 2:
                entries[parts[1].lstrip("*")] = parts[0]
    entries[artifact.name] = digest
    lines = [f"{entries[k]}  {k}" for k in sorted(entries)]
    sums_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_macos_app(
    out_dir: Path,
    target: str,
    version: str,
    bin_path: Path,
    make_archive: bool,
    keep_app_path: Path | None = None,
) -> Path:
    app_dir = out_dir / "Forge.app"
    if app_dir.exists():
        shutil.rmtree(app_dir)
    contents = app_dir / "Contents"
    macos_dir = contents / "MacOS"
    res_dir = contents / "Resources"
    macos_dir.mkdir(parents=True, exist_ok=True)
    res_dir.mkdir(parents=True, exist_ok=True)

    dst_bin = macos_dir / "forge"
    shutil.copy2(bin_path, dst_bin)
    dst_bin.chmod(0o755)
    copy_assets(res_dir / "assets")
    copy_skins(res_dir / "skins")
    cfg_src = ROOT / "config.xun"
    if cfg_src.is_file():
        shutil.copy2(cfg_src, res_dir / "config.xun")

    icon_entry = ""
    if build_icns_from_svg(ROOT / "site" / "assets" / "forge_mark.svg", res_dir / "Forge.icns"):
        icon_entry = "    <key>CFBundleIconFile</key>\n    <string>Forge</string>\n"

    plist = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleDevelopmentRegion</key>
    <string>en</string>
    <key>CFBundleDisplayName</key>
    <string>Forge</string>
    <key>CFBundleExecutable</key>
    <string>forge</string>
{icon_entry}    <key>CFBundleIdentifier</key>
    <string>org.xulang.forge</string>
    <key>CFBundleInfoDictionaryVersion</key>
    <string>6.0</string>
    <key>CFBundleName</key>
    <string>Forge</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>{version}</string>
    <key>CFBundleVersion</key>
    <string>{version}</string>
    <key>LSMinimumSystemVersion</key>
    <string>12.0</string>
    <key>NSHighResolutionCapable</key>
    <true/>
    <key>CFBundleDocumentTypes</key>
    <array>
        <dict>
            <key>CFBundleTypeName</key>
            <string>Source Code &amp; Plain Text</string>
            <key>CFBundleTypeRole</key>
            <string>Editor</string>
            <key>LSHandlerRank</key>
            <string>Alternate</string>
            <key>LSItemContentTypes</key>
            <array>
                <string>public.source-code</string>
                <string>public.plain-text</string>
                <string>public.text</string>
            </array>
            <key>CFBundleTypeExtensions</key>
            <array>
                <string>xu</string>
                <string>xun</string>
                <string>txt</string>
                <string>md</string>
                <string>c</string>
                <string>h</string>
                <string>cpp</string>
                <string>rs</string>
                <string>go</string>
                <string>py</string>
                <string>js</string>
                <string>ts</string>
                <string>json</string>
                <string>yaml</string>
                <string>toml</string>
                <string>sh</string>
            </array>
        </dict>
    </array>
</dict>
</plist>
"""
    (contents / "Info.plist").write_text(plist, encoding="utf-8")
    if platform.system() == "Darwin" and shutil.which("codesign"):
        subprocess.run(["codesign", "--force", "--sign", "-", "--deep", str(app_dir)], check=True)
    print(f"PASS: Built macOS app bundle at {app_dir}")

    if keep_app_path is not None:
        if keep_app_path.exists():
            shutil.rmtree(keep_app_path)
        keep_app_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(app_dir, keep_app_path, symlinks=True)
        print(f"PASS: Saved local app bundle at {keep_app_path}")

    sums_file = out_dir / "SHA256SUMS.txt"
    if make_archive:
        arch = out_dir / macos_app_archive_name(version, target)
        with tarfile.open(arch, "w:gz") as tf:
            tf.add(app_dir, arcname=app_dir.name)
        write_sha256_entry(sums_file, arch)
        print(f"PASS: Created app bundle archive {arch} (checksum recorded in {sums_file})")

    if platform.system() == "Darwin" and shutil.which("hdiutil"):
        with tempfile.TemporaryDirectory(prefix="forge-dmg-stage-") as tmp:
            dmg_stage = Path(tmp) / "dmg"
            dmg_stage.mkdir(parents=True, exist_ok=True)
            shutil.copytree(app_dir, dmg_stage / "Forge.app", symlinks=True)
            (dmg_stage / "Applications").symlink_to("/Applications")
            dmg_out = out_dir / macos_dmg_name(version, target)
            if dmg_out.exists():
                dmg_out.unlink()
            subprocess.run(
                [
                    "hdiutil", "create",
                    "-volname", "Forge",
                    "-srcfolder", str(dmg_stage),
                    "-ov", "-format", "UDZO",
                    str(dmg_out),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            if make_archive:
                write_sha256_entry(sums_file, dmg_out)
            print(f"PASS: Created macOS disk image {dmg_out.name}")

    if platform.system() == "Darwin" and shutil.which("pkgbuild"):
        pkg_out = out_dir / macos_pkg_name(version, target)
        if pkg_out.exists():
            pkg_out.unlink()
        subprocess.run(
            [
                "pkgbuild",
                "--component", str(app_dir),
                "--install-location", "/Applications",
                "--identifier", "org.xulang.forge",
                "--version", version,
                str(pkg_out),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        if make_archive:
            write_sha256_entry(sums_file, pkg_out)
        print(f"PASS: Created macOS installer package {pkg_out.name}")
    return app_dir


def build_portable_dist(out_dir: Path, target: str, version: str, bin_path: Path, make_archive: bool) -> Path:
    bin_name, _ = TARGET_BINS[target]
    stage = out_dir / f"forge-{version}-{target}"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True, exist_ok=True)

    dst_bin = stage / bin_name
    shutil.copy2(bin_path, dst_bin)
    if target.startswith("windows-"):
        set_pe_gui_subsystem(dst_bin)
    else:
        dst_bin.chmod(0o755)

    copy_assets(stage / "assets")
    copy_skins(stage / "skins")
    for doc in ("config.xun", "LICENSE", "README.md", "README.zh-CN.md", "REFERENCES.md"):
        p = ROOT / doc
        if p.is_file():
            shutil.copy2(p, stage / doc)
    if target.startswith("xuos-"):
        shutil.copy2(ROOT / "manifest.xun", stage / "manifest.xun")
    if target.startswith("linux-"):
        icon_src = ROOT / "site" / "assets" / "forge_mark.svg"
        if icon_src.is_file():
            shutil.copy2(icon_src, stage / "forge.svg")
        desktop = (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Forge\n"
            "GenericName=Code Editor\n"
            "Comment=Standalone Pure-Xu Code & Text Editor\n"
            "Exec=forge %F\n"
            "Icon=forge\n"
            "Terminal=false\n"
            "Categories=Development;TextEditor;Utility;\n"
        )
        (stage / "forge.desktop").write_text(desktop, encoding="utf-8")
        installer = """#!/bin/sh
set -eu
SRC_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
APP_DIR="$HOME/.local/opt/forge"
BIN_DIR="$HOME/.local/bin"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
APPS_DIR="$HOME/.local/share/applications"
mkdir -p "$APP_DIR" "$BIN_DIR" "$ICON_DIR" "$APPS_DIR"
rm -rf "$APP_DIR"/*
cp -R "$SRC_DIR"/* "$APP_DIR/"
ln -sf "$APP_DIR/forge" "$BIN_DIR/forge"
if [ -f "$APP_DIR/forge.svg" ]; then
  cp "$APP_DIR/forge.svg" "$ICON_DIR/forge.svg"
fi
sed "s|^Exec=.*|Exec=$APP_DIR/forge %F|" "$APP_DIR/forge.desktop" > "$APPS_DIR/forge.desktop"
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS_DIR" || true
echo "Installed Forge to $APP_DIR (launcher: $APPS_DIR/forge.desktop)"
"""
        inst_path = stage / "install-desktop.sh"
        inst_path.write_text(installer, encoding="utf-8")
        inst_path.chmod(0o755)

    print(f"PASS: Staged portable package at {stage}")
    if make_archive:
        sums_file = out_dir / "SHA256SUMS.txt"
        if target.startswith("windows-"):
            arch = out_dir / f"forge-{version}-{target}.zip"
            with zipfile.ZipFile(arch, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for p in sorted(stage.rglob("*")):
                    if p.is_file():
                        zf.write(p, p.relative_to(out_dir))
        else:
            arch = out_dir / f"forge-{version}-{target}.tar.gz"
            with tarfile.open(arch, "w:gz") as tf:
                tf.add(stage, arcname=stage.name)
        write_sha256_entry(sums_file, arch)
        print(f"PASS: Created archive {arch} (checksum recorded in {sums_file})")
    return stage


def assemble_release(
    staged_dir: Path,
    out_dir: Path,
    tag: str,
    commit: str,
    receipt_path: Path | None,
    custom_notes_path: Path | None,
    expected_targets: list[str],
) -> None:
    if not staged_dir.is_dir():
        raise SystemExit(f"Staged directory does not exist: {staged_dir}")
    version = read_forge_version()
    xu_ver = read_xu_version()
    for t in expected_targets:
        if t not in TARGET_BINS:
            raise SystemExit(f"Unknown target in --expected-targets: {t!r}")

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    discovered: dict[str, Path] = {}
    for p in sorted(staged_dir.rglob("*")):
        if not p.is_file() or p.is_symlink():
            continue
        if p.name.endswith((".tar.gz", ".zip", ".dmg", ".pkg")):
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", p.name):
                raise SystemExit(f"Unsafe archive name: {p.name!r}")
            if p.stat().st_size <= 0:
                raise SystemExit(f"Empty archive file: {p}")
            if p.name in discovered:
                raise SystemExit(f"Duplicate staged archive: {p.name}")
            discovered[p.name] = p

    expected_archives: list[tuple[str, str]] = []
    for t in expected_targets:
        expected_archives.append((TARGET_LABELS[t], archive_name_for_target(version, t)))
        if t.startswith("macos-"):
            expected_archives.append((f"{TARGET_LABELS[t]} App Bundle", macos_app_archive_name(version, t)))
            if macos_dmg_name(version, t) in discovered:
                expected_archives.append((f"{TARGET_LABELS[t]} Disk Image", macos_dmg_name(version, t)))
            if macos_pkg_name(version, t) in discovered:
                expected_archives.append((f"{TARGET_LABELS[t]} Installer Package", macos_pkg_name(version, t)))

    missing = [name for _, name in expected_archives if name not in discovered]
    if missing:
        raise SystemExit(f"Missing expected release archive(s): {', '.join(missing)}")

    archive_paths: list[Path] = []
    for name in sorted(discovered):
        dst = out_dir / name
        shutil.copy2(discovered[name], dst)
        archive_paths.append(dst)

    sums_file = out_dir / "SHA256SUMS.txt"
    sum_lines = [f"{file_sha256(p)}  {p.name}" for p in archive_paths]
    sums_file.write_text("\n".join(sum_lines) + "\n", encoding="utf-8")

    notes_lines = [
        f"# Forge {tag}",
        "",
        f"- **Forge version**: `{version}`",
        f"- **Pinned Xu SDK**: `v{xu_ver}`",
        f"- **License**: MIT",
        f"- **Source commit**: `{commit}`",
        f"- **Website**: https://forge.xulang.org",
        "",
    ]
    if custom_notes_path is not None and custom_notes_path.is_file():
        custom = custom_notes_path.read_text(encoding="utf-8").strip()
        if custom:
            notes_lines += ["## Highlights", "", custom, ""]

    notes_lines += [
        "## Platform & Architecture Artifacts",
        "",
        "| Platform / Architecture | Archive | SHA-256 |",
        "| --- | --- | --- |",
    ]
    for label, name in expected_archives:
        digest = file_sha256(out_dir / name)
        notes_lines.append(f"| {label} | `{name}` | `{digest}` |")

    notes_lines += [
        "",
        "## Checksum Verification",
        "",
        "```sh",
        "shasum -a 256 -c SHA256SUMS.txt   # macOS",
        "sha256sum -c SHA256SUMS.txt       # Linux",
        "```",
        "",
    ]
    notes_file = out_dir / "RELEASE_NOTES.md"
    notes_file.write_text("\n".join(notes_lines), encoding="utf-8")

    assets_meta: dict[str, dict[str, object]] = {}
    for p in sorted(out_dir.iterdir()):
        if p.name == "RELEASE_NOTES.md" or not p.is_file():
            continue
        assets_meta[p.name] = {"size": p.stat().st_size, "sha256": file_sha256(p)}

    if receipt_path is not None:
        receipt_path.parent.mkdir(parents=True, exist_ok=True)
        receipt = {
            "tag": tag,
            "version": version,
            "source_commit": commit,
            "assets": assets_meta,
        }
        receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(f"PASS: Assembled {len(archive_paths)} archive(s) and SHA256SUMS.txt in {out_dir}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default="host", help="Target name or 'host'")
    parser.add_argument("--bin", type=Path, default=None, help="Path to prebuilt binary")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "build" / "dist", help="Output distribution directory")
    parser.add_argument("--macos-app", action="store_true", help="Build Forge.app, .dmg, .pkg, and -app.tar.gz")
    parser.add_argument("--keep-app", type=Path, default=None, help="Optional local path to preserve Forge.app copy")
    parser.add_argument("--archive", action="store_true", help="Create .tar.gz/.zip archive and SHA256SUMS.txt")
    parser.add_argument("--assemble", action="store_true", help="Assemble staged release archives, SHA256SUMS.txt, notes, and receipt")
    parser.add_argument("--staged-dir", type=Path, default=None, help="Input directory containing staged release archives")
    parser.add_argument("--tag", default=None, help="Release tag (e.g. v0.1.0)")
    parser.add_argument("--commit", default="", help="Source commit SHA for release receipt")
    parser.add_argument("--receipt", type=Path, default=None, help="Output path for JSON validation receipt")
    parser.add_argument("--custom-notes", type=Path, default=None, help="Optional Markdown file with custom release highlights")
    parser.add_argument("--expected-targets", nargs="+", default=None, help="Target list to verify during --assemble")
    args = parser.parse_args()

    if args.assemble:
        if args.staged_dir is None:
            raise SystemExit("--assemble requires --staged-dir")
        version = read_forge_version()
        tag = args.tag or f"v{version}"
        expected: list[str] = []
        if args.expected_targets:
            for item in args.expected_targets:
                for tok in item.split(","):
                    tok = tok.strip()
                    if tok:
                        expected.append(tok)
        else:
            expected = list(TARGET_BINS.keys())
        assemble_release(
            staged_dir=args.staged_dir.resolve(),
            out_dir=args.out_dir.resolve(),
            tag=tag,
            commit=args.commit.strip(),
            receipt_path=args.receipt.resolve() if args.receipt else None,
            custom_notes_path=args.custom_notes.resolve() if args.custom_notes else None,
            expected_targets=expected,
        )
        return 0

    target = host_target() if args.target == "host" else args.target
    if target not in TARGET_BINS:
        raise SystemExit(f"Unknown target {target!r}; choose from {', '.join(sorted(TARGET_BINS))}")

    version = read_forge_version()
    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    bin_path = ensure_binary(target, args.bin.resolve() if args.bin else None)

    build_portable_dist(out_dir, target, version, bin_path, args.archive)
    if args.macos_app:
        if not target.startswith("macos-"):
            raise SystemExit("--macos-app requires a macos-* target")
        build_macos_app(out_dir, target, version, bin_path, args.archive, args.keep_app.resolve() if args.keep_app else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
