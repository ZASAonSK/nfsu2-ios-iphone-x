#!/usr/bin/env python3
"""Fakesign an iOS .app for TrollStore and package it as an IPA.

The Xbox memory layout maps one flat 4 GB guest window. On 3 GB iPhones the
default process address space (about 3.375 GiB, split by the 4 GB shared
region) cannot hold that reservation, so xbox_MemoryLayoutInit fails and the
guest later faults at 0x8001003C. TrollStore can grant the
`extended-virtual-addressing` entitlement, which lifts the VA limit; this
script embeds it (plus `increased-memory-limit`) in an ad-hoc signature that
TrollStore reads and preserves when it re-signs the app on installation.

Requires ldid (https://github.com/ProcursusTeam/ldid/releases). Put ldid.exe
next to this script, on PATH, or point at it with --ldid / LDID.

A local Ninja/Xcross build copies Assets.xcassets but does not run Xcode's
actool, so the app has no Assets.car and iOS shows no home-screen icon. When
Assets.car is missing, the script adds the loose 60pt/76pt icons from
ios/icons and the matching CFBundleIcons Info.plist entries.
"""
import argparse
import hashlib
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ENTITLEMENTS = ROOT / "ios" / "entitlements-trollstore.plist"
ICON_DIR = ROOT / "ios" / "icons"
LOOSE_ICONS = (
    "AppIcon60x60@2x.png",
    "AppIcon60x60@3x.png",
    "AppIcon76x76@2x~ipad.png",
)
REQUIRED_ENTITLEMENTS = (
    "com.apple.developer.kernel.extended-virtual-addressing",
    "com.apple.developer.kernel.increased-memory-limit",
)


def add_local_icons(staged, info):
    """Give a non-actool local build the loose icons iOS can still read."""
    if (staged / "Assets.car").is_file():
        return
    for name in LOOSE_ICONS:
        src = ICON_DIR / name
        if not src.is_file():
            sys.exit(f"missing local icon: {src}")
        shutil.copy2(src, staged / name)
    info["CFBundleIcons"] = {
        "CFBundlePrimaryIcon": {
            "CFBundleIconFiles": ["AppIcon60x60"],
        },
    }
    info["CFBundleIcons~ipad"] = {
        "CFBundlePrimaryIcon": {
            "CFBundleIconFiles": ["AppIcon60x60", "AppIcon76x76"],
        },
    }


def find_ldid(explicit):
    candidates = []
    if explicit:
        candidates.append(Path(explicit))
    env = os.environ.get("LDID")
    if env:
        candidates.append(Path(env))
    for name in ("ldid", "ldid.exe"):
        found = shutil.which(name)
        if found:
            candidates.append(Path(found))
    here = Path(__file__).resolve().parent
    candidates += [here / "ldid.exe", here / "ldid", here / "bin" / "ldid.exe", here / "bin" / "ldid"]
    for c in candidates:
        if c.is_file():
            return c.resolve()
    sys.exit("ldid not found. Download ldid_w64_x86_64.exe from "
             "https://github.com/ProcursusTeam/ldid/releases and save it as "
             "tools/ldid.exe, or pass --ldid <path>.")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("app", type=Path, help="built iPhoneOS .app bundle")
    ap.add_argument("output", type=Path, nargs="?", default=ROOT / "NFSU2-TrollStore.ipa")
    ap.add_argument("--entitlements", type=Path, default=DEFAULT_ENTITLEMENTS)
    ap.add_argument("--ldid", help="path to ldid executable")
    args = ap.parse_args()

    app = args.app.resolve()
    if not app.is_dir() or not (app / "Info.plist").is_file():
        sys.exit(f"not an .app bundle: {app}")
    entitlements = args.entitlements.resolve()
    if not entitlements.is_file():
        sys.exit(f"missing entitlements file: {entitlements}")
    ldid = find_ldid(args.ldid)

    with (app / "Info.plist").open("rb") as f:
        info = plistlib.load(f)
    exe_name = info.get("CFBundleExecutable")
    if not exe_name or not (app / exe_name).is_file():
        sys.exit(f"missing executable {exe_name!r} in {app}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="nfsu2-trollstore-") as scratch:
        payload = Path(scratch) / "Payload"
        staged = payload / app.name
        shutil.copytree(app, staged)
        for junk in list(staged.rglob("_CodeSignature")):
            if junk.is_dir():
                shutil.rmtree(junk)
        for junk in ("embedded.mobileprovision", ".DS_Store"):
            for p in list(staged.rglob(junk)):
                p.unlink()

        if not (staged / "Assets.car").is_file():
            add_local_icons(staged, info)
            with (staged / "Info.plist").open("wb") as f:
                plistlib.dump(info, f, fmt=plistlib.FMT_XML, sort_keys=False)

        exe_path = staged / exe_name
        # ldid's Windows build mishandles an absolute input path (it prefixes
        # the path with ".ldid." in the wrong directory), so invoke it with
        # just the file name and cwd set to the app directory.
        subprocess.run([str(ldid), f"-S{entitlements}", exe_name],
                       cwd=staged, check=True)
        embedded = subprocess.run([str(ldid), "-e", exe_name],
                                  cwd=staged, check=True,
                                  stdout=subprocess.PIPE, text=True).stdout
        for key in REQUIRED_ENTITLEMENTS:
            if key not in embedded:
                sys.exit(f"entitlement {key} was not embedded in {exe_name}")

        files = sorted(p for p in payload.rglob("*") if p.is_file())
        with zipfile.ZipFile(args.output, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for p in files:
                rel = p.relative_to(Path(scratch))
                zi = zipfile.ZipInfo.from_file(p, str(rel).replace(os.sep, "/"))
                zi.create_system = 3  # Unix, so iOS extraction keeps the mode
                mode = 0o755 if p == exe_path else 0o644
                zi.external_attr = (0o100000 | mode) << 16
                zi.compress_type = zipfile.ZIP_DEFLATED
                with p.open("rb") as src, z.open(zi, "w") as dst:
                    shutil.copyfileobj(src, dst)
        with zipfile.ZipFile(args.output) as z:
            assert z.testzip() is None

    digest = hashlib.sha256(args.output.read_bytes()).hexdigest()
    print(f"TrollStore IPA: {args.output} ({args.output.stat().st_size:,} bytes)")
    print(f"SHA-256: {digest}")


if __name__ == "__main__":
    main()
