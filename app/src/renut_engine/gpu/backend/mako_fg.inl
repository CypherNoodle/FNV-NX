// Included by lsfg_present.cpp inside its Deko3D-only namespace.
// MAKO FG by Eugenio Segala, V1.33. The separate non-commercial model kit
// contains the transport kernel (including its learned mixture) and weights.
// Motion search is native to FNV-NX. No desktop runtime or LSFG cache is used.
struct MakoFG {
  const int mode, scale;
  const uint32_t w, h, gx, gy, plane, flow_bytes, mask_bytes;
  static constexpr uint32_t kCPU = DkMemBlockFlags_CpuUncached | DkMemBlockFlags_GpuCached;
  static constexpr uint32_t kGPU = DkMemBlockFlags_GpuCached | DkMemBlockFlags_ZeroFillInit;
  static constexpr uint32_t kStride = DK_UNIFORM_BUF_ALIGNMENT;
  static constexpr uint32_t kParams = 6;
  static_assert(kStride >= 36);
  std::unique_ptr<Block> code[2], descriptors, sampler, uniforms, weights, auxiliary, motion, mask;
  DkShader shader[2]{};

  static std::vector<uint8_t> Read(const char* name, size_t limit) {
    const std::string path = PortFolder() + "/mako-fg/" + name;
    std::unique_ptr<std::FILE, decltype(&std::fclose)> file(std::fopen(path.c_str(), "rb"), &std::fclose);
    if (!file || std::fseek(file.get(), 0, SEEK_END)) Fail("cannot read " + path);
    const long n = std::ftell(file.get());
    if (n <= 0 || size_t(n) > limit || std::fseek(file.get(), 0, SEEK_SET)) Fail("bad size for " + path);
    std::vector<uint8_t> bytes(static_cast<size_t>(n));
    if (std::fread(bytes.data(), 1, bytes.size(), file.get()) != bytes.size()) Fail("short read " + path);
    return bytes;
  }

  void Load(DkDevice dev, unsigned i, const char* name) {
    auto bytes = Read(name, 1024 * 1024);
    ::lsfg::dksh::ComputeProgram info{};
    if (!::lsfg::succeeded(::lsfg::dksh::validate(std::span<const uint8_t>(bytes), info)) ||
        info.block_dim_x != 8 || info.block_dim_y != 8 || info.block_dim_z != 1 ||
        info.per_warp_scratch_bytes > 65536)
      Fail(std::string("bad compute shader ") + name);
    ::lsfg::dksh::FileHeader header{};
    std::memcpy(&header, bytes.data(), sizeof(header));
    code[i] = std::make_unique<Block>(dev, header.code_size + DK_SHADER_CODE_UNUSABLE_SIZE,
                                      kCPU | DkMemBlockFlags_Code);
    std::memcpy(code[i]->cpu(), bytes.data() + header.control_size, header.code_size);
    DkShaderMaker maker;
    dkShaderMakerDefaults(&maker, code[i]->block, 0);
    maker.control = bytes.data();
    dkShaderInitialize(&shader[i], &maker);
    if (!dkShaderIsValid(&shader[i])) Fail(std::string("unable to load ") + name);
  }

  static uint32_t Grid(uint32_t pixels, int mode, int scale) {
    const uint32_t step = 100u * (4u + uint32_t(mode));
    return AlignUp((pixels * uint32_t(scale) + step - 1) / step, 8);
  }

  MakoFG(DkDevice dev, uint32_t width, uint32_t height, int quality, int percent, uint32_t count)
      : mode(quality), scale(percent), w(width), h(height),
        gx(Grid(w, mode, scale)), gy(Grid(h, mode, scale)), plane(gx * gy),
        flow_bytes(8u * plane * sizeof(float)),
        mask_bytes(4u * h * ((w+3)/4 + 2*((w+31)/32))) {
    if (w < 2 || h < 2 || w > 1920 || h > 1080 || count < 1 || count > 2)
      Fail("unsupported generation dimensions");
    Load(dev, 0, "motion.dksh");
    Load(dev, 1, "transport-v2.dksh");
    auto model = Read("mixture.f32", 211 * sizeof(float));
    if (model.size() != 211 * sizeof(float)) Fail("invalid MAKO FG weights");
    weights = std::make_unique<Block>(dev, uint32_t(model.size()), kCPU);
    std::memcpy(weights->cpu(), model.data(), model.size());
    motion = std::make_unique<Block>(dev, flow_bytes * count, kGPU);
    mask = std::make_unique<Block>(dev, mask_bytes, kGPU);
    // Two zeroed bit planes follow the packed mask. No desktop camera
    // homography or Motion Boost. Supply full/grid dimensions for transport.
    // Keep every combination immutable. A live menu edit cannot change
    // constants that the previous frame is still consuming.
    auxiliary = std::make_unique<Block>(dev, 8*kStride, kCPU | DkMemBlockFlags_ZeroFillInit);
    const uint32_t sizes[] = {w,h,gx,gy};
    for (uint32_t variant=0; variant<8; ++variant) {
      auto* words = static_cast<uint32_t*>(auxiliary->cpu()) + variant*kStride/4;
      std::memcpy(words+11, sizes, sizeof(sizes));
      words[27] = variant & 3u;
      words[28] = variant >> 2;
    }
    descriptors = std::make_unique<Block>(dev, 4*kDescriptorSize, kCPU);
    sampler = std::make_unique<Block>(dev, kDescriptorSize, kCPU);
    DkSampler edge;
    DescribeSampler(uint32_t(graph::Sampler::edge), &edge);
    dkSamplerDescriptorInitialize(static_cast<DkSamplerDescriptor*>(sampler->cpu()), &edge);
    // Immutable constants. 0 mask, 1/2 motion, 3 midpoint, 4/5 thirds.
    uniforms = std::make_unique<Block>(dev, kParams*kStride, kCPU | DkMemBlockFlags_ZeroFillInit);
    for (uint32_t i=0; i<kParams; ++i) {
      auto* dst = static_cast<uint8_t*>(uniforms->cpu()) + i*kStride;
      if (i<3) {
        const uint32_t params[] = {w,h,gx,gy,plane,uint32_t(mode),i,uint32_t(i==0)};
        std::memcpy(dst, params, sizeof(params));
      } else {
        const uint32_t params[] = {w,h,plane,2,gx,gy,w,h};
        const float time = i==3 ? 0.5f : float(i-3)/3.f;
        std::memcpy(dst, params, sizeof(params));
        std::memcpy(dst+sizeof(params), &time, sizeof(time));
      }
    }
    REXLOG_INFO("[fg] MAKO FG 1.33 Switch ready {}x{}, motion {}x{}, mode {}, flow {}%, capacity {}",
                w, h, gx, gy, mode, scale, count);
  }

  void Images(const std::array<std::unique_ptr<OwnImage>, 2>& history,
              const std::vector<std::unique_ptr<OwnImage>>& output) {
    auto* table = static_cast<DkImageDescriptor*>(descriptors->cpu());
    for (unsigned i=0; i<2+output.size(); ++i) {
      DkImageView view;
      dkImageViewDefaults(&view, i<2 ? &history[i]->image : &output[i-2]->image);
      dkImageDescriptorInitialize(table+i, &view, i>=2, false);
    }
  }

  void Record(DkCmdBuf cmd, uint32_t phase, uint32_t count) {
    dkCmdBufBindImageDescriptorSet(cmd, descriptors->gpu(), 4);
    dkCmdBufBindSamplerDescriptorSet(cmd, sampler->gpu(), 1);
    dkCmdBufBarrier(cmd, DkBarrier_Full, DkInvalidateFlags_Image | DkInvalidateFlags_Descriptors |
                                        DkInvalidateFlags_Shader);
    const DkResHandle frames[] = {dkMakeTextureHandle(phase^1u,0), dkMakeTextureHandle(phase,0)};
    dkCmdBufBindTextures(cmd, DkStage_Compute, 2, frames, 2);
    const auto params = [&](uint32_t i) {
      dkCmdBufBindUniformBuffer(cmd, DkStage_Compute, 0, uniforms->gpu()+i*kStride, kStride);
    };
    const DkShader* pass = &shader[0];
    dkCmdBufBindShaders(cmd, DkStageFlag_Compute, &pass, 1);
    dkCmdBufBindStorageBuffer(cmd, DkStage_Compute, 1, motion->gpu(), count*flow_bytes);
    dkCmdBufBindStorageBuffer(cmd, DkStage_Compute, 5, mask->gpu(), mask_bytes);
    params(0);
    dkCmdBufDispatchCompute(cmd, (w+31)/32, (h+7)/8, 1);
    params(count);
    dkCmdBufDispatchCompute(cmd, gx/8, gy/8, 1);
    dkCmdBufBarrier(cmd, DkBarrier_Full, DkInvalidateFlags_L2Cache | DkInvalidateFlags_Shader);
    pass = &shader[1];
    dkCmdBufBindShaders(cmd, DkStageFlag_Compute, &pass, 1);
    dkCmdBufBindStorageBuffer(cmd, DkStage_Compute, 4, weights->gpu(), 211*sizeof(float));
    const uint32_t variant = (REXCVAR_GET(fnv_mako_fg_spectral_edge) ? 4u : 0u) |
                             (uint32_t(REXCVAR_GET(fnv_mako_fg_motion_boost)) & 3u);
    dkCmdBufBindStorageBuffer(cmd, DkStage_Compute, 6, auxiliary->gpu()+variant*kStride, 128);
    for (uint32_t i=0; i<count; ++i) {
      params(count==1 ? 3 : 4+i);
      dkCmdBufBindStorageBuffer(cmd, DkStage_Compute, 1, motion->gpu()+i*flow_bytes, flow_bytes);
      const DkResHandle image = dkMakeImageHandle(2+i);
      dkCmdBufBindImages(cmd, DkStage_Compute, 0, &image, 1);
      dkCmdBufDispatchCompute(cmd, (w+7)/8, (h+7)/8, 1);
    }
  }
};
