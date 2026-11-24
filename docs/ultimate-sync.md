# Ultimate base sync record

Status: **planned, not imported**. This document records which upstream tree the future rebase must use. The worktree
still contains the FNV-NX port branch plus the planning documents; no base tree has been copied over it yet.

## Selected base

| Item | Value |
|---|---|
| Upstream | `renut_nx_ultimate_base` |
| Commit | `680dee40e2743782f9384b53e0bc052a137c43cc` |
| Short description | `Ports 282-283: blur-nx's boot-crash work (GPU pin / mapping retries and abort reports, audout's refused buffers)` |
| Date seen in the upstream log | 2026-11-24 |
| Local read-only clone | sibling `out/ultimate-base-upstream` |
| Old base used by the original port | `dcd7e2907a7ce84d9cfcf28e657d96624aa69d45` (local copy, 2026-11-03) |
| Port checkpoint being preserved | `41381453daccea52aee07f6d985742edb3e991e5` |
| Planning branch | `ultimate-rebase-plan` |

The target base is read-only for planning. The rebase must not merge FNV's old base files into it. When execution is
authorised, the worktree starts from this exact base tree and only the verified FNV-specific pieces listed in
`docs/ultimate-rebase-plan.md` are grafted back.

## Known tree sizes

Counts are from tracked files (`git ls-files`) in the three checkpoints:

| Tree | Tracked files |
|---|---:|
| FNV-NX port at `41381453` | 23,268 |
| Old local base at `dcd7e290` | not used for the rebase; only the comparison source |
| Target upstream base at `680dee40` | 24,255 |

Name inventories are in the gitignored sibling `out/rebase-inventory/`. They were generated from blob hashes, not from
working-tree state or ambiguous directory prefixes. The earlier name-status comparison that reported no overlap was
discarded.

## Verification to perform at import time

These steps belong to execution, not to this planning commit:

1. Confirm `git -C <upstream clone> rev-parse HEAD` is still `680dee40e2743782f9384b53e0bc052a137c43cc`.
2. Replace the worktree's tracked tree with that upstream tree and commit it as the base snapshot.
3. Compare the committed `git ls-files` against `git -C <upstream clone> ls-files`, including files that the base tracks
   past an ignore rule.
4. Update this document with the import commit and the result of that comparison.
5. Use `tools/ult_port_sync.py --range 680dee40..<new base commit>` only for later base ports.

Until those steps are done, this file is a checkpoint record and not proof that the base has been imported.
