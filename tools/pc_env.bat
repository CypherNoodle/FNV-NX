@echo off
rem Sets up the Windows host toolchain for building ReXGlue projects:
rem   - MSVC 14.5x headers/libs + Windows SDK (VS 2026 Build Tools, vcvars64)
rem   - VS-bundled CMake and Ninja (never the MSYS2 cmake: it mangles Windows paths)
rem   - MSYS2 clang driving the MSVC ABI (-target x86_64-pc-windows-msvc), linked with lld-link
rem Usage: call tools\pc_env.bat, then run cmake with %REX_CMAKE_COMPILERS%.
rem fnv-nx: the base pointed at VS 18 and C:\Python314; this PC has VS 2026 under C:\BuildTools and Python 3.14
rem under Program Files. Paths are machine-local and are not game data.
set "VSROOT=C:\BuildTools\VS2026"
call "%VSROOT%\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
set "PATH=%VSROOT%\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin;%VSROOT%\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja;%PATH%"
set "PATH=C:\Program Files\Python314;%PATH%"
set "LLVM_BIN=C:/devkitPro/msys2/clang64/bin"
set REX_CMAKE_COMPILERS=-DCMAKE_C_COMPILER=%LLVM_BIN%/clang.exe -DCMAKE_CXX_COMPILER=%LLVM_BIN%/clang++.exe -DCMAKE_C_COMPILER_TARGET=x86_64-pc-windows-msvc -DCMAKE_CXX_COMPILER_TARGET=x86_64-pc-windows-msvc -DCMAKE_LINKER_TYPE=LLD -DCMAKE_RC_COMPILER=%LLVM_BIN%/llvm-rc.exe -DCMAKE_AR=%LLVM_BIN%/llvm-ar.exe "-DCMAKE_C_FLAGS=-march=x86-64-v2" "-DCMAKE_CXX_FLAGS=-march=x86-64-v2" -DPYTHON_EXECUTABLE="C:/Program Files/Python314/python.exe" -DPython3_EXECUTABLE="C:/Program Files/Python314/python.exe"
rem The code generator writes the loaded game image here (tools\post_codegen.py). Game data: never committed.
set "REXGLUE_DUMP_IMAGE=%~dp0..\out\renut_image.bin"
