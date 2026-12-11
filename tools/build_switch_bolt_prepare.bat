@echo off
rem Dedicated GCC PGO + LTO build that preserves an unstripped ELF for an experimental BOLT pass.
rem Output: app\out\fnv-bolt-pgo-use\fnv.nro and fnv.bolt-input.elf.
setlocal
set "ROOT=%~dp0.."
set "BUILD_DIR=%ROOT%\app\out\fnv-bolt-pgo-use"
set "IN_PLACE=ON"
set CMAKE_EXTRA=-DBANJO_PGO=use -DBANJO_SWITCH_LTO=ON -DBANJO_RENUT_RELEASE_SHADERS=ON -DBANJO_SWITCH_BOLT_PREPARE=ON -DBANJO_PGO_DIR_IN_PLACE=%ROOT%/out/fnv-tu5-pgo-inplace -DREXGLUE_SWITCH_NVK_SDK=%ROOT%/out/nvk_stub -DCMAKE_MAKE_PROGRAM=C:/BuildTools/VS2026/Common7/IDE/CommonExtensions/Microsoft/CMake/Ninja/ninja.exe -DPYTHON_EXECUTABLE="C:/Program Files/Python314/python.exe" -DPython3_EXECUTABLE="C:/Program Files/Python314/python.exe"
set "NVK_SDK=%ROOT%\out\nvk_stub"
rem Prefer the installed VS2026 CMake/Ninja; build_switch.bat still supports the older location too.
set "VSROOT=C:\BuildTools\VS2026"
set "PATH=C:\Program Files\Python314;%VSROOT%\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin;%VSROOT%\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja;%PATH%"

if not exist "%ROOT%\out\fnv-tu5-pgo-inplace\*.gcda" (
  echo ERROR: no in-place GCC PGO profile was found in "%ROOT%\out\fnv-tu5-pgo-inplace".
  exit /b 1
)

if exist "%BUILD_DIR%\CMakeCache.txt" (
  findstr /x /c:"BANJO_SWITCH_BOLT_PREPARE:BOOL=ON" "%BUILD_DIR%\CMakeCache.txt" >nul || (
    echo ERROR: this build directory was configured without BOLT preparation.
    echo Use a fresh app\out\fnv-bolt-pgo-use directory or remove its CMakeCache.txt yourself.
    exit /b 1
  )
)

call "%~dp0build_switch.bat" %*
if errorlevel 1 exit /b %errorlevel%

if not exist "%BUILD_DIR%\fnv.bolt-input.elf" (
  echo ERROR: build completed without the expected unstripped BOLT input ELF.
  exit /b 1
)
echo BOLT-ready ELF: "%BUILD_DIR%\fnv.bolt-input.elf"
echo Normal NRO:     "%BUILD_DIR%\fnv.nro"
