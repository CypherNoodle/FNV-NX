# FNV-NX v1.2 validation

## RC1 on Switch

- Switch testing of RC1 confirmed that VATS, hair and the HUD looked correct. Controller transitions, audio and DLC interiors still need explicit confirmation.
- In the control run with target rechecks disabled, the renderer logged an unsupported EDRAM view pair (0x20 to 0x24). No visual defect was reported. A newer binding alone does not establish which surface contains the last write.
- RC1 used Fast Draw for 75.59% of draws versus 4.75% in the control run. Pipeline cache conflicts increased. The routes differed, so these results do not establish an FPS gain.
- RC1 applied BOLT to `memcpy`, `sub_82D3C7A8` and `sub_82683E90`. Verify the final build log before reporting coverage. The existing GCC profile predates some renderer changes.
- The UAM-04 test cache includes 64 further shader variants with improved static metrics over UAM-03. The cache check covered 8,243 entries. Measured FPS varied between runs. Final shader selection is pending.

## RC2 on Switch

- Fast Draw can retain four render states per hash and probe four pipeline slots on a miss. The pipeline table still holds 4,096 entries. Each hit checks the full inputs, generation and provisional status. Set `fnv_pipeline_four_way = false` to compare with the earlier lookup policy.
- The EDRAM diagnostic now distinguishes a recent binding from a newer write for RGBA16F and R32F views. It reports dimensions, addresses and write order when the RGBA16F view is newer. Cross-format reinterpretation remains unsupported.
- Reuse overlapping XMA bytes when sliding the read window. Small read-only host archive requests can share aligned pages of up to 32 KiB for Fallout - Sound.bsa and 64 KiB for other BSA files. Set `fnv_io_stream_reuse = false` to compare with the RC1 read policy.

### December 12, 2026 console results

- RC2 package hashes matched. BOLT processed the same three functions as RC1. LSFG x2 queued interpolated frames at 1280 x 720.
- Pipeline conflicts fell from 13,748 in 248,052 lookups (5.54%) to one in 404,240 (0.00025%). Fast Draw served 75.64% of draws in RC2.
- The range cache served 1,892 of 4,102 requests (46%, up from 18%). Subrange hits rose from 228 to 1,499. SD traffic was 197.8 MB over 300 seconds versus 194.4 MB over 210 seconds. The slowest logged XMA read took 10.9 ms versus 63.9 ms. BSA reads still reached 60.8 ms.
- Both 0x20 to 0x24 decisions kept the more recently written R32F surface. The generic warning reached its eight-message limit in 13 ms (four FP10 to RGBA8 and four RGBA8 to FP10). This limits the log, not the number of occurrences. The two views share a tile base, pitch, guest sample count and scale. Binding order alone cannot show whether the resolve read stale data.
- After RC2, the diagnostic reserves two samples per direction and write order for 0x06/0x3F. Compare the write and draw sequences, clear state and rectangles before considering any bit reinterpretation. The existing FP10 encoder targets 0x36, not RGBA8. Rendering is unchanged. See the RC3 hardware results below.
- Median FPS across ten-second windows with over 100,000 draws was 26.96 versus 24.75 in RC1. The ten matched time windows gave 23.70 versus 27.63 with more draws in RC2. Different workloads prevent an FPS conclusion.

## RC3 on Switch, December 12, 2026

- Package hashes matched. Build, BOLT and packaging succeeded. BOLT rewrote the same three functions as RC2. LSFG x2 queued frames at 1280 x 720.
- In frames 3596 and 3608 the 96 x 64 FP10 view was bound later, but the 128 x 128 RGBA8 view had a newer full clear in both cases (write sequences 2572396 vs 2572407 and 2579820 vs 2579866). Keep RGBA8. Copying FP10 would overwrite newer contents. No 0x06 to 0x3F event was captured, so that direction remains unverified. Both 0x20 to 0x24 decisions also retained the later R32F write.
- Across 21 reporting intervals there were zero conflicts in 222,062 pipeline lookups. Fast Draw handled 75.30% of draws. The range cache served 1,792 of 4,017 requests with zero evictions. After the first 100 seconds, slow reads reached 66.1 ms for BSA and 53.3 ms for XMA.
- The 15 intervals with more than 100,000 draws had a median source rate of 23.98 FPS. The ten time-aligned intervals had fewer draws than RC2 and a median of 27.06 FPS. This was a diagnostic run with a different workload.

### RC3 audio follow-up

Audio briefly cut out after loading save 32. The log closed the save at 22:20:33.734 and recorded a 63.8 ms music read at 22:20:34.224, followed by several slow ESM reads. The separate rex_profile.log confirms empty software queues. The cause of the delayed supply is still under investigation.

The separate `Prueba-audio-24` TOML changes only `audio_switch_frames_in_queue` from 20 to 24 (about 107 to 128 ms). The tester reported fewer interruptions but still heard a dropout near 19 FPS. At 19.7 FPS the mixer lacked data on 220 of 1,912 requests in ten seconds. Across the five affected intervals per run, 2,015 of 9,580 requests missed with 20 frames and 650 of 9,552 with 24. These intervals are selected by misses and are not matched workloads. Neither run reported a wake with every hardware buffer released.

The third run confirmed 24 frames with `audio_switch_pump_frames = 2` and logging enabled. For an equal-duration comparison, take eight consecutive 10-second reports starting at the report boundary nearest the final close of save 32, estimated from pump startup. Include reports with zero misses. The mixer lacked data for 2,015/15,360 requests (13.12%) with 20 frames, 650/15,288 (4.25%) with 24, and 172/15,284 (1.13%) with 24 in pairs. The paired run had no misses in the first three of those reports, then 5, 81, 0, 86 and 0. These are request counts, not audible dropout counts. Gameplay and SD timings varied. The paired setting remains under evaluation.

### Audio regression check and camera follow-up

- The tester still heard dropouts during gameplay with logging disabled. There is no event trace for that run. The two archived v1.1 candidate profiles (with and without BOLT) contained no missing requests, but neither establishes a matched save 32 test. A pre-RC1 UAM/EDRAM run on save 32 had 16 misses. RC2 had 7. The RC3 diagnostic alone cannot explain the first occurrence.
- The Switch audio pump is unchanged from v1.1. XMA register dispatch and read caching changed. Compare save 32 with the same actions and audio options (24 blocks in pairs), changing only `fnv_io_stream_reuse`. Keep `log_level = "warn"` for rex_profile.log and disable draw counters in both runs. This isolates stream reuse, not the entire v1.1 change set.
- After RC3 the FOV reader passed host tests against the supplied INI and synthetic input. The menu file writer preserved settings across repeated edits of both old and new TOMLs. Both changed translation units passed Switch syntax checks. Verify all four views after a full restart on hardware before release.

## RC4 and RC5 on Switch

The RC5 BOLT log confirms changes to `memcpy`, `sub_82D3C7A8` and `sub_82683E90`. The release candidate uses the same executable code and UAM-04 cache. Its NACP version is 1.2.0. The public TOML disables diagnostics and LSFG. The test profiles used logging and other graphics settings.

### Mixer scheduling

Both fixed 2x tests used a 24-block target, two blocks per tick and CPU sampling off. RC5 confirmed the TU5 mixer moved from priority 0x3B to 0x3A. Across the four consecutive 10-second reports with the highest miss fraction, the RC4 mixer missed 992 of 7,652 requests and RC5 missed 4 of 7,732. The player heard no breakup in the RC5 ant encounter. These are software requests, not counts of audible dropouts. The fights were not frame-matched.

### Adaptive LSFG

The following medians use 10-second reports after skipping the first 50 seconds of each session. Windows include gameplay and menus. Window queue calls include generated frames but cannot establish display timing.

| GPU budget | Ceiling | Reports | Source FPS | Window queue calls/s |
|---|---|---:|---:|---:|
| 30 ms | 3x | 23 | 24.4 | 50.1 |
| 15 ms | 2x | 42 | 29.15 | 33.85 |
| 15 ms | 2x | 72 | 29.4 | 33.1 |

The tester also changed flow resolution for both 15 ms runs. The comparison does not isolate GPU budget. The longer 30 ms 2x session had no surviving matching queue counters. The tester observed HUD distortion while panning with a 3x ceiling at both 20 and 30 FPS caps. Keep this mode experimental.

## Before publishing

- Repeat the same route from the same save at stock clocks. Keep the frame cap, LSFG and dynamic resolution settings fixed. Change one cache option at a time.
- Compare conflicts per pipeline lookup, frame times and SD reads. Check the new EDRAM write-order messages against any visible defect.
- Test switching controllers while docking and undocking, music transitions, a DLC interior, VATS, hair, the HUD and a fresh save thumbnail.
- Confirm the final shader cache and index match, check PGO, LTO and BOLT logs, disable diagnostic tracing and check that the package excludes Lossless.dll.
