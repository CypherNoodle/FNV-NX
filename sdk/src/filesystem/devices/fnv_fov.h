#pragma once

#include <algorithm>
#include <array>
#include <charconv>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <span>
#include <string>
#include <string_view>

namespace fnv_fov {
inline bool Equal(std::string_view a, std::string_view b) {
  auto lower = [](char c) { return c >= 'A' && c <= 'Z' ? c + 32 : int(c); };
  return std::equal(a.begin(), a.end(), b.begin(), b.end(),
                    [&](char x, char y) { return lower(x) == lower(y); });
}

inline std::string_view Trim(std::string_view s) {
  const auto start = s.find_first_not_of(" \t\r");
  return start == s.npos ? std::string_view{} : s.substr(start, s.find_last_not_of(" \t\r") - start + 1);
}

// Only replace numeric tokens that fit their existing slot. Leave comments,
// unrelated sections and unsupported encodings untouched.
inline bool Apply(std::span<uint8_t> bytes, const std::array<double, 4>& values,
                  int distance_percent = 100) {
  constexpr std::string_view keys[] = {"fDefaultFOV", "fDefault1stPersonFOV",
                                       "fPipboy1stPersonFOV", "fRenderedTerminalFOV"};
  constexpr double lo[] = {60, 45, 35, 0.10}, hi[] = {110, 100, 80, 0.25};
  auto* data = reinterpret_cast<char*>(bytes.data());
  std::string_view text(data, bytes.size()), section;
  if (text.starts_with("\xEF\xBB\xBF")) text.remove_prefix(3);
  bool changed = false;
  while (!text.empty()) {
    const auto end = text.find('\n');
    auto line = text.substr(0, end);
    text.remove_prefix(end == text.npos ? text.size() : end + 1);
    line = Trim(line.substr(0, line.find_first_of(";#")));
    if (line.starts_with('[')) {
      section = line.ends_with(']') ? Trim(line.substr(1, line.size() - 2)) : std::string_view{};
      continue;
    }
    const auto eq = line.find('=');
    if (eq == line.npos) continue;
    const auto key = Trim(line.substr(0, eq));
    const auto token = Trim(line.substr(eq + 1));
    if (token.empty() || token.find_first_not_of("0123456789.") != token.npos ||
        token.find('.') != token.rfind('.') || token == ".") continue;
    // Scale the player's own distances. Leave streaming cells, actor AI,
    // terrain allocation and the camera clipping planes untouched.
    if (distance_percent != 100 && distance_percent >= 50 && distance_percent <= 125 &&
        ((Equal(section, "LOD") && Equal(key, "fDistanceMultiplier")) ||
         (Equal(section, "DistantLOD") && Equal(key, "fFadeDistance")) ||
         (Equal(section, "Grass") && (Equal(key, "fGrassEndDistance") ||
                                      Equal(key, "fGrassStartFadeDistance"))))) {
      double original = 0;
      const auto end_ptr = token.data() + token.size();
      const auto result = std::from_chars(token.data(), end_ptr, original, std::chars_format::fixed);
      if (result.ec != std::errc{} || result.ptr != end_ptr || !(original > 0)) continue;
      const double scaled = original * (distance_percent / 100.0);
      if (!std::isfinite(scaled)) continue;
      char field[48];
      const auto written = std::to_chars(field, field + sizeof(field), scaled, std::chars_format::fixed, 3);
      if (written.ec != std::errc{}) continue;
      std::string value(field, written.ptr);
      while (value.back() == '0') value.pop_back();
      if (value.back() == '.') value.pop_back();
      if (value == "0" || value.size() > token.size()) continue;
      value.resize(token.size(), value.find('.') == value.npos ? ' ' : '0');
      std::memcpy(data + (token.data() - data), value.data(), value.size());
      changed = true;
      continue;
    }
    for (size_t i = 0; i < values.size(); ++i) {
      if (!Equal(key, keys[i]) || !Equal(section, i == 3 ? "RenderedTerminal" : "Display")) continue;
      const double v = values[i];
      if (!std::isfinite(v) || v < lo[i] || v > hi[i]) continue;
      const int hundredths = int(std::round(v * 100));
      std::string value = std::to_string(hundredths / 100);
      if (hundredths % 100) {
        value += '.';
        value += char('0' + hundredths / 10 % 10);
        if (hundredths % 10) value += char('0' + hundredths % 10);
      }
      if (value.size() > token.size()) continue;
      if (value.find('.') == value.npos && token.size() >= value.size() + 2) value += ".0";
      value.resize(token.size(), value.find('.') == value.npos ? ' ' : '0');
      std::memcpy(data + (token.data() - data), value.data(), value.size());
      changed = true;
    }
  }
  return changed;
}

inline size_t Read(std::span<const uint8_t> bytes, size_t offset, std::span<uint8_t> dest) {
  if (offset >= bytes.size() || dest.empty()) return 0;
  const size_t n = std::min(bytes.size() - offset, dest.size());
  std::memcpy(dest.data(), bytes.data() + offset, n);
  return n;
}
}  // namespace fnv_fov
