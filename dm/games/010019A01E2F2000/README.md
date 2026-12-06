# Metroid Prime 4: Beyond (`010019A01E2F2000`)

Base 1.0.0 (`v0`, SDK 19.3.13) and update 1.1.0 (`v131072`, SDK 19.3.15). **Retro Studios' engine** (little-endian `RFRM` forms, 60-byte `ADIR` entries, Zstd-compressed `MTRL` bodies and `SNVN` program records), rendering with **NVN**. Modules `main`, `subsdk0` (`NintendoSDK_movie`) and `sdk`. Sibling profiles: [Metroid Prime Remastered](../010012101468C000/README.md) (SDK 12.3.1) and [Donkey Kong Country: Tropical Freeze](../0100C1F0051B6000/README.md) (SDK 4.4.0). Unlike those two titles, `main` is stripped of C++ exports (30 dynamic exports: `nnMain`, `nninitStartup`, and standard allocator entry points).

## Status

Bring-up profile (not in any release list). Reaches 3D gameplay (Volt Forge and open-world zones) on Android with Turnip on a local test build of `v131072` (1.1.0) carrying pending general host Vulkan/NVN fixes (each tracked as its own host PR; stock `dev` alone does not yet include all of them). Across four playable sessions on 2026-12-03 (11.8 min, 21.6 min, 78.3 min / 278,197 frames, and 7.0 min), gameplay held **60.2 median fps** (1.9-2.9 ms GPU p50, 1080p AVC movies via `c2.qti.avc.decoder`, 48 kHz AAudio, 0 Vulkan/shader errors across 2,848 graphics + 6 compute pipelines).

Known stability and memory blockers remain open (see [Open](#open)):

- Recurring intermittent guest `SIGSEGV` at `main+0x115a2c` / `main+0x115a34` on `Graphics Thread` (3 of 4 playable sessions on 2026-12-03 before adding [`patches.tsv`](patches.tsv); the in-place `free_pool_count <= 0` guard is verified offline on both `v0` and `v131072` and awaits on-device soak verification).
- Severe dense 3D sparse texture memory pressure on drivers without `sparseResidencyImage3D` (3.52-7.03 GiB `VkImage` allocations causing LMK kills and an input-dispatch ANR in large zones).
- Missing `dual_want.tsv` (`SRC1` dual-source blend `[RED]` hit in all 4 playable sessions).
- `shader_map.tsv` (33.28 MB / 259,989 rows) is omitted from this profile branch because it exceeds the 10 MB / 200,000-row PR file cap (see [Files and shaders](#files-and-shaders)).

## Tested on

- **HONOR PNM-AN10** (Qualcomm SM8850, Adreno 840, 14.8 GiB RAM, Android 17), local bring-up APK (`peanuts-native-0.1.10-dev` with pending host Vulkan/NVN fixes), update `1.1.0` (`v131072`, `main=8275fbe1ec5191c279f3a943ad8524f4`), **Turnip Gen8 V39-patched** (`Mesa 27.0.0-devel git-2648b2059f`, Vulkan 1.4.367, driver ID 18, `dualSrcBlend=1`, `sparseResidencyImage2D=1`, `sparseResidencyImage3D=0`), `DM_FPS_TARGET=60`, `DM_VK_PRESENT_SGSR=1`, `DM_VK_PSO_ASYNC=2`, `DM_WATCH_STALL=25`:
  - `2026-12-03` 11.8 min (41,186 frames, Volt Forge / area transitions): 60.2 median fps, GPU p50 2.5 ms, peak Vk 3,072 MiB / 4.5 GB RSS; ended with guest `SIGSEGV` at `main+0x115a34` right after dual screen-rotation swapchain recreates.
  - `2026-12-03` 21.6 min (77,700 frames): 60.2 median fps (min 50.9), GPU p50 2.9 ms, peak Vk 3,344 MiB / 4.0 GB RSS; ended with guest `SIGSEGV` at `main+0x115a2c` immediately after 6x `1408x256x1008` sparse 3D creates.
  - `2026-12-03` 78.3 min (278,197 frames): 60.2 median fps, GPU p50 2.1 ms, peak Vk 5,939 MiB (4,919 MiB images, 6x `1664x448x1344` sparse 3D zone) / 6.5 GB RSS; no guest crash, backgrounded cleanly, then LMK-killed (`SIGKILL`) 76 s later due to 6.5 GB RSS.
  - `2026-12-03` 7.0 min (23,891 frames): 60.2 median fps until a second overlapping set of 6x `1664x448x1344` sparse 3D volumes pushed Vk memory to 7,093 MiB (6,485 MiB images, 6.5 GB RSS + 2.3 GB swap), causing a 5.73 s input-dispatch ANR and guest `SIGSEGV` at `main+0x115a2c`.
- **Qualcomm system driver** 512.842.53 (build 1c927b3c50), the same phone and update, 2026-12-06, a build of the fixes this profile depends on (`3d08d141`): about 1 min (3,000 frames, frame time p50 16.6 ms), no crash, but heavy artifacts (ghosting) on Qualcomm's driver only, not seen on Turnip: Qualcomm's driver failed to make 14 graphics pipelines (`-13`, `VK_ERROR_UNKNOWN`), and their draws were skipped (10 % of the draws in a 300-frame window). Tomodachi Life on the same build and driver made all its pipelines.
- **Base `1.0.0` (`v0`)**: offline-rewritten cleanly; not yet booted on Android.

## Builds

| Version | Display | SDK | `main` | `subsdk0` (`NintendoSDK_movie`) | `sdk` (`nnSdk`) |
|---|---|---|---|---|---|
| `v0` | `1.0.0` | 19.3.13 | `e860cbed57b09346c2cb2130c483bb13` | `ca7f78a09c547c54beac3a33ed6bf364` | `7bba185a35ee9b4d0af66a4df910a823` |
| `v131072` | `1.1.0` | 19.3.15 | `8275fbe1ec5191c279f3a943ad8524f4` | `9c8b2c03854ffda4e33614d6f42d4a64` | `0cc95d4d30133833d7df439a890414de` |

`v0`'s `sdk` (`7bba185a...`) is the same SDK 19.3.13 build shipped by [Octopath Traveler 0](../01005270232F2000/README.md). Update `v131072` keeps all 443 base RomFS files byte-identical and adds `Patch/Z_198_NXPatch.pak.patch` (882.00 MiB) and `Version.txt`. Both `main.npdm` files (1,604 bytes) are byte-identical outside the 512-byte ACID RSA signature (`0x80..0x27f`): `aarch64=1`, 39-bit address space, `OptimizeMemoryAllocation=1`, priority 44, CPU 0, 1 MiB main stack (`0x100000`), `sys_resource=0x0`, FS permissions `0x4000000000000000`, 49 services, and 9 kernel capabilities (handle table size 72).

## What it needs

| Setting | Where | Why |
|---|---|---|
| 4 GB layout: `mem_reserve 0x100000000`, `mem_alias 0x10000000`, `mem_stack 0x10000000`, `app_pool 0xCD500000` | [`game.tsv`](game.tsv) | verified by disassembly of `nninitStartup` (`main+0x89fd30` in 1.0.0, `main+0x88d8b0` in 1.1.0): binary-searches `nn::os::SetMemoryHeapSize` from 8 GiB down in 2 MiB steps, then allocates a 16 MiB block via `AllocateMemoryBlock` for `StandardAllocator::Initialize(ptr, size, false)`, matching [Metroid Prime Remastered](../010012101468C000/README.md) and [Donkey Kong Country: Tropical Freeze](../0100C1F0051B6000/README.md) ([memory.md](../../../docs/reference/memory.md#a-heap-request-beyond-the-heap-region-returns-resultoutofmemory)) |
| `sys_resource 0x0` | `game.tsv` | both `main.npdm` files declare 0 MB of system resource; `IsVirtualAddressMemoryEnabled` is false |
| No `mem_used` | | rewritten Android modules total 47.16 MiB (`v0`) / 47.35 MiB (`v131072`), below the default 64 MiB (`0x4000000`) |
| `modules main subsdk0 sdk` | `game.tsv` | every module `main` imports from (`subsdk0` is `NintendoSDK_movie`) |
| `romfs_marker Preload/DuplicateData.pak`, `zip_store .arc:.pak:.patch` | `game.tsv` | largest shared RomFS archive (present in both 1.0.0 and 1.1.0) and compressed RFRM containers |
| `shader_groups` (`/MaterialArchive.arc`, `/Preload/`, `/Patch/`, `/UI/`, `/Worlds/`) | `game.tsv` | splits the shader package across the base material archive, preload, patch, UI, and world packs |
| GPU frame-timer pool underflow guard (`v0` `main+0x112018`, `v131072` `main+0x1159f8`) | [`patches.tsv`](patches.tsv) | adds an in-place `cmp w8, #0; b.le epilogue` check (shifting 4 pop instructions into 2 trailing alignment NOPs) before popping `free_pool[count - 1]` so host stalls that delay fence recycling skip a GPU timer sample instead of underflowing `[x19+0x48]` into a `SIGSEGV` at `main+0x115a2c` / `main+0x115a34` |

No `sdk_patches.py` edits, no `aspect_plan` rows, and no rendering keys: `dm/tools/patch_nso.py --target android` rewrites `main`, `subsdk0`, and `sdk` cleanly for both `v0` and `v131072` with zero `[RED]` lines (applying the single `patches.py` cut on `main`), and `sdk_patches.py`'s SDK-wide `MATCH_CUTS` automatically matches `AddressRegionManager` (implementation 5 of 9 at `sdk+0x1423fc` / `sdk+0x142468`) on both SDK builds (unused at runtime while `sys_resource 0x0`).

## Frame rate

The game uses its own 60 fps pacing (`DM_FPS_TARGET=60`). Measured 60 fps sessions above used the game's native 60 fps pacing.

## Files and shaders

- **RomFS (1.1.0 merged)**: 445 files, 26.23 GiB (`Worlds/Suits/` 432 `.pak` = 19.82 GiB, `Preload/DuplicateData.pak` = 3.59 GiB, `Worlds/FrontEnd/FrontEnd.pak` = 1.67 GiB, `Patch/Z_198_NXPatch.pak.patch` = 0.86 GiB, `UI/MPR4/` 2 `.pak` = 0.19 GiB, `Preload/MPR4/PreloadMP4.pak` = 0.06 GiB, `MaterialArchive.arc` = 30.11 MiB, plus `StartupUI.pak`, `MiscData.pak`, `Kernel.pak`, `AreaPakManagerCacheNX.bin`, and `Version.txt`).
- **Retro RFRM/SNVN container format**: Supported by `dm/gfx/tools/shader_split.py` (`rfrm_shaders` / `snvn_records`, covered by `dm/tools/tests/test_snvn_records.py`): 60-byte `ADIR` entries across all 442 `PACK` archives (including `Patch/Z_198_NXPatch.pak.patch`), Zstd-compressed `MTRL` bodies, Zstd-compressed `SNVN` program records with 4-byte-aligned `nctl` tail data, and 8-byte inter-stage alignment. Neither `v0` nor `v131072` `main` embeds a startup material archive or raw GLSLC outputs (0 `RFRM`, 0 `SNVN`, 0 `CTL_MAGIC`).
- **`shader_split.py` results (1.1.0 merged RomFS)**: **259,989 unique shaders** (`129,992` vertex, `129,972` pixel, `19` geometry, `6` compute; `129,972` vertex/pixel pairs; 0 conflicts, 0 `[RED]` lines) across 146 shader-bearing files (`shader_files.tsv`; sole root file is `MaterialArchive.arc`, while root `StartupUI.pak`, `Kernel.pak`, and `MiscData.pak` contain 0 shaders). By package group: `worlds` 124,094, `preload` 110,994, `patch` 21,360, `material` 3,445, `ui` 96.
- **Oversized `shader_map.tsv` omitted**: The generated `shader_map.tsv` is **33.28 MB (33,277,759 bytes, 259,989 shader rows)**, exceeding both the 10 MB and 200,000-row PR caps in `peanuts/scripts/pr_ready.py`. A full offline Vulkan translation (`dmsh_vk.lib`, zstd level 6) is **4,047.8 MB** (330,231 SPIR-V modules from 14,486.0 MB uncompressed SPIR-V; all 259,989 / 259,989 shaders valid for `spirv-val --target-env vulkan1.3`), whereas extended multi-zone play created at most 2,848 graphics + 6 compute pipelines. Because `shader_seen.tsv` currently filters `shader_map.tsv` rather than replacing it (requiring `shader_map.tsv` to be present), `shader_map.tsv` is omitted from this branch pending maintainer guidance (opening an issue first per `CONTRIBUTING.md`) on whether to commit the full map with a gameplay `shader_seen.tsv` or deliver it via Build Kits. All compliant generated tables are included: `shader_pairs.tsv` (4.42 MB, 129,972 pairs), `shader_files.tsv` (7.16 KB, 146 files), `shader_facts.tsv` (558 B, 6 compute entries), `pso_pairs.tsv` (257 B), `pso_manifest.tsv` (246 B), `shader_map.tsv.conflicts.tsv` (110 B), and `bf_want.tsv` (12 B).
- **Vulkan capabilities (`dm/tools/library_caps.py`)**: `feature.shaderDrawParameters` (129,992 `DrawParameters`), subgroup ops (`GroupNonUniformBallot` / `GroupNonUniformShuffle` / `GroupNonUniformVote`: 96), `feature.geometryShader` (19 `Geometry`), `feature.shaderStorageImageWriteWithoutFormat` (8 `StorageImageWriteWithoutFormat`); no shared memory above 16,384 B; 0 mesh/task programs.

## Rewrite census

From `scripts/build_ipa_from_nsp.py --survey-only` on 1.1.0 (`v131072`):

- `main`: 5,127,046 instructions decoded (2 undecodable words), 8,682 `x18` uses; rewritten with `--target android` (12 spin gates, 1 `patches.tsv` cut, 0 `[RED]`).
- `subsdk0`: 877,273 instructions decoded (3 undecodable words), 9,787 `x18` uses; rewritten cleanly (10 spin gates, 0 cuts, 0 `[RED]`).
- `sdk`: 1,653,166 instructions decoded (2 undecodable words), 14,860 `x18` uses, 123 `mrs tpidrro_el0`, 58 `svc`, 40 `mrs cntpct_el0`, 3 `msr tpidr_el0`, 2 `mrs tpidr_el0`; rewritten cleanly (2 `MATCH_CUTS` cuts, 5 obs, 3 spin gates, 0 `[RED]`).

## Static reverse-engineering notes

- **NVN API & feature audit**: Resolving all 534 `nvnLoadCProcs` globals (`main+0xa22be0..0xa25e08` in 1.1.0) and their 200 `DT_RELR`-relocated GOT slots shows `main` calls 193 distinct NVN functions. Both 1.0.0 (`main+0xa2f288`) and 1.1.0 (`main+0xa20e58`) require `NVN_DEVICE_INFO_API_MAJOR_VERSION == 55` and `MINOR >= 15` (matching `hle_nvn.c`'s default `55.15`), then register fast-clear color and depth (`1.0f`).
- **Rendering features**: Default `gl` depth mode (0 `nvnDeviceSetDepthMode` sites), dynamic `nvnDeviceSetWindowOriginMode`, `nvnWindowGetPresentInterval` / `SetPresentInterval`, 0 `nvnProgramSetSampleShading` sites, geometry shader transform feedback (`nvnCommandBufferBeginTransformFeedback` at `main+0x3cb73c` + `0xe`/`0xd` counters), `nvnCommandBufferDrawArraysIndirect`, `nvnCommandBufferSetShaderScratchMemory`, `nvnCommandBufferReportCounter` (0 `SetRenderEnableConditional` sites, so `render_cond` stays `off`), and `nvnBlendStateSetBlendFunc` (dual-source blend used in play).
- **Display & Switch 2 checks**: Queries display size dynamically via `nn::oe::GetDefaultDisplayResolution`; calls `nn::pl::IsRunningOnOunce()` (answered `0` for Switch 1 SDKs); update 1.1.0 imports `nn::ec::ShowShopApplicationInformationForUpgrade` (no-op hook in `hle_sdk16.c`).
- **Audio, movies, input**: Retro Studios' own audio engine over `nn::audio` (175 imports); movies via `NintendoSDK_movie` in `subsdk0` (`1920x1080` H.264); full Npad, SixAxis gyro, TouchScreen, HD Rumble, and amiibo (`nn::nfp`); 0 `.nro` files in RomFS.
- **Host fixes exercised during Android bring-up** (separate host PRs, not part of this profile branch): `nvnTextureBuilderGetSwizzle`, sparse 3D banded uploads, non-power-of-two table-pool UBO strides, occlusion query ring flush, `D24S8` `CopyTextureToBuffer`, geometry shader transform feedback, live sampled view-format upgrades, pool slot adoption, depth/stencil read-after-write pass split, early-tests twin fallback, pixel input array interpolation qualifier preservation, vertex input array binding/splitting, and budgeted target-writing async pipeline compilation.

## Open

- **On-device verification of GPU frame-timer underflow guard (`main+0x115a2c` / `main+0x115a34`)**: Before [`patches.tsv`](patches.tsv), 3 of 4 playable sessions on 2026-12-03 ended with guest `SIGSEGV` at `main+0x115a2c` / `main+0x115a34` on `Graphics Thread` because `main+0x115980` popped `free_pool[--free_pool_count]` at `main+0x1159f8` without a bounds check after `vk-replay` stalls left all 3 slots unrecycled (frame start at `main+0x1a75c4` polls `nvnSyncWait(cmd_fence, 0)` before waiting on `frame_sync` and never re-polls afterward). `patches.py` guards `free_pool_count <= 0` in place for both `v0` (`main+0x112018`) and `v131072` (`main+0x1159f8`) and is verified offline via disassembly and NSO rewrite; multi-session on-device soak verification is pending.
- **Dense 3D sparse memory pressure on drivers without `sparseResidencyImage3D`**: On Turnip (`sparseResidencyImage3D=0`), each 6-volume `1664x448x1344` sparse 3D GI zone allocates 3.52 GiB of dense `VkImage` RAM for ~2.4 MiB of mapped Switch pages (~1,500x amplification). Two overlapping sets during a zone transition reached 6,485 MiB images / 7,093 MiB Vk memory (6.5 GB RSS + 2.3 GB swap), triggering Android LMK kills and a 5.73 s input-dispatch ANR.
- **Missing `dual_want.tsv`**: All four playable sessions logged `[RED] vk: a SRC1 blend factor with no dual-source module (MOD_DUAL; the profile's dual_want.tsv)` despite `dualSrcBlend=1`. Needs `DM_NVN_DUAL_WANT` capture.
- **Omitted `shader_map.tsv` (33.28 MB / 259,989 rows)**: Awaiting maintainer decision (pre-PR issue) on `shader_seen.tsv` vs. full map / Build Kits delivery; full vs. targeted split timing comparison is also pending `shader_map.tsv` placement.
- **Prewarm seed**: No `vk_prewarm.bin` is committed; pipeline `.keys` captures from fresh-cache runs will be attached to the PR for maintainer seed generation.
- **Pipelines Qualcomm's driver does not make**: 14 graphics pipelines fail with `VK_ERROR_UNKNOWN` on driver 512.842.53 (Tested on), so their draws are skipped and the picture ghosts on Qualcomm's driver only (no pipeline failed on Turnip in the runs of 2026-12-04 to 12-06). With the input-array paths off (`DM_VK_FS_IMAP=0`, `DM_VK_VIN_ARRAYS=0`, #1949) on the same build and driver, all 731 pipelines of a 4,800-frame run were made, 6 of those 14 among them, but the picture was much worse: Qualcomm's compiler refuses some pipelines with the rewritten inputs, and which part of the rewrite is not known yet.
- **Coverage gaps**: base `1.0.0` (`v0`), later-game areas/bosses, `bf_want.tsv`, and `pso_manifest.tsv` have not yet been validated; no dual-screen companion exists for this title.
