# Native LSFG library

Adapted from `Externals/lsfg` in the user-supplied Dolphin-NX checkout. This is the
portable DLL extraction, SPIR-V translation, UAM compilation, shader cache and
compute-graph planning library. NetherSX2's GPU execution is in
`source/deko3d/dk_lsfg.cpp`.

FNV-NX builds this library only with the Switch Deko3D backend. Plume registers its
shader compiler and queues those jobs on the existing 8 MiB UAM worker; frame-generation
shader compilation must never call UAM directly from the game or presentation thread.
The app-specific Deko3D image, dispatch and presentation runtime still needs to be
adapted into Plume.

Original file notices are preserved. Source files marked GPL-3.0-or-later use the
license in `LICENSE.md`; the adapted build integration and UAM bridge retain their
GPL-2.0-or-later notices. No Lossless Scaling DLL is included.

