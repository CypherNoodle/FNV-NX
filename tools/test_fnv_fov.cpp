#include "../sdk/src/filesystem/devices/fnv_fov.h"
#include <cassert>
#include <fstream>
#include <iterator>
#include <vector>

int main(int argc, char** argv) {
  std::string ini = "[Display]\r\nfDefaultFOV=85.0000\r\nfDefault1stPersonFOV=65.0000\r\n"
                    "fPipboy1stPersonFOV=50.0\r\n[RenderedTerminal]\r\nfRenderedTerminalFOV=0.15";
  if (argc == 2) {
    std::ifstream file(argv[1], std::ios::binary);
    assert(file);
    ini.assign(std::istreambuf_iterator<char>(file), {});
  }
  std::vector<uint8_t> bytes(ini.begin(), ini.end());
  assert(!fnv_fov::Apply(bytes, {-1, -1, -1, -1}));
  assert(!fnv_fov::Apply(bytes, {59, 101, 0, 0.26}));
  assert(std::string(bytes.begin(), bytes.end()) == ini);
  assert(fnv_fov::Apply(bytes, {105, 80, 60, 0.19}));
  assert(bytes.size() == ini.size());
  const std::string changed(bytes.begin(), bytes.end());
  for (auto s : {"fDefaultFOV=105.000", "fDefault1stPersonFOV=80.0000",
                 "fPipboy1stPersonFOV=60.0", "fRenderedTerminalFOV=0.19"})
    assert(changed.find(s) != std::string::npos);
  for (size_t chunk : {1, 7, 512, 16384, 65536}) {
    std::vector<uint8_t> dest(chunk);
    std::string result;
    while (auto count = fnv_fov::Read(bytes, result.size(), dest))
      result.append(dest.begin(), dest.begin() + count);
    assert(result == changed);
    assert(!fnv_fov::Read(bytes, SIZE_MAX, dest));
  }
  std::string edge = "[Other]\nfDefaultFOV=85.0\n[display]\n;fDefaultFOV=85.0\n"
                     "FDEFAULTFOV = 85.0 ; keep\nfDefaultFOV=bad\nfRenderedTerminalFOV=0.15";
  bytes.assign(edge.begin(), edge.end());
  assert(fnv_fov::Apply(bytes, {90, -1, -1, 0.20}));
  edge.replace(edge.find("= 85.0"), 6, "= 90.0");
  assert(std::string(bytes.begin(), bytes.end()) == edge);
}
