# Changelog

## 0.4 — 2026-12-27

### iPhone X and TrollStore support

- Add `tools/package_trollstore_ipa.py` and `ios/entitlements-trollstore.plist` to fakesign the app with `com.apple.developer.kernel.extended-virtual-addressing` and `com.apple.developer.kernel.increased-memory-limit`, fixing the 4 GB guest span reservation failure on 3 GB iPhones such as the iPhone X (iOS 16).
- Report a clear Apple-specific memory-layout error when the 4 GB guest span cannot be reserved, instead of falling back to a bad base and faulting at guest `0x8001003C`; add diagnostics for failed `vm_map` and `mach_vm_map` mappings.
- When a local Ninja/Xcross build lacks Xcode's `Assets.car`, the TrollStore packager adds loose icons from `ios/icons/` and the matching `CFBundleIcons` / `CFBundleIcons~ipad` entries to `Info.plist` so the home-screen icon appears.
- Add Windows-hosted LLVM/lld iOS cross-compilation support through `cmake/ios-windows-toolchain.cmake` and automatic linking of the xcross iOS compiler-rt runtime.

### Diagnostics and display

- Add the optional in-game FPS overlay (`NFSU2_FPS_OVERLAY=1`): a non-interactive, safe-area-aware label at the bottom centre that samples presented frames from both the Metal and MoltenVK renderers twice per second.
- Set the default bundle identifier to `com.zasaonsk.nfsu2` (build 5), remove the private CI workflow and temporary VM diagnostic patcher; the mapping diagnostics are now permanent in the source tree.
- Change the iOS default render scale to 1× (`RECOMP_GL_SCALE=1`, native internal resolution) for better performance on iPhone X-class hardware; the environment override still accepts 0.5–4.
- Keep existing frame pacing (`NFSU2_FPS_LIMIT`), touch controls, controllers, music and region profiles unchanged.

### Validation

- Booted and rendered on an iPhone X (iOS 16, 3 GB RAM) via TrollStore with the extended virtual addressing and increased memory limit entitlements.
- Rebuilt and verified the 0.4 TrollStore IPA contains the embedded entitlements and loose app icons.

## 0.3 — 2026-10-15

### Mobile experience

- Fullscreen landscape play with optional aspect-fit presentation.
- Uncapped presentation by default; optional FPS ceiling through `NFSU2_FPS_LIMIT`.
- 4× internal width and height by default on iOS; adjustable render scale.
- Racing-style touch controls and a separate simple menu layout. Both layouts support independent positioning, size, opacity, visibility and button mappings, with Save, Cancel and Reset.
- Automatic PAL Menu/Drive switching, including pause/options/frontend detection. A manual toggle remains available.
- Physical controllers take over from the touch pad; disconnecting restores neutral touch input.
- MP3 import from Files, persistent playlist, playback switch, volume and Next Track. Lower the original soundtrack's Music volume in-game to hear only your playlist with game effects.
- Background suspension for the game, GPU work and audio.

### Import and distribution

- Streaming Xbox ISO extraction with path/bounds checks, executable preflight, staged replacement and save preservation.
- PAL Europe and NTSC-U executable profiles. Each build contains one matching executable translation; region-neutral ISO extraction does not provide universal regional playback.
- Active extracted directory and compiled profile shown under **Edit → Game files**. Default directory: **Files → On My iPhone/iPad → NFSU2 → game**.
- New game-cover icon, display name **NFSU2**, bundle ID **com.devz.nfsu2**, version **0.3**, build **2**.
- Public unsigned PAL IPA and SHA-256 checksum in `dist/`; sign for your own device before installation.
- Public source cleaned of local developer notes and compiled test binaries. Game files, generated game code, music and signing material remain excluded from source.

### Performance

- Cache Metal uniform, constant-buffer, texture and sampler bindings within their valid encoder lifetime.
- Reuse unchanged transform-constant uploads within a command buffer; keep fresh allocations for changed constants and instanced draws.
- Combine matching feedback-stage snapshots into one copy per draw.
- Use render-pass clears for complete surface clears while preserving partial and active-pass behavior.
- Native PAL CRT/video conversion fast paths and Apple generated-code optimization.
- Add asynchronous GPU timing diagnostics without waiting for GPU completion.

### Validation and limitations

- Seven input/pacing tests passed, alongside UIKit layout/customization/lifecycle/import tests, MP3 playback tests, XISO checks and Metal GPU regression checks at native and 4× scale.
- Installed and launched on an iPhone 16 Pro Max. All 191 transferred disc files matched source sizes and SHA-1 checksums on-device.
- Synthetic constant-upload benchmarks reduced CPU submission time by about 7–9% for that workload; this is not a measured gameplay FPS gain.
- Real race/pause automatic transitions and sustained gameplay performance still need device validation. Arbitrary regions and executable revisions require their own verified translation.
