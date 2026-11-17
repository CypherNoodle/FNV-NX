@echo off
rem fnv-nx: build a host tool from this repo's own build directory.
call "%~dp0pc_env.bat" || exit /b 1
cmake --build "%~dp0..\out\host" --target %1 -j 14
