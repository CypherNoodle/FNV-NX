#include <atomic>
#include <bit>

#include <rex/cvar.h>
#include <rex/input/input_system.h>
#include <rex/logging.h>
#include <rex/ppc.h>
#include <rex/runtime.h>

#include "renut_engine/gpu/banjo_renut_select.h"
#include "renut_engine/gpu/d3d/d3d_native.h"
#include "renut_engine/gpu/guest/guest_memory.h"

REXCVAR_DECLARE(bool, fnv_diag_vats_input);

namespace {
constexpr u32 kTu5VatsController = 0x8303E140;
constexpr u32 kLimbRefreshState = 3;
}  // namespace

void fnvAnswerVatsOcclusion(PPCRegister& query) {
    if (!banjo::renut_gpu::Active())
        return;
    const auto* state = renut::gpu::GuestPtr<const be_u32>(kTu5VatsController + 8);
    if (u32(*state) == kLimbRefreshState)
        renut::gpu::native::AnswerOcclusionQuery(query.u32);
}

void fnvTraceVatsProjection(PPCRegister& stack) {
    if (!REXCVAR_GET(fnv_diag_vats_input))
        return;
    static std::atomic_uint32_t samples{0};
    if (samples.fetch_add(1, std::memory_order_relaxed) >= 48)
        return;
    const auto* words = renut::gpu::GuestPtr<const be_u32>(stack.u32 + 80);
    if (!words)
        return;
    const auto as_float = [words](size_t offset) {
        return std::bit_cast<float>(u32(words[offset]));
    };
    REXLOG_INFO("[fnv vats projection] screen {},{} world {},{},{}",
                as_float(0), as_float(1), as_float(2), as_float(3), as_float(4));
}

void fnvTraceVatsLimbValidation(PPCRegister& limb, PPCRegister& screen_y) {
    if (!REXCVAR_GET(fnv_diag_vats_input))
        return;
    static std::atomic_uint32_t samples{0};
    if (samples.fetch_add(1, std::memory_order_relaxed) >= 96)
        return;
    const auto* x = renut::gpu::GuestPtr<const be_u32>(limb.u32);
    const auto* y = renut::gpu::GuestPtr<const be_u32>(screen_y.u32);
    const auto* flags = renut::gpu::GuestPtr<const u8>(limb.u32 + 44);
    if (!x || !y || !flags)
        return;
    REXLOG_INFO("[fnv vats validation] limb {:08X} screen {},{} flags {:02X}/{:02X}/{:02X}/{:02X}",
                limb.u32, std::bit_cast<float>(u32(*x)), std::bit_cast<float>(u32(*y)),
                flags[0], flags[1], flags[2], flags[3]);
}

bool fnvCancelVatsDuringLimbRefresh(PPCRegister& controller, PPCRegister& menu) {
    using rex::X_RESULT;
    constexpr u32 kTu5VatsMenu = 0x83083E88;
    if (controller.u32 != kTu5VatsController || !menu.u32)
        return false;
    const auto* active_menu = renut::gpu::GuestPtr<const be_u32>(kTu5VatsMenu);
    const auto* state = renut::gpu::GuestPtr<const be_u32>(controller.u32 + 8);
    const auto* closing = renut::gpu::GuestPtr<const u8>(menu.u32 + 251);
    if (u32(*active_menu) != menu.u32 || u32(*state) != kLimbRefreshState || *closing)
        return false;

    auto* input = static_cast<rex::input::InputSystem*>(rex::Runtime::instance()->input_system());
    rex::input::X_INPUT_STATE pad{};
    if (!input || input->GetState(0, &pad) != X_ERROR_SUCCESS ||
        !(u16(pad.gamepad.buttons) & rex::input::X_INPUT_GAMEPAD_B))
        return false;
    if (REXCVAR_GET(fnv_diag_vats_input))
        REXLOG_INFO("[fnv vats cancel] B requested the original VATS teardown during limb refresh");
    return true;
}

void fnvTraceVatsLimbRefresh(PPCRegister& stack, PPCRegister& limb, PPCRegister& visible) {
    if (!REXCVAR_GET(fnv_diag_vats_input))
        return;
    static std::atomic_uint32_t samples{0};
    if (samples.fetch_add(1, std::memory_order_relaxed) >= 96)
        return;
    const auto* screen = renut::gpu::GuestPtr<const be_u32>(stack.u32 + 80);
    REXLOG_INFO("[fnv vats refresh] limb {:08X} screen {},{} visible {}",
                limb.u32, std::bit_cast<float>(u32(screen[0])),
                std::bit_cast<float>(u32(screen[1])), visible.u32);
}
