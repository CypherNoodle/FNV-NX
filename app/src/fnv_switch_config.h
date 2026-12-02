#pragma once

#if REX_PLATFORM_SWITCH
#include <filesystem>
#include <rex/filesystem.h>

inline std::filesystem::path FnvSwitchConfigPath() {
    const auto folder = rex::filesystem::GetExecutableFolder();
    const auto config = folder / "fnv.toml";
    const auto legacy = folder / "renut.toml";
    std::error_code error;
    if (!std::filesystem::exists(config, error) &&
        std::filesystem::is_regular_file(legacy, error)) {
        return legacy;
    }
    return config;
}
#endif
