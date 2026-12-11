// AMD FidelityFX Super Resolution 1, EASU pass. Drawn before the guest HUD.
#include "utility.hlsli"

#define A_GPU 1
#define A_HLSL 1
#define FSR_EASU_F 1
#include "ffx_fsr1/ffx_a.h"
#include "ffx_fsr1/ffx_fsr1.h"

AF4 FsrEasuRF(AF2 uv)
{
    return g_Textures[g_Push.textureIndex].GatherRed(g_Samplers[g_Push.samplerIndex], uv);
}

AF4 FsrEasuGF(AF2 uv)
{
    return g_Textures[g_Push.textureIndex].GatherGreen(g_Samplers[g_Push.samplerIndex], uv);
}

AF4 FsrEasuBF(AF2 uv)
{
    return g_Textures[g_Push.textureIndex].GatherBlue(g_Samplers[g_Push.samplerIndex], uv);
}

float4 main(float4 position : SV_Position, float2 uv : TEXCOORD0) : SV_Target0
{
    AU4 con0, con1, con2, con3;
    const float2 sourceSize = g_Push.translate;
    FsrEasuCon(con0, con1, con2, con3, sourceSize.x, sourceSize.y, sourceSize.x, sourceSize.y,
               g_Push.param0, g_Push.param1);
    AF3 color;
    FsrEasuF(color, AU2(position.xy), con0, con1, con2, con3);
    const float alpha = g_Textures[g_Push.textureIndex].SampleLevel(g_Samplers[g_Push.samplerIndex], uv, 0).a;
    return float4(color, alpha);
}
