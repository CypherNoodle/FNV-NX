@echo off
rem Configure and build the Windows app against the port's SDK.
rem Usage: tools\build_pc.bat [extra cmake --build args]
rem   BUILD_DIR (env) defaults to app\out\pc; REXSDK_DIR defaults to sdk.
rem   RENUT=OFF or HOOKS=0 opt out for a diagnostic comparison. Both are enabled by default.
setlocal
call "%~dp0pc_env.bat" || exit /b 1
set "ROOT=%~dp0.."
if "%BUILD_DIR%"=="" set "BUILD_DIR=%ROOT%\app\out\pc"
if "%REXSDK_DIR%"=="" set "REXSDK_DIR=%ROOT%\sdk"
if not defined RENUT set "RENUT=ON"
if not defined HOOKS set "HOOKS=1"
cmake -S "%ROOT%\app" -B "%BUILD_DIR%" -G Ninja -DCMAKE_BUILD_TYPE=Release %REX_CMAKE_COMPILERS% -DREXGLUE_ENABLE_TRACY=OFF -DREXGLUE_USE_D3D12=ON -DREXGLUE_USE_VULKAN=ON "-DREXSDK_DIR=%REXSDK_DIR%" -DBANJO_RENUT_RENDERER=%RENUT% -DKATAMARI_RENUT_HOOKS=%HOOKS% || exit /b 1
cmake --build "%BUILD_DIR%" -j 14 %*
