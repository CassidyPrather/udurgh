// What every Udurgh shader shares: baked light, Light Volumes for the things that move, and one
// reflection probe. No realtime lights and no extra passes, which is what keeps a room cheap.
#ifndef UDURGH_INCLUDED
#define UDURGH_INCLUDED

#include "UnityCG.cginc"
#include "UnityStandardUtils.cginc"
#include "UnityImageBasedLighting.cginc"
#include "Packages/red.sim.lightvolumes/Shaders/LightVolumes.cginc"

// The baked light has a sample every half metre, and those inside a floor or a wall are dark. Asking this far
// in front of a surface keeps a rug from being lit by what is under the floor.
#define NEAR 0.45

// Unity takes fog from the clip-space depth, which a camera whose near plane lies in a doorway does not
// have. This says how far away the point really is, in the form the fog macros expect.
float4 UdurghFogFrom(float3 world)
{
    float away = -mul(UNITY_MATRIX_V, float4(world, 1)).z;
#if defined(UNITY_REVERSED_Z) && !defined(SHADER_API_GLCORE) && !defined(SHADER_API_GLES) && !defined(SHADER_API_GLES3)
    return float4(0, 0, _ProjectionParams.y * (1 - away / _ProjectionParams.z), 1);
#else
    return float4(0, 0, away, 1);
#endif
}

// Dimmer.cs turns the baked light of the room you are in down with this. 0 is as it was baked. What Light Volumes
// give is turned down where it comes from.
float _UdonDim;

struct UdurghLight
{
    float3 diffuse;
    float3 specular;
    float occlusion;
};

float3 UdurghReflection(float3 worldPos, float3 normal, float3 view, float roughness)
{
    float3 dir = reflect(-view, normal);
#ifdef UNITY_SPECCUBE_BOX_PROJECTION
    dir = BoxProjectedCubemapDirection(dir, worldPos, unity_SpecCube0_ProbePosition, unity_SpecCube0_BoxMin, unity_SpecCube0_BoxMax);
#endif
    float mip = roughness * (1.7 - 0.7 * roughness) * UNITY_SPECCUBE_LOD_STEPS;
    return DecodeHDR(UNITY_SAMPLE_TEXCUBE_LOD(unity_SpecCube0, dir, mip), unity_SpecCube0_HDR) * (1 - _UdonDim);
}

UdurghLight UdurghLighting(float3 worldPos, float3 normal, float3 view, float2 lightmapUV, float3 f0, float smoothness)
{
    UdurghLight o;
    o.specular = 0;
    o.occlusion = 1;
#ifdef LIGHTMAP_ON
    o.diffuse = DecodeLightmap(UNITY_SAMPLE_TEX2D(unity_Lightmap, lightmapUV));
    #ifdef DIRLIGHTMAP_COMBINED
    float4 direction = UNITY_SAMPLE_TEX2D_SAMPLER(unity_LightmapInd, unity_Lightmap, lightmapUV);
    // It divides by w, which is .5 or more where light falls. A point the lightmapper gave no direction has none,
    // and would come out ten thousand times too bright.
    direction.w = max(direction.w, 0.4);
    o.diffuse = DecodeDirectionalLightmap(o.diffuse, direction, normal);
    #endif
    // Where the bake is dark a probe cannot know it is; let the lightmap say so.
    o.occlusion = saturate(dot(o.diffuse, float3(0.3, 0.6, 0.1)) * 3.0 + 0.08);
    o.diffuse *= 1 - _UdonDim;
    // The lamps people can switch are not in the lightmap.
    float3 L0, L1r, L1g, L1b;
    LightVolumeAdditiveSH(worldPos, L0, L1r, L1g, L1b, normal * NEAR, normal);
    o.diffuse += LightVolumeEvaluate(normal, L0, L1r, L1g, L1b);
    // A lightmap has no highlights in it, and brass is nothing but highlights. Metal asks the volume for them too.
    float shine = 1;
    [branch] if (max(f0.r, max(f0.g, f0.b)) > 0.3)
    {
        LightVolumeSH(worldPos, L0, L1r, L1g, L1b, normal * NEAR, normal);
        shine = o.occlusion;
    }
    float3 glint = LightVolumeSpecular(f0, smoothness, normal, view, L0, L1r, L1g, L1b) * shine;
    o.specular += glint / (1 + 0.8 * max(glint.r, max(glint.g, glint.b))); // rolled off: a thin edge that clips crawls in a headset
#else
    float3 L0, L1r, L1g, L1b;
    LightVolumeSH(worldPos, L0, L1r, L1g, L1b, normal * NEAR, normal);
    o.diffuse = max(0, LightVolumeEvaluate(normal, L0, L1r, L1g, L1b));
    o.specular += LightVolumeSpecular(f0, smoothness, normal, view, L0, L1r, L1g, L1b);
#endif
    // The room's own ambient colour, faintly, so that no corner is a hole.
    o.diffuse += unity_AmbientSky.rgb * 0.22 * (0.65 + 0.35 * normal.y) * (1 - _UdonDim);
    float roughness = 1 - smoothness;
    float fresnel = pow(1 - saturate(dot(normal, view)), 5);
    float3 edge = max(smoothness.xxx, f0) - f0;
    o.specular += UdurghReflection(worldPos, normal, view, roughness) * (f0 + edge * fresnel) * o.occlusion
        / (roughness * roughness + 1);
    return o;
}

float UdurghHash(float2 p)
{
    p = frac(p * float2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return frac(p.x * p.y);
}

float UdurghNoise(float2 p)
{
    float2 i = floor(p), f = frac(p);
    f = f * f * (3 - 2 * f);
    return lerp(lerp(UdurghHash(i), UdurghHash(i + float2(1, 0)), f.x),
                lerp(UdurghHash(i + float2(0, 1)), UdurghHash(i + 1), f.x), f.y);
}
#endif
