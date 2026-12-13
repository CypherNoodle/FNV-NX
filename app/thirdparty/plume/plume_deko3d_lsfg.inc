// Adapted from NetherSX2 NX's dk_lsfg.cpp and PalindromicBreadLoaf's native LSFG.
// SPDX-License-Identifier: GPL-3.0-or-later
#include <lsfg/backend/binding.hpp>
#include <lsfg/backend/cache_load.hpp>
#include <lsfg/backend/schedule.hpp>
#include <lsfg/common/dksh.hpp>
#include <lsfg/common/prepare.hpp>
#include <lsfg/common/shader_set.hpp>
#include <lsfg/common/version.hpp>
#include <algorithm>
#include <array>
#include <chrono>
#include <utility>

namespace plume {
void deko3dLog(const char *fmt, ...);
namespace backend = lsfg::backend;
namespace graph = lsfg::graph;

struct Deko3DLsfg {
  Deko3DDevice &device;
  explicit Deko3DLsfg(Deko3DDevice &dev) : device(dev) {}
public:
  graph::Config config;
  lsfg::cache::Loaded cache;
  backend::Schedule schedule;
  backend::Plan plan;
  backend::DescriptorLayout descriptors;
  struct Block {
    Deko3DDevice *device = nullptr;
    DkMemBlock block = nullptr;
    ~Block() { reset(); }
    void reset() {
      if (block) device->destroyBlock(std::exchange(block, nullptr));
    }
    explicit operator bool() const { return block != nullptr; }
    void *cpu() const { return dkMemBlockGetCpuAddr(block); }
    DkGpuAddr gpu() const { return dkMemBlockGetGpuAddr(block); }
  };
  struct Image {
    DkImage image{};
    DkImageView view() const {
      DkImageView result;
      dkImageViewDefaults(&result, &image);
      return result;
    }
  };
  Block code{&device}, image_memory{&device}, descriptor_memory{&device}, uniform_memory{&device};
  static constexpr uint32_t commandBytes = 128u * 1024;
  struct CommandSlot {
    DkMemBlock memory = nullptr;
    DkCmdBuf commands = nullptr;
    DkFence fence{};
    bool submitted = false;
  };
  std::array<CommandSlot, 6> commands{};
  uint32_t commandIndex = 0;
  std::chrono::steady_clock::time_point lastPresent{};
  double frameMs = 0;
  unsigned adaptiveTarget = 0, extraFrames = 0;
  double remainder = 0.5;
  unsigned cadenceSamples = 0;
  bool failed = false;
  ~Deko3DLsfg() {
    // The swapchain idles the queue before releasing the session.
    for (const auto &slot : commands) {
      if (slot.commands) dkCmdBufDestroy(slot.commands);
      if (slot.memory) device.destroyBlock(slot.memory);
    }
  }

  bool makeBlock(Block &block, uint64_t bytes, uint32_t flags) {
    if (!bytes || bytes > UINT32_MAX - DK_MEMBLOCK_ALIGNMENT) return false;
    block.block = device.makeBlock(uint32_t(bytes), flags, "LSFG");
    return bool(block);
  }
  std::vector<DkShader> shaders;
  std::vector<Image> images;
  std::vector<uint8_t> hazards;
  std::vector<bool> presentationOnly;
  unsigned frame = 0, warmup = 0, generated = UINT32_MAX;
  uint32_t width = 0, height = 0;

  bool load_shaders() {
    backend::Arena arena;
    std::vector<uint32_t> offsets;
    for (const auto &pass : cache.passes) {
      lsfg::dksh::FileHeader header;
      memcpy(&header, pass.dksh.data(), sizeof(header));
      offsets.push_back(arena.place(header.code_size + DK_SHADER_CODE_UNUSABLE_SIZE,
                                    DK_SHADER_CODE_ALIGNMENT));
    }
    if (arena.overflowed()) return false;
    if (!makeBlock(code, arena.block_size(), DkMemBlockFlags_CpuUncached |
        DkMemBlockFlags_GpuCached | DkMemBlockFlags_Code)) return false;
    shaders.resize(cache.passes.size());
    for (unsigned i = 0; i < cache.passes.size(); ++i) {
      const auto &pass = cache.passes[i];
      lsfg::dksh::FileHeader header;
      memcpy(&header, pass.dksh.data(), sizeof(header));
      memcpy(static_cast<uint8_t *>(code.cpu()) + offsets[i],
             pass.dksh.data() + header.control_size, header.code_size);
      DkShaderMaker maker;
      dkShaderMakerDefaults(&maker, code.block, offsets[i]);
      maker.control = pass.dksh.data();
      dkShaderInitialize(&shaders[i], &maker);
      if (!dkShaderIsValid(&shaders[i])) return false;
    }
    return true;
  }

  bool allocate(uint32_t w, uint32_t h) {
    images.clear();
    image_memory.reset();
    descriptor_memory.reset();
    uniform_memory.reset();
    width = height = 0;
    const backend::Request request{.config=config, .precision=lsfg::cache::Precision::high,
        .output={w,h}, .memory_budget_bytes=96ull * 1024 * 1024};
    backend::Rejection why;
    if (!backend::accept(cache, request, plan, why)) {
      return false;
    }
    if (plan.max_scratch_bytes_per_warp > device.perWarpScratch ||
        !lsfg::succeeded(backend::describe(cache.graph, descriptors))) return false;

    backend::Arena arena;
    std::vector<DkImageLayout> layouts(plan.images.size());
    std::vector<uint32_t> offsets;
    generated = UINT32_MAX;
    for (unsigned i = 0; i < plan.images.size(); ++i) {
      const auto &image = plan.images[i];
      const DkImageFormat format = image.format == graph::Format::rgba8 ? DkImageFormat_RGBA8_Unorm :
          image.format == graph::Format::r8 ? DkImageFormat_R8_Unorm : DkImageFormat_RGBA16_Float;
      const uint32_t flags = DkImageFlags_UsageLoadStore |
          (image.role == graph::ImageRole::history || image.role == graph::ImageRole::generated ?
              DkImageFlags_Usage2DEngine : 0);
      DkImageLayoutMaker maker;
      dkImageLayoutMakerDefaults(&maker, device.dk);
      maker.format = format;
      maker.flags = flags;
      maker.dimensions[0] = image.extent.width;
      maker.dimensions[1] = image.extent.height;
      dkImageLayoutInitialize(&layouts[i], &maker);
      offsets.push_back(arena.place(dkImageLayoutGetSize(&layouts[i]), dkImageLayoutGetAlignment(&layouts[i])));
      if (image.role == graph::ImageRole::generated && generated == UINT32_MAX) generated = i;
    }
    if (arena.overflowed() || arena.block_size() > request.memory_budget_bytes || generated == UINT32_MAX)
      return false;
    if (!makeBlock(image_memory, arena.block_size(), DkMemBlockFlags_GpuCached |
                   DkMemBlockFlags_Image | DkMemBlockFlags_ZeroFillInit) ||
        !makeBlock(descriptor_memory, uint64_t(descriptors.image_descriptors +
                   backend::sampler_descriptor_count) * sizeof(DkImageDescriptor),
                   DkMemBlockFlags_CpuUncached | DkMemBlockFlags_GpuCached) ||
        (plan.uniform_buffers && !makeBlock(uniform_memory,
            uint64_t(plan.uniform_buffers) * backend::uniform_buffer_stride,
            DkMemBlockFlags_CpuUncached | DkMemBlockFlags_GpuCached))) return false;
    images.resize(plan.images.size());
    auto *table = static_cast<DkImageDescriptor *>(descriptor_memory.cpu());
    for (unsigned i = 0; i < images.size(); ++i) {
      const auto &layout = descriptors.images[i];
      auto &image = images[i];
      dkImageInitialize(&image.image, &layouts[i], image_memory.block, offsets[i]);
      const auto view = image.view();
      if (layout.sampled != backend::no_descriptor)
        dkImageDescriptorInitialize(&table[layout.sampled], &view, false, false);
      if (layout.storage != backend::no_descriptor)
        dkImageDescriptorInitialize(&table[layout.storage], &view, true, false);
    }
    auto *samplers = reinterpret_cast<DkSamplerDescriptor *>(table + descriptors.image_descriptors);
    for (unsigned i = 0; i < backend::sampler_descriptor_count; ++i) {
      DkSampler sampler;
      dkSamplerDefaults(&sampler);
      sampler.minFilter = sampler.magFilter = DkFilter_Linear;
      sampler.mipFilter = DkMipFilter_Linear;
      const bool edge = i == unsigned(graph::Sampler::edge) || i == backend::introduced_sampler;
      for (auto &wrap : sampler.wrapMode) wrap = edge ? DkWrapMode_ClampToEdge : DkWrapMode_ClampToBorder;
      if (i == unsigned(graph::Sampler::border_white))
        for (auto &component : sampler.borderColor) component.value_f = 1.0f;
      dkSamplerDescriptorInitialize(&samplers[i], &sampler);
    }
    for (unsigned i = 0; i < plan.uniform_buffers; ++i) {
      const auto constants = graph::constant_buffer(i, config);
      memcpy(static_cast<uint8_t *>(uniform_memory.cpu()) + i * backend::uniform_buffer_stride,
             &constants, sizeof(constants));
    }
    hazards.assign(images.size(), 0);
    frame = warmup = 0;
    width = w; height = h;

    return true;
  }

  bool warmedUp() const {
    return warmup >= std::max(1u, schedule.warmup_frames);
  }

  void resetHistory() {
    frame = warmup = cadenceSamples = 0;
    lastPresent = {};
    remainder = 0.5;
    extraFrames = 0;
  }

  bool generate(DkCmdBuf commands, const Deko3DTexture &source) {
    const bool ready = warmedUp() && extraFrames != 0;
    const auto src = source.defaultView(), dst = images[frame % graph::history_image_count].view();
    const DkImageRect rect{0,0,0,width,height,1};
    dkCmdBufBarrier(commands, DkBarrier_Full, DkInvalidateFlags_Image);
    dkCmdBufBlitImage(commands, &src, &rect, &dst, &rect, 0, 0);
    if (!warmup) {
      // The first pass needs both source images. Seed them with the same real
      // frame, then run the temporal passes even while presenting real frames.
      const auto previous = images[1].view();
      dkCmdBufBlitImage(commands, &src, &rect, &previous, &rect, 0, 0);
    }
    dkCmdBufBindImageDescriptorSet(commands, descriptor_memory.gpu(), descriptors.image_descriptors);
    dkCmdBufBindSamplerDescriptorSet(commands, descriptor_memory.gpu() +
        descriptors.image_descriptors * sizeof(DkImageDescriptor), backend::sampler_descriptor_count);
    dkCmdBufBarrier(commands, DkBarrier_Full, DkInvalidateFlags_Image | DkInvalidateFlags_Descriptors);
    std::fill(hazards.begin(), hazards.end(), 0);
    // Stage zero retains temporal history. Each following stage independently
    // refines one timestamp. The scheduler validates contiguous stage ranges.
    const auto &last = schedule.stages[adaptiveTarget && !ready ? 0u : extraFrames];
    const unsigned end = last.first + last.count;
    for (unsigned dispatch = 0; dispatch < end; ++dispatch) {
      if (!ready && presentationOnly[dispatch])
        continue;
      backend::DispatchBinding binding;
      if (!lsfg::succeeded(backend::bind(cache, plan, descriptors, dispatch, frame, binding))) {
        failed = true;
        return false;
      }
      bool barrier = false;
      uint32_t invalidate = 0;
      for (unsigned i = 0; i < binding.texture_count; ++i)
        if (hazards[binding.textures[i].image] & 2) { barrier = true; invalidate |= DkInvalidateFlags_Image; }
      for (unsigned i = 0; i < binding.storage_count; ++i)
        if (hazards[binding.storages[i].image]) barrier = true;
      if (barrier) {
        dkCmdBufBarrier(commands, DkBarrier_Primitives, invalidate);
        std::fill(hazards.begin(), hazards.end(), 0);
      }
      std::array<DkResHandle, backend::max_texture_slots> textures{};
      std::array<DkResHandle, backend::max_storage_slots> storages{};
      unsigned texture_slots = 0, storage_slots = 0;
      for (unsigned i = 0; i < binding.texture_count; ++i) {
        const auto &texture = binding.textures[i];
        textures[texture.slot] = dkMakeTextureHandle(texture.descriptor, texture.sampler);
        texture_slots = std::max(texture_slots, texture.slot + 1);
        hazards[texture.image] |= 1;
      }
      for (unsigned i = 0; i < binding.storage_count; ++i) {
        const auto &storage = binding.storages[i];
        storages[storage.slot] = dkMakeImageHandle(storage.descriptor);
        storage_slots = std::max(storage_slots, storage.slot + 1);
        hazards[storage.image] |= 2;
      }
      const DkShader *shader = &shaders[binding.pass];
      dkCmdBufBindShaders(commands, DkStageFlag_Compute, &shader, 1);
      if (texture_slots) dkCmdBufBindTextures(commands, DkStage_Compute, 0, textures.data(), texture_slots);
      if (storage_slots) dkCmdBufBindImages(commands, DkStage_Compute, 0, storages.data(), storage_slots);
      // With a 3x ceiling the first timestamp is 1/3. A single extra
      // frame needs 1/2 instead. Constant buffer zero already holds the
      // midpoint, so no uniforms in flight need to be overwritten.
      if (extraFrames == 1 && config.generated_frames == 2 && binding.uniform_buffer == 1)
        binding.uniform_buffer = 0;
      if (binding.uniform_slot != backend::no_slot)
        dkCmdBufBindUniformBuffer(commands, DkStage_Compute, binding.uniform_slot,
            uniform_memory.gpu() + binding.uniform_buffer * backend::uniform_buffer_stride,
            backend::uniform_buffer_stride);
      dkCmdBufDispatchCompute(commands, binding.groups_x, binding.groups_y, 1);
    }
    dkCmdBufBarrier(commands, DkBarrier_Primitives, DkInvalidateFlags_Image | DkInvalidateFlags_Descriptors);
    frame = (frame + 1) % schedule.cycle;
    if (!ready)
      ++warmup;
    return ready;
  }
  bool prepare(const Deko3DOptions &settings) {
    std::unique_ptr<FILE, decltype(&std::fclose)> file(std::fopen(settings.lsfgDllPath.c_str(), "rb"), &std::fclose);
    if (!file || std::fseek(file.get(), 0, SEEK_END)) return false;
    const long size = std::ftell(file.get());
    if (size <= 0 || size > 64 * 1024 * 1024 || std::fseek(file.get(), 0, SEEK_SET)) return false;
    std::vector<uint8_t> dll(static_cast<size_t>(size));
    if (std::fread(dll.data(), 1, dll.size(), file.get()) != dll.size()) return false;
    file.reset();

    adaptiveTarget = settings.lsfgAdaptive ? settings.lsfgTargetFps : 0;
    config.performance = settings.lsfgPerformance;
    config.generated_frames = settings.lsfgMultiplier == 3 ? 2 : 1;
    config.flow_denominator = settings.lsfgHalfFlow ? 2 : 4;
    lsfg::prepare::Options options;
    options.graph = config;
    const auto key = lsfg::cache::cache_key({dll, lsfg::cache::extractor_version,
        lsfg::version::spirv_cross_revision, lsfg::version::uam_revision,
        options.translation.glsl_version, lsfg::cache::pack_options(lsfg::cache::Precision::high, config),
        lsfg::cache::backend_abi_version});
    const std::string directory = lsfg::cache::directory_for(settings.lsfgCachePath, key);
    if (!lsfg::succeeded(lsfg::cache::read(directory, cache))) {
      deko3dLog("LSFG: preparing shaders from %s", settings.lsfgDllPath.c_str());
      lsfg::prepare::Result result;
      if (!lsfg::succeeded(lsfg::prepare::run(dll, options, result)) ||
          !lsfg::succeeded(lsfg::cache::write(directory, result.contents)) ||
          !lsfg::succeeded(lsfg::cache::read(directory, cache)) ||
          !lsfg::cache::same_modules(cache, result.contents)) return false;
    }
    if (!lsfg::succeeded(graph::build(config, cache.graph))) return false;
    lsfg::cache::describe(cache.header, cache.graph);
    if (!lsfg::succeeded(backend::schedule(cache.graph, schedule)) || !schedule.cycle)
      return false;
    // The validated graph forbids sampling generated images. Confirm that the
    // generate shader writes only those outputs in every frame variant.
    const auto slots = lsfg::shaders::chain_slots();
    presentationOnly.clear();
    for (const auto &dispatch : cache.graph.dispatches) {
      bool outputOnly = slots[dispatch.slot].name == "generate";
      for (unsigned v = 0; outputOnly && v < dispatch.variant_count; ++v) {
        const auto &variant = cache.graph.variants[dispatch.variant_first + v];
        outputOnly = variant.storage_count == 1 &&
            cache.graph.images[cache.graph.bindings[variant.binding_first + variant.texture_count]].role ==
                static_cast<uint8_t>(graph::ImageRole::generated);
      }
      presentationOnly.push_back(outputOnly);
    }
    deko3dLog("LSFG: warmup omits %u presentation-only pass(es) per frame",
             unsigned(std::count(presentationOnly.begin(), presentationOnly.end(), true)));
    return load_shaders();
  }

  bool canInterpolate() {
    const auto now = std::chrono::steady_clock::now();
    const double elapsed = std::chrono::duration<double, std::milli>(now - lastPresent).count();
    lastPresent = now;
    extraFrames = config.generated_frames;
    if (adaptiveTarget) {
      // Never repay loading pauses with a burst of synthetic frames.
      if (elapsed < 4.0 || elapsed > 100.0) {
        resetHistory();
        lastPresent = now;
        return false;
      }
      frameMs = cadenceSamples ? (7.0 * frameMs + elapsed) / 8.0 : elapsed;
      if (cadenceSamples < 8) ++cadenceSamples;
      const double ratio = frameMs * adaptiveTarget / 1000.0;
      // Avoid repeatedly warming the GPU for sub-percent timing jitter.
      if (cadenceSamples < 8 || ratio <= (warmup ? 1.002 : 1.01)) {
        frame = warmup = extraFrames = 0;
        remainder = 0.5;
        return false;
      }
      extraFrames = 0;
      if (warmedUp()) {
        // Each real frame consumes one output slot. Carry only the fractional
        // demand across pairs (e.g. one midpoint every two pairs at 20 -> 30).
        remainder += std::min(double(config.generated_frames), ratio - 1.0);
        extraFrames = std::min(unsigned(config.generated_frames), static_cast<unsigned>(remainder));
        remainder -= extraFrames;
      }
      return true;
    }
    const double target = config.generated_frames == 2 ? 50.0 : 1000.0 / 30.0;
    // A single missed source frame invalidates the temporal pair even if
    // the average still looks good.
    if (elapsed < target * 0.75 || elapsed > target * 1.26) {
      frame = warmup = cadenceSamples = 0;
      return false;
    }
    frameMs = cadenceSamples ? 0.875 * frameMs + 0.125 * elapsed : elapsed;
    if (cadenceSamples < 12) ++cadenceSamples;
    const bool eligible = cadenceSamples >= 8 && frameMs >= target * 0.84 && frameMs <= target * 1.14;
    if (!eligible) frame = warmup = 0;
    return eligible;
  }

  CommandSlot *begin() {
    auto &slot = commands[commandIndex];
    commandIndex = (commandIndex + 1) % (config.generated_frames == 2 ? commands.size() : 3);
    if (slot.submitted && dkFenceWait(&slot.fence, 0) != DkResult_Success) {
      return nullptr;
    }
    if (!slot.memory) {
      slot.memory = device.makeBlock(commandBytes, DkMemBlockFlags_CpuUncached | DkMemBlockFlags_GpuCached,
                                     "LSFG commands");
      if (!slot.memory) { failed = true; return nullptr; }
      DkCmdBufMaker maker;
      dkCmdBufMakerDefaults(&maker, device.dk);
      slot.commands = dkCmdBufCreate(&maker);
      if (!slot.commands) { failed = true; return nullptr; }
    }
    dkCmdBufClear(slot.commands);
    dkCmdBufAddMemory(slot.commands, slot.memory, 0, commandBytes);
    return &slot;
  }

  void submit(CommandSlot &slot) {
    dkCmdBufSignalFence(slot.commands, &slot.fence, false);
    dkQueueSubmitCommands(device.queue, dkCmdBufFinishList(slot.commands));
    slot.submitted = true;
  }
};
}
