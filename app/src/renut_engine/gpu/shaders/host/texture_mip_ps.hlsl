// One host level of a scaled resolve destination (textures.cpp,
// UpdateResolveMipsLocked): average the 2x2 texels of the previous level.
// The CPU supplies a zero step on any one-texel source axis to replicate
// its edge. The scissor confines every other sample to the source image.
#include "utility.hlsli"

float4 main(float4 position : SV_Position) : SV_Target0
{
    Texture2D<float4> source = g_Textures[NonUniformResourceIndex(g_Push.textureIndex)];
    const int2 origin = int2(position.xy) * 2;
    // At the intersection of the four texels the linear weights are each 1/4.
    // The clamp sampler replicates any one-texel source axis.
    if (g_Push.translate.x != 0.0)
    {
        SamplerState linearClamp = g_Samplers[NonUniformResourceIndex(g_Push.samplerIndex)];
        return source.SampleLevel(linearClamp, (float2(origin) + 1.0) * g_Push.translate, 0.0);
    }
    const int2 step = int2(g_Push.param0, g_Push.param1);
    float4 sum = 0.0;
    sum += source.Load(int3(origin, 0));
    sum += source.Load(int3(origin + int2(step.x, 0), 0));
    sum += source.Load(int3(origin + int2(0, step.y), 0));
    sum += source.Load(int3(origin + step, 0));
    return sum * 0.25;
}
