#pragma once
// fnv-nx: no hand-written native exists for this game yet. A hand-written native needs a console profile that shows
// the function in the frame-limiting thread, past the gate in the optimising-functions guide; none has been supplied.
// Only the enum of native kinds is kept here, because src/cpu/banjo_hot_guest.cpp uses it for its own key/state table.
// The native implementations (templates in the base's file) are intentionally absent for FNV.
#include <cstdint>

namespace banjo::hand {

enum : uint32_t {
  kMemcpy = 0,
  kMemset = 1,
  kConstants = 2,
  kFlush = 3,
  kAudioFilter = 4,
  kXAudioMix = 5,
  kMatCopy = 6,
  kMatMul = 7,
  kMatTranslation = 8,
  kMatIdentity = 9,
  kMatCompare = 10,
  kCopyWords = 11,
  kStringHash = 12,
  kVec4Update = 13,
  kMatProduct = 14,
  kVecSet = 15,
  kSphereBox = 16,
  kRotate = 17,
  kTransform = 18,
  kIntegrate = 19,
  kSine = 20,
  kXformChain = 21,
  kBoxTest = 22,
  kXlateMul = 23,
  kNatives = 24
};

}  // namespace banjo::hand
