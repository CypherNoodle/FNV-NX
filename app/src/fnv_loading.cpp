#include <atomic>

#include <rex/ppc.h>

namespace {
std::atomic<bool> loading_dispatcher_ready{false};
}

void fnvPublishLoadingDispatcher(PPCRegister& object) {
  loading_dispatcher_ready.store(object.u32 != 0, std::memory_order_release);
}

void fnvUnpublishLoadingDispatcher() {
  loading_dispatcher_ready.store(false, std::memory_order_release);
}

bool fnvDeferLoadingFrame() {
  // The worker retries on its next 50 ms tick. Without a dispatcher the
  // draw would enqueue through a null object at 0x825E9E00.
  return !loading_dispatcher_ready.load(std::memory_order_acquire);
}
