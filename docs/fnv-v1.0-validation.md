# FNV-NX v1.0 validation

Reviewed on December 4, 2026. This record covers the published TU5 release, its two NROs and the audited web installer. The game target is Title ID `425307E0`, Media ID `4AC955AA`, and Title Update 5 (`0.0.5.3`). [Release v1.0](https://github.com/CypherNoodle/FNV-NX/releases/tag/v1.0)

| Component | Status | Evidence |
| --- | --- | --- |
| Reference PGO NRO and optimized shaders | Validated for the reported Switch test | The tester confirmed the optimized revision worked on hardware. The audit rechecked the reference NRO SHA-256 and the active cache entries. |
| Installer PGO NRO and generated cache | Validated in Ryujinx | The runtime accepted 614 external shaders and five embedded shaders, loaded 7,578 DKSH records through the index, applied TU5 and presented frames. |
| PC Vulkan TU5 build | Existing smoke test reviewed | The retained Windows log confirms TU5, Vulkan rendering and loading the Goodsprings save. |
| SD package | Validated end to end | A fresh ZIP64 from the audited installer contains 183 entries, including six DLC packages. Every CRC passed and all runtime and shader files matched their inputs byte for byte. |
| Installer input validation | Validated with both build kits | The tests accept the reference and installer caches and reject a malformed manifest, a missing game file or TU5 file, an invalid DLC package, a truncated cache index, and a mismatched boundary record. A cache with an appended record still accepts its matching prefix index. |

The installer audit is in [commit `89ebdc4`](https://github.com/CypherNoodle/FNV-NX-installer/commit/89ebdc47f4afe85fde93fd97d3fd5e358e90382d). The public page uses the build-folder workflow. The automatic shader-generation flow was tested with a local release manifest and the installer PGO NRO.

## Artifact identifiers

| Artifact | SHA-256 |
| --- | --- |
| Reference `fnv.nro` | `c79e85ec985255c7fb872cd72e60b7bcfee698db5444d651e22e197fdd1add64` |
| Installer `fnv.nro` | `8c447726ecdf8dcb0562c6b9233583c1975203f6a9a97ea1c9e31518854a6778` |
| `FNV-NX-v1.0-installer-runtime.zip` | `849c95111e5bcca64c265cf7dfbba56d72a61200cdab3cf8a69eb3563e9f3174` |

## Remaining work

- Test the installer-generated cache on physical Switch. Use the armor equip and walk toward Victor's house for direct comparisons with the tested reference cache.
- Investigate the save thumbnails and Victor's intermittent display. The release smoke tests did not establish fixes for either issue.
- Address the Switch LTO warnings. The SDK and Plume use Vulkan header revisions 357 and 335, and the linker reported inconsistent enum definitions. GCC also reported a bounds warning in the vendored PNG transparency parser. Neither warning caused a failure during the recorded smoke tests.
- Measure frame pacing with the same saves and settings on Switch. The validation establishes startup and package compatibility within the tested scope.
