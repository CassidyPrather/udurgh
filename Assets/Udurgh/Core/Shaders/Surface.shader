// The one material nearly everything wears. Vertex colour times tint times texture, lit by the bake.
Shader "Udurgh/Surface"
{
    Properties
    {
        [MainColor] _Color ("Tint", Color) = (1,1,1,1)
        [MainTexture] _MainTex ("Texture", 2D) = "white" {}
        [Toggle(_WORLD_UV)] _WorldUV ("Lay texture by world position", Float) = 0
        _TileMetres ("Metres per tile, by world position", Float) = 2
        [Toggle(_RELIEF)] _Relief ("Use normal map", Float) = 0
        [Normal] _BumpMap ("Normal map", 2D) = "bump" {}
        _BumpScale ("Normal strength", Range(0,2)) = 1
        _Glossiness ("Smoothness", Range(0,1)) = 0.25
        [Toggle] _GlossFromTexture ("Texture brightness varies smoothness", Float) = 0
        _Metallic ("Metallic", Range(0,1)) = 0
        [HDR] _EmissionColor ("Glow", Color) = (0,0,0,1)
        _EmissionMap ("Glow map", 2D) = "white" {}
        [Toggle] _Dims ("Glow goes down with Dimmer.cs", Float) = 0
        [Toggle(_CUTOUT)] _UseCutout ("Cut out by alpha", Float) = 0
        _Cutoff ("Cut below", Range(0,1)) = 0.5
        [Toggle(_SWAY)] _UseSway ("Sway in the wind (vertex alpha says how much)", Float) = 0
        _Sway ("Sway, metres", Float) = 0.05
        _SwaySpeed ("Sway speed", Float) = 1.2
        _Wrap ("Light through (leaves, cloth)", Range(0,1)) = 0
        [Toggle(_TRACE)] _UseTrace ("Glow where Traces.cs says feet went", Float) = 0
        [HDR] _TraceColor ("Fresh footstep", Color) = (0.2,1,0.8,1)
        [HDR] _TraceOld ("Old footstep", Color) = (0.2,0.2,1,1)
        [HideInInspector] _Trace ("", 2D) = "black" {}
        [HideInInspector] _TraceU ("", Vector) = (0,0,0,0.5)
        [HideInInspector] _TraceV ("", Vector) = (0,0,0,0.5)
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        Cull [_Cull]
        Pass
        {
            Tags { "LightMode"="ForwardBase" }
            AlphaToMask [_UseCutout]
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ LIGHTMAP_ON
            #pragma multi_compile _ DIRLIGHTMAP_COMBINED
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #pragma multi_compile_fragment _ UNITY_SPECCUBE_BOX_PROJECTION
            #pragma shader_feature_local _WORLD_UV
            #pragma shader_feature_local _RELIEF
            #pragma shader_feature_local _CUTOUT
            #pragma shader_feature_local _SWAY
            #pragma shader_feature_local_fragment _TRACE
            #include "Udurgh.cginc"

            sampler2D _MainTex, _BumpMap, _EmissionMap;
            float4 _MainTex_ST;
            float _TileMetres, _BumpScale, _Glossiness, _GlossFromTexture, _Metallic, _Cutoff, _Sway, _SwaySpeed, _Wrap, _Dims;
            #ifdef _TRACE
            sampler2D _Trace;
            float4 _TraceU, _TraceV, _TraceColor, _TraceOld;
            #endif
            UNITY_INSTANCING_BUFFER_START(Props)
                UNITY_DEFINE_INSTANCED_PROP(float4, _Color)
                UNITY_DEFINE_INSTANCED_PROP(float4, _EmissionColor)
            UNITY_INSTANCING_BUFFER_END(Props)

            struct appdata
            {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                float4 tangent : TANGENT;
                float2 uv : TEXCOORD0;
                float2 uv1 : TEXCOORD1;
                float4 color : COLOR;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct v2f
            {
                float4 pos : SV_POSITION;
                float4 uv : TEXCOORD0;
                float3 world : TEXCOORD1;
                float3 normal : TEXCOORD2;
                float4 tangent : TEXCOORD3;
                float4 color : COLOR;
                UNITY_FOG_COORDS(4)
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            v2f vert (appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_TRANSFER_INSTANCE_ID(v, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz;
                #ifdef _SWAY
                float t = _Time.y * _SwaySpeed;
                float phase = dot(o.world, float3(0.7, 0.3, 0.9));
                float2 wind = float2(sin(t + phase) + 0.4 * sin(t * 2.7 + phase * 3.1), cos(t * 0.8 + phase * 1.3));
                o.world.xz += wind * _Sway * v.color.a;
                #endif
                o.pos = UnityWorldToClipPos(o.world);
                o.normal = UnityObjectToWorldNormal(v.normal);
                o.tangent = float4(UnityObjectToWorldDir(v.tangent.xyz), v.tangent.w * unity_WorldTransformParams.w);
                #ifdef _WORLD_UV
                float3 a = abs(o.normal);
                float2 p = a.y > max(a.x, a.z) ? o.world.xz : (a.x > a.z ? o.world.zy : o.world.xy);
                o.uv.xy = p / _TileMetres;
                #else
                o.uv.xy = TRANSFORM_TEX(v.uv, _MainTex);
                #endif
                #ifdef LIGHTMAP_ON
                o.uv.zw = v.uv1 * unity_LightmapST.xy + unity_LightmapST.zw;
                #endif
                o.color = v.color;
                UNITY_TRANSFER_FOG(o, UdurghFogFrom(o.world));
                return o;
            }

            float4 frag (v2f i, bool front : SV_IsFrontFace) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float4 tex = tex2D(_MainTex, i.uv.xy);
                #ifdef _CUTOUT
                // One pixel of soft edge, which MSAA turns into coverage: leaves without the shimmer.
                float cover = saturate((tex.a - _Cutoff) / max(fwidth(tex.a), 1e-4) + 0.5);
                clip(cover - 0.01);
                #else
                float cover = 1;
                #endif
                float3 albedo = tex.rgb * i.color.rgb * UNITY_ACCESS_INSTANCED_PROP(Props, _Color).rgb;
                float3 n = normalize(i.normal);
                #ifdef _RELIEF
                    float3 t = UnpackScaleNormal(tex2D(_BumpMap, i.uv.xy), _BumpScale);
                    #ifdef _WORLD_UV
                    float3 a = abs(n);
                    float3 T = a.y > max(a.x, a.z) ? float3(1,0,0) : (a.x > a.z ? float3(0,0,1) : float3(1,0,0));
                    float3 B = a.y > max(a.x, a.z) ? float3(0,0,1) : float3(0,1,0);
                    #else
                    float3 T = normalize(i.tangent.xyz);
                    float3 B = cross(n, T) * i.tangent.w;
                    #endif
                    n = normalize(T * t.x + B * t.y + n * t.z);
                #endif
                n = front ? n : -n;
                float3 view = normalize(_WorldSpaceCameraPos - i.world);
                float gloss = _Glossiness * lerp(1, saturate(dot(tex.rgb, 0.45)), _GlossFromTexture);
                // Fade gloss where the normal turns quickly: sparkle in a headset is worse than dullness.
                float3 dx = ddx(i.normal), dy = ddy(i.normal);
                gloss = min(gloss, 1 - pow(saturate(max(dot(dx, dx), dot(dy, dy))), 0.333));
                float3 f0 = lerp(0.04, albedo, _Metallic);
                UdurghLight l = UdurghLighting(i.world, n, view, i.uv.zw, f0, gloss);
                float3 diffuse = l.diffuse;
                float3 colour = albedo * (1 - _Metallic) * diffuse + l.specular;
                colour += albedo * _Wrap * 0.35 * diffuse * pow(1 - saturate(dot(n, view)), 2);
                colour += UNITY_ACCESS_INSTANCED_PROP(Props, _EmissionColor).rgb * tex2D(_EmissionMap, i.uv.xy).rgb * tex.rgb * i.color.rgb
                    * (1 - _Dims + _Dims * sqrt(saturate(1 - _UdonDim))); // a bulb looks lit for longer than it lights anything
                #ifdef _TRACE
                float trace = tex2D(_Trace, float2(dot(_TraceU.xyz, i.world) + _TraceU.w, dot(_TraceV.xyz, i.world) + _TraceV.w)).r;
                float grain = UdurghHash(floor(i.world.xz * 45));
                colour += lerp(_TraceOld.rgb, _TraceColor.rgb, trace * trace) * trace * (0.35 + 0.65 * step(1 - trace * 0.7, grain)) * saturate(i.normal.y);
                #endif
                UNITY_APPLY_FOG(i.fogCoord, colour);
                return float4(colour, cover);
            }
            ENDCG
        }
        Pass
        {
            Name "META"
            Tags { "LightMode"="Meta" }
            Cull Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma shader_feature_local _WORLD_UV
            #pragma shader_feature EDITOR_VISUALIZATION
            #include "UnityCG.cginc"
            #include "UnityMetaPass.cginc"
            sampler2D _MainTex, _EmissionMap;
            float4 _MainTex_ST, _Color, _EmissionColor;
            float _TileMetres, _Metallic;
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float4 color : COLOR; };
            v2f vert (float4 vertex : POSITION, float3 normal : NORMAL, float2 uv : TEXCOORD0, float2 uv1 : TEXCOORD1, float2 uv2 : TEXCOORD2, float4 color : COLOR)
            {
                v2f o;
                o.pos = UnityMetaVertexPosition(vertex, uv1, uv2, unity_LightmapST, unity_DynamicLightmapST);
                #ifdef _WORLD_UV
                float3 w = mul(unity_ObjectToWorld, vertex).xyz;
                float3 a = abs(UnityObjectToWorldNormal(normal));
                o.uv = (a.y > max(a.x, a.z) ? w.xz : (a.x > a.z ? w.zy : w.xy)) / _TileMetres;
                #else
                o.uv = TRANSFORM_TEX(uv, _MainTex);
                #endif
                o.color = color;
                return o;
            }
            float4 frag (v2f i) : SV_Target
            {
                UnityMetaInput m;
                UNITY_INITIALIZE_OUTPUT(UnityMetaInput, m);
                float3 t = tex2D(_MainTex, i.uv).rgb * i.color.rgb;
                m.Albedo = t * _Color.rgb * (1 - _Metallic * 0.6);
                m.Emission = _EmissionColor.rgb * tex2D(_EmissionMap, i.uv).rgb * t;
                return UnityMetaFragment(m);
            }
            ENDCG
        }
        Pass
        {
            Tags { "LightMode"="ShadowCaster" }
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_shadowcaster
            #pragma shader_feature_local _CUTOUT
            #include "UnityCG.cginc"
            sampler2D _MainTex; float4 _MainTex_ST; float _Cutoff;
            struct v2f { V2F_SHADOW_CASTER; float2 uv : TEXCOORD1; };
            v2f vert (appdata_base v) { v2f o; TRANSFER_SHADOW_CASTER_NORMALOFFSET(o) o.uv = TRANSFORM_TEX(v.texcoord, _MainTex); return o; }
            float4 frag (v2f i) : SV_Target
            {
                #ifdef _CUTOUT
                clip(tex2D(_MainTex, i.uv).a - _Cutoff);
                #endif
                SHADOW_CASTER_FRAGMENT(i)
            }
            ENDCG
        }
    }
}
