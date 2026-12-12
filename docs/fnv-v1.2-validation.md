# FNV-NX v1.2 validation

## RC1 on Switch

- Switch testing of RC1 confirmed that VATS, hair and the HUD looked correct. Controller transitions, audio and DLC interiors still need explicit confirmation.
- In the control run with target rechecks disabled, the renderer logged an unsupported EDRAM view pair (0x20 to 0x24). No visual defect was reported. A newer binding alone does not establish which surface contains the last write.
- RC1 used Fast Draw for 75.59% of draws versus 4.75% in the control run. Pipeline cache conflicts increased. The routes differed, so these results do not establish an FPS gain.
- RC1 applied BOLT to `memcpy`, `sub_82D3C7A8` and `sub_82683E90`. Verify the final build log before reporting coverage. The existing GCC profile predates some renderer changes.
- The UAM-04 test cache includes 64 further shader variants with improved static metrics over UAM-03. The cache check covered 8,243 entries. Measured FPS varied between runs. Final shader selection is pending.

## RC2 changes awaiting hardware testing

- Fast Draw can retain four render states per hash and probe four pipeline slots on a miss. The pipeline table still holds 4,096 entries. Each hit checks the full inputs, generation and provisional status. Set `fnv_pipeline_four_way = false` to compare with the earlier lookup policy.
- The EDRAM diagnostic now distinguishes a recent binding from a newer write for RGBA16F and R32F views. It reports dimensions, addresses and write order when the RGBA16F view is newer. Cross-format reinterpretation remains unsupported.
- Reuse overlapping XMA bytes when sliding the read window. Small read-only host archive requests can share aligned pages of up to 32 KiB for Fallout - Sound.bsa and 64 KiB for other BSA files. Set `fnv_io_stream_reuse = false` to compare with the RC1 read policy.

## Before publishing

- Repeat the same route from the same save at stock clocks. Keep the frame cap, LSFG and dynamic resolution settings fixed. Change one cache option at a time.
- Compare conflicts per pipeline lookup, frame times and SD reads. Check the new EDRAM write-order messages against any visible defect.
- Test switching controllers while docking and undocking, music transitions, a DLC interior, VATS, hair, the HUD and a fresh save thumbnail.
- Confirm the final shader cache and index match, check PGO, LTO and BOLT logs, disable diagnostic tracing and check that the package excludes Lossless.dll.
