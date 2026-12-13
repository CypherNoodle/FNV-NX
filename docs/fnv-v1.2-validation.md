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

Audio briefly cut out after loading save 32. The log closed the save at 22:20:33.734 and recorded a 63.8 ms music read at 22:20:34.224, followed by several slow ESM reads. No audio queue depletion measurement is available. The cause remains unconfirmed.

The separate `Prueba-audio-24` TOML changes only `audio_switch_frames_in_queue` from 20 to 24 (about 107 to 128 ms). Repeat the same load with the RC3 NRO and compare dropouts and input-to-sound delay. The 24-frame setting is a test, not a release default.

## Before publishing

- Repeat the same route from the same save at stock clocks. Keep the frame cap, LSFG and dynamic resolution settings fixed. Change one cache option at a time.
- Compare conflicts per pipeline lookup, frame times and SD reads. Check the new EDRAM write-order messages against any visible defect.
- Test switching controllers while docking and undocking, music transitions, a DLC interior, VATS, hair, the HUD and a fresh save thumbnail.
- Confirm the final shader cache and index match, check PGO, LTO and BOLT logs, disable diagnostic tracing and check that the package excludes Lossless.dll.
