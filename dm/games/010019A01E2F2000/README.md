# Metroid Prime 4: Beyond (`010019A01E2F2000`)

<!-- PEANUTS: a Peanuts Native profile and note (Banana Native has none for this title). -->

Base 1.0.0 (`v0`, SDK 19.3.13) and update 1.1.0 (`v131072`, SDK 19.3.15). **Retro Studios' engine** (little-endian `RFRM` forms, 60-byte `ADIR` entries, Zstd-compressed `MTRL` bodies and `SNVN` program records), rendering with **NVN**. Modules `main`, `subsdk0` (`NintendoSDK_movie`) and `sdk`. Sibling profiles: [Metroid Prime Remastered](../010012101468C000/README.md) (SDK 12.3.1) and [Donkey Kong Country: Tropical Freeze](../0100C1F0051B6000/README.md) (SDK 4.4.0). Unlike those two titles, `main` is stripped of C++ exports (30 dynamic exports: `nnMain`, `nninitStartup`, and standard allocator entry points).

**Status: provisional, first live Android Turnip boot verified to 3D gameplay (60.2 fps); three P0 rendering/stall fixes landed below and pending on-device re-test.** The profile is not in any list of supported games.

## Builds

| Version | Display | SDK | `main` | `subsdk0` (`NintendoSDK_movie`) | `sdk` (`nnSdk`) |
|---|---|---|---|---|---|
| `v0` | `1.0.0` | 19.3.13 | `e860cbed57b09346c2cb2130c483bb13` | `ca7f78a09c547c54beac3a33ed6bf364` | `7bba185a35ee9b4d0af66a4df910a823` |
| `v131072` | `1.1.0` | 19.3.15 | `8275fbe1ec5191c279f3a943ad8524f4` | `9c8b2c03854ffda4e33614d6f42d4a64` | `0cc95d4d30133833d7df439a890414de` |

`v0`'s `sdk` (`7bba185a…`) is the same SDK 19.3.13 build shipped by [Octopath Traveler 0](../01005270232F2000/README.md). Update `v131072` keeps all 443 base RomFS files byte-identical and adds `Patch/Z_198_NXPatch.pak.patch` (882.00 MiB) and `Version.txt`. Both `main.npdm` files (1,604 bytes) are byte-identical outside the 512-byte ACID RSA signature (`0x80..0x27f`): `aarch64=1`, 39-bit address space, `OptimizeMemoryAllocation=1`, priority 44, CPU 0, 1 MiB main stack (`0x100000`), `sys_resource=0x0`, FS permissions `0x4000000000000000`, 49 services, and 9 kernel capabilities (handle table size 72).

## What it needs

| Setting | Where | Why |
|---|---|---|
| 4 GB layout: `mem_reserve 0x100000000`, `mem_alias 0x10000000`, `mem_stack 0x10000000`, `app_pool 0xCD500000` | [`game.tsv`](game.tsv) | verified by disassembly of `nninitStartup` (`main+0x89fd30` in 1.0.0, `main+0x88d8b0` in 1.1.0): binary-searches `nn::os::SetMemoryHeapSize` from 8 GiB down in 2 MiB steps, then allocates a 16 MiB block via `AllocateMemoryBlock` for `StandardAllocator::Initialize(ptr, size, false)`, matching [Metroid Prime Remastered](../010012101468C000/README.md) and [Donkey Kong Country: Tropical Freeze](../0100C1F0051B6000/README.md) ([memory.md](../../../docs/reference/memory.md#a-heap-request-beyond-the-heap-region-returns-resultoutofmemory)) |
| `sys_resource 0x0` | `game.tsv` | both `main.npdm` files declare 0 MB of system resource; `IsVirtualAddressMemoryEnabled` is false |
| No `mem_used` | | rewritten Android modules total 47.16 MiB (`v0`) / 47.35 MiB (`v131072`), below the default 64 MiB (`0x4000000`) |
| `modules main subsdk0 sdk` | `game.tsv` | every module `main` imports from (`subsdk0` is `NintendoSDK_movie`) |
| `romfs_marker Preload/DuplicateData.pak`, `zip_store .arc:.pak:.patch:.metallib` | `game.tsv` | largest shared RomFS archive (present in both 1.0.0 and 1.1.0) and compressed RFRM containers |
| `shader_groups` (`/MaterialArchive.arc`, `/Preload/`, `/Patch/`, `/UI/`, `/Worlds/`) | `game.tsv` | splits the shader package cleanly across the base material archive, preload, patch, UI, and world packs |

No `patches.py`, no `sdk_patches.py` edits, no `aspect_plan` rows, and no rendering keys: `dm/tools/patch_nso.py --target android` rewrites `main`, `subsdk0`, and `sdk` cleanly for both `v0` and `v131072` with zero `[RED]` lines, and `sdk_patches.py`'s SDK-wide `MATCH_CUTS` automatically matches `AddressRegionManager` (implementation 5 of 9 at `sdk+0x1423fc` / `sdk+0x142468`) on both SDK builds (unused at runtime while `sys_resource 0x0`).

## Static reverse-engineering notes

- **NVN API & feature audit**: Resolving all 534 `nvnLoadCProcs` globals (`main+0xa22be0..0xa25e08` in 1.1.0) and their 200 `DT_RELR`-relocated GOT slots shows `main` calls **193 distinct NVN functions**, with **0 missing** from `dm/gfx/nvn/hle_nvn.c`.
  - **API version check**: Both 1.0.0 (`main+0xa2f288`) and 1.1.0 (`main+0xa20e58`) require `NVN_DEVICE_INFO_API_MAJOR_VERSION == 55` and `MINOR >= 15` (`hle_nvn.c` defaults to `55.15`, so no `device_api` key is needed), then register fast-clear color and depth (`1.0f`).
  - **Comparison with Metroid Prime Remastered and DKC Tropical Freeze**:
    - *Memory*: same `sys_resource 0x0` binary-search `SetMemoryHeapSize` pattern (`4 GB` layout). Unlike MPR (`0x6600000`) and DKCTF (`0x7c00000`), rewritten modules fit under 64 MiB so `mem_used` is omitted.
    - *Depth & window*: `nvnDeviceSetDepthMode` has 0 call sites (uses default `gl` depth mode, matching MPR/DKCTF); `nvnDeviceSetWindowOriginMode` is called dynamically (`main+0xa1f548`); `nvnWindowGetPresentInterval` / `nvnWindowSetPresentInterval` are called at `main+0xa1e00c` / `main+0xa1e0a8`.
    - *Sample shading*: `nvnProgramSetSampleShading` has 0 call sites (unlike MPR), while the host's general `PIXLD.MYINDEX` / `c0+0x620` support remains available if any pixel shaders use it.
    - *Transform feedback & indirect draws*: `nvnCommandBufferBeginTransformFeedback` is called (`main+0x3cb73c`, like DKCTF's fur capture, covered by the host's general transform-feedback support), `nvnCommandBufferDrawArraysIndirect` (`main+0xac5d8`), `nvnCommandBufferSetShaderScratchMemory` (`main+0x46138c`), and `nvnCommandBufferReportCounter` (3 sites; 0 `SetRenderEnableConditional` sites, so `render_cond` stays `off`).
    - *CPU-uncached textures*: `nvnMemoryPoolFlushMappedRange` / `InvalidateMappedRange` (2 sites each); like MPR/DKCTF, no `tex_flush_upload` / `tex_dirty_upload` key is set.
    - *Dual-source blending*: `nvnBlendStateSetBlendFunc` has 6 sites; whether any shader requires `dual_want.tsv` (like MPR's single entry) must be confirmed at runtime with `DM_NVN_DUAL_WANT`.
- **Display resolution & aspect ratio**: `main` queries display size dynamically via `nn::oe::GetDefaultDisplayResolution` (`main+0xc57f0`, `main+0xa1d0d0`) and selects from a 4-entry resolution table (`main+0xa1d0dc`). There is only one `16/9` float (`0x3fe38e39` at `main+0x13d5730`) with no direct `ADRP+LDR` code references, and the single `1920x1080` immediate pair (`main+0xeb06e0`) sizes the movie decoder buffer rather than 3D rendering. No `aspect_plan` rows are included.
- **Switch 2 (`Ounce`) & upgrade checks**: `main` imports `nn::pl::IsRunningOnOunce()` (called once at `main+0x97c8a8` in 1.1.0), which `hle_sdk16.c` answers as `0` for Switch 1 SDKs (`dm_sdk_ounce()`). Update 1.1.0 also imports both overloads of `nn::ec::ShowShopApplicationInformationForUpgrade`, already hooked as no-ops in `hle_sdk16.c`.
- **Audio & movies**: Retro Studios' own audio engine over `nn::audio` (175 imports, including I3DL2 reverb, light limiter, biquad filter, delay, compressor, aux, and circular buffer sink; no Wwise/FMOD/CRIWARE). Movies use `NintendoSDK_movie` in `subsdk0` (`movie::SetCoreMask(4)`, `movie::SetThreadPriority(8)`, `1920x1080` decoder setup at `main+0xeb06c4` in 1.1.0).
- **Input, amiibo & services**: Full Npad (`FullKey`, `JoyDual`, `Handheld`), SixAxis gyro, TouchScreen, HD Rumble (`VibrationPlayer`/`VibrationMixer`/`VibrationWriter`), and amiibo (`nn::nfp`, all 12 imported functions hooked in `hle_sdk16.c`). `main` imports `nn::ro::ProtectRelro` only (0 `.nro` files in RomFS).
- **Threading, relocations & weak symbols**: Single `nn::os::CreateThread` wrapper (`main+0x911b90`, 1 MiB stacks); `nn::os::BusyMutex` uses standard SDK 19 `ldaxr`/`stxr`/`wfe` rewritten by `patch_nso.py`; no watchdog threads found. `main` uses `DT_RELR` relative relocations (supported by `dm/host/loader.c`). `ZSTD_trace_decompress_begin` and `ZSTD_trace_decompress_end` are undefined `STB_WEAK` symbols bound to 0 by `dm/host/loader.c`.

## Files and shaders

- **RomFS (1.1.0 merged)**: 445 files, 26.23 GiB (`Worlds/Suits/` 432 `.pak` = 19.82 GiB, `Preload/DuplicateData.pak` = 3.59 GiB, `Worlds/FrontEnd/FrontEnd.pak` = 1.67 GiB, `Patch/Z_198_NXPatch.pak.patch` = 0.86 GiB, `UI/MPR4/` 2 `.pak` = 0.19 GiB, `Preload/MPR4/PreloadMP4.pak` = 0.06 GiB, `MaterialArchive.arc` = 30.11 MiB, plus `StartupUI.pak`, `MiscData.pak`, `Kernel.pak`, `AreaPakManagerCacheNX.bin`, and `Version.txt`).
- **Retro RFRM/SNVN format evolution**: Compared to Metroid Prime Remastered, Metroid Prime 4: Beyond introduces four container changes in `dm/gfx/tools/shader_split.py` (covered by synthetic unit tests in `dm/tools/tests/test_retro_rfrm_mp4.py`):
  1. 60-byte `ADIR` entries across all 442 `PACK` archives (including `Patch/Z_198_NXPatch.pak.patch`), adding an 8-byte trailer after `stored_len` (all 2,110 `MTRL` resources have `stored == len`).
  2. Zstd-compressed `MTRL` bodies (`28 b5 2f fd` after the 0x20-byte `RFRM` header instead of zlib `0x78`), decompressing to `EXPT` + `SNVN`. (`MaterialArchive.arc` contains `SDX `, `NVN2`, and `SNVN`; Switch 1 reads `SNVN` only.)
  3. Zstd-compressed `SNVN` program records with the same 13-byte header `(ncode, nctl, 0, nz)`, where `nctl` is 4-byte aligned (not always a multiple of `0x40`) due to SDK 19+ GLSLC extra tail data (`0x88c`/`0x94c`).
  4. 8-byte inter-stage alignment after control sections with extra tail data (padding between stages only, not past the final stage).
- Neither `v0` nor `v131072` `main` embeds any startup material archive or raw GLSLC outputs (0 `RFRM`, 0 `SNVN`, 0 `CTL_MAGIC`).
- **`shader_split.py` results (1.1.0 merged RomFS)**: **259,989 unique shaders** (`129,992` vertex, `129,972` pixel, `19` geometry, `6` compute; `129,972` vertex/pixel pairs; 0 conflicts, 0 `[RED]` lines) across 146 shader-bearing files (`shader_files.tsv`; sole root file is `MaterialArchive.arc`, and root `StartupUI.pak`, `Kernel.pak`, and `MiscData.pak` contain 0 shaders). By package group: `worlds` 124,094, `preload` 110,994, `patch` 21,360, `material` 3,445, `ui` 96. Generated profile tables: `shader_map.tsv` (33.28 MB), `shader_pairs.tsv` (4.42 MB), `shader_files.tsv` (7.16 KB), `shader_facts.tsv` (558 B, 6 compute entries), `pso_pairs.tsv` (257 B), `pso_manifest.tsv` (246 B), `shader_map.tsv.conflicts.tsv` (110 B), `bf_want.tsv` (12 B).
- **Offline Android Vulkan translation (`vk_android_win.py --target vulkan`)**: **259,989 / 259,989 shaders translated** (`vs` 129,992, `ps` 129,972, `gs` 19, `cs` 6), **330,231 / 330,231 SPIR-V modules** (`base` 259,989, `uint` 70,158, `uint_mixed` 84; `130,011` with GL depth constant; `226` vertex shaders padded for paired pixel shaders; 0 FP64; 0 undecoded/unrecognized bindings; max set-0 bindings `ps 31, vs 21, cs 6, gs 5`), every one valid for `spirv-val --target-env vulkan1.3`, 0 `[RED]` lines. Library `v-c1eff1d2d8c1` (`chain f36b2a1bcf19`, `inputs 63ef6a98c1a3`): `dmsh_vk.lib` = 4,047.8 MB (zstd level 6, from 14,486.0 MB uncompressed SPIR-V). Verified by `vk_android_win.py --check dmsh_vk.lib`: all 259,989 shaders / 330,231 modules decompress and pass `spirv-val --target-env vulkan1.3`. Shader flags: `alpha_test` 128,527, `gl_depth` 130,011, `int_out` 70,149, `subgroup` 96, `tf` 19; extension `SPV_EXT_descriptor_indexing` (64,733).
- **Vulkan capabilities (`dm/tools/library_caps.py`)**: `feature.shaderDrawParameters` (129,992 `DrawParameters`), subgroup ops (`GroupNonUniformBallot` / `GroupNonUniformShuffle` / `GroupNonUniformVote`: 96), `feature.geometryShader` (19 `Geometry`), `feature.shaderStorageImageWriteWithoutFormat` (8 `StorageImageWriteWithoutFormat`); no shared memory above 16,384 B; 0 mesh/task programs. On-device Prepare uses CPython 3.14.6 (`android/ondevice/build.sh`), which ships stdlib `compression.zstd` for `zstd_mod()`.

## Rewrite census

From `scripts/build_ipa_from_nsp.py --survey-only` on 1.1.0 (`v131072`):

- `main`: 5,127,046 instructions decoded (2 undecodable words), 8,682 `x18` uses; rewritten with `--target android` (12 spin gates, 0 cuts, 0 `[RED]`).
- `subsdk0`: 877,273 instructions decoded (3 undecodable words), 9,787 `x18` uses; rewritten cleanly (10 spin gates, 0 cuts, 0 `[RED]`).
- `sdk`: 1,653,166 instructions decoded (2 undecodable words), 14,860 `x18` uses, 123 `mrs tpidrro_el0`, 58 `svc`, 40 `mrs cntpct_el0`, 3 `msr tpidr_el0`, 2 `mrs tpidr_el0`; rewritten cleanly (2 `MATCH_CUTS` cuts, 5 obs, 3 spin gates, 0 `[RED]`).

## Live Android bring-up (Turnip)

First run on Adreno 840 (Vulkan 1.4.367, Turnip Gen8 V39-patched, `v131072` over `DM_NSP_ROMFS` mounting 468 RomFS entries):

- **Boot, audio, video & 3D frame loop**: Reached Volt Forge 3D gameplay on first try at **60.2 fps locked** (p50 16.61 ms, p95 16.88 ms, GPU 2.04 ms, recording 1.11 ms, 102–106 draws / 49–50 render passes per frame, 92 graphics + 6 compute pipelines, 0 failed), with 1080p AVC hardware movie decode (`c2.qti.avc.decoder`) and 48 kHz AAudio working cleanly. 15 fragment shaders hit automatic runtime integer-texture retyping (`uint`) with 0 failures, and `serial 5619` (`88×51` RGBA16F `flags 0`) upgraded cleanly to storage use.
- **Resolved (general host/Vulkan fixes landed, pending on-device re-test)**:
  - **Pitch-black Samus silhouette & corrupted dynamic render targets**: `nvnTextureBuilderGetSwizzle` was unimplemented (`×13` `[RED]`). `main+0x1eae50` reads the builder swizzle back at `main+0x1eaf38` into `[tex+0xc8..0xcb]`, and dynamic target resizes (`main+0xa1dca8 -> main+0x1eb130`) feed those four bytes back to `nvnTextureBuilderSetSwizzle`; uninitialized stack bytes `(0, 0, -24, 11)` masked to `(ZERO, ZERO, ZERO, G)`, which `vka_tex.c:3433` applied to `VkImageViewCreateInfo.components` (zeroing RGB). Fixed by implementing `nvnTextureBuilderGetSwizzle` in `dm/gfx/nvn/hle_nvn.c`.
  - **Scrambled 3D sparse GI/lightmap volumes**: `main+0xda8154` / `main+0x8a4030` create 6 sparse 3D GI volumes (`1664×448×1344`, `flags 0x20`, virtual pool `flags 0x221`: 1× `0x50` `BPTC_UFLOAT` BC6H with `64×64×16` tiles and 5× `0x42` `RGBA_DXT1` BC1 with `128×64×16` tiles, `tileH=1, tileD=4`, CPU-filled 64 KiB bricks, `SetPackagedTextureLayout` unused). `nvn_tex.c` previously left `tileH=0, tileD=4` for 3D sparse textures (`256×32×16` BC1 / `128×32×16` BC6H), scrambling brick coordinates and GOB deswizzle across 37–39 draws/frame and adding 184 MiB of bogus BC1 width padding. Fixed in `dm/gfx/nvn/nvn_tex.c` (`sparse_tile_3d` / `tile_shape_hd`).
  - **4.5 s area-entry freeze & 5.07 GiB GPU spike**: Adreno 840 Turnip reports `sparseResidencyImage3D = 0`, and `vka_tex.c` disabled banding for `NVN_TEXTURE_TARGET_3D`, staging all 3,344.5 MiB (`478–956 MiB` per volume, `1,004 MiB` scratch, 1.39M minor page faults) when only `0.4 MiB` per volume was mapped (and re-staging whole volumes on incremental tile streams). Fixed with hierarchical Z-slab / `(tz, ty)` Y-band partial 3D uploads (`nvn_deswizzle_3d_bands` + `nvn_deswizzle_box` + `zero_3d()` in `dm/gfx/tex/nvn_deswizzle.{h,c}` and `dm/gfx/vk_android/vka_tex.c`).
- **Benign `[RED]` lines observed**: `nvnInstallGlobalDebugCallback` (looked up once via `nvnBootstrapLoader` at `main+0xa20f58`, never called); virtual pool `flags 0x221` physical-page aliasing notice (`hle_nvn.c:2799`, while `v->pt` already populates the 4 KiB page table used by `nvn_sparse_*` for MP4's CPU-filled sparse 3D textures).

## Open

- Re-test on device (Turnip Gen8 V39-patched and Qualcomm system driver) with the three P0 host/Vulkan fixes above to verify visuals (Samus armor, Volt Forge GI/lighting, effects) and elimination of the 4.5 s area-entry freeze.
- Six `MaterialArchive.arc` pixel shaders (`ps_material.bin#268,#269,#272,#273,#276,#277`, e.g. `767b6c397c983eab` binding 263) miss `BindlessToArray`'s `CombinedSamplerRecords` pattern and fall back to a flat 32-entry `c3+0` `TEX_UBO` array, reading material floats (`0x3eaaaaab` → ID `699051`) as unbound texture IDs and clamping strided `+0xe0` records ≥ 1; evaluate visual impact after the P0 re-test before considering any `dmsh_xlate` / `DMSH_CHAIN` change.
- `bf_want.tsv` and `pso_manifest.tsv` are empty (initial Turnip spawn captured 74 pipeline keys, with 535 draws skipped during async PSO compilation); check `dual_want.tsv` in visor/HUD/combat and evaluate RAM/pool-join behavior across area transitions before adding `readiness.tsv`.
