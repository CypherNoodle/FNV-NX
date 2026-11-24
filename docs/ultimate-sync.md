# Ultimate base sync record

Status: **base tree imported; no FNV game code grafted yet**. The worktree is now on the ultimate base snapshot plus the
planning documents. No code generation, build, console or emulator run has been performed for the rebase.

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
| Base snapshot commit in this branch | `85c4bf4d95e544540a538c8cddcbad5da6781262` |
| Imported tree | `556de1bf555abcd49e64437ab598e8a0ab8fb97d` |

The base snapshot commit's tree is the upstream tree exactly. It is not a merge with the old port tree. The planning
documents were restored in a separate commit after the snapshot, so the base commit itself remains byte-for-byte
identical to `680dee40`.

## Verification performed at import

1. `git -C <upstream clone> rev-parse HEAD` returned `680dee40e2743782f9384b53e0bc052a137c43cc`.
2. The upstream clone is a shallow root, so a direct `git fetch` of that SHA is refused. Its objects were already present
   in the worktree repository's shared object store (same pack), so no copy or modification of the read-only clone was
   needed.
3. `git read-tree --reset -u 556de1bf555abcd49e64437ab598e8a0ab8fb97d` replaced the tracked tree and working tree.
4. `git write-tree` before the commit and `git show -s --format=%T HEAD` after it both returned
   `556de1bf555abcd49e64437ab598e8a0ab8fb97d`.
5. `git ls-files -s` in the committed worktree and in the upstream clone both have 24,255 entries, with identical sorted
   lines. This includes the base's tracked PGO `.gcda` files and the generated FFmpeg headers that a plain copy plus
   `git add -A` would have lost past `.gitignore`.
6. `git status` was clean immediately after the base commit. The restored planning docs are a distinct graft of FNV
   documentation, not a change to the base snapshot.

## Known tree sizes

Counts are from tracked files (`git ls-files`) in the three checkpoints:

| Tree | Tracked files |
|---|---:|
| FNV-NX port at `41381453` | 23,268 |
| Old local base at `dcd7e290` | not used for the rebase; only the comparison source |
| Target upstream base at `680dee40` | 24,255 |
| Imported snapshot at `85c4bf4d` | 24,255 |

Name inventories are in the gitignored sibling `out/rebase-inventory/`. They were generated from blob hashes, not from
working-tree state or ambiguous directory prefixes. The earlier name-status comparison that reported no overlap was
discarded.

## Later base ports

Wait for a newer upstream commit, then bring it in with:

```text
tools/ult_port_sync.py --range 680dee40e2743782f9384b53e0bc052a137c43cc..<new base commit>
```

Do not run that tool while FNV graft commits are still being prepared, and never push this branch.
