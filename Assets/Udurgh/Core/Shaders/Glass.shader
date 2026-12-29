// Clear or tinted glass: a tint that multiplies what is behind and a reflection on top, in one pass.
Shader "Udurgh/Glass"
{
    Properties
    {
        _Color ("Tint, alpha is how much", Color) = (0.7,0.9,0.95,0.12)
        _MainTex ("Pattern (frost, cracks): alpha adds body", 2D) = "black" {}
        _Glossiness ("Smoothness", Range(0,1)) = 0.95
        _Shine ("Reflection", Range(0,2)) = 1
        [HDR] _EmissionColor ("Glow", Color) = (0,0,0,1)
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" }
        Blend One OneMinusSrcAlpha
        ZWrite Off
        Pass
        {
            Tags { "LightMode"="ForwardBase" }
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #pragma multi_compile_fragment _ UNITY_SPECCUBE_BOX_PROJECTION
            #include "Udurgh.cginc"
            sampler2D _MainTex; float4 _MainTex_ST, _Color, _EmissionColor; float _Glossiness, _Shine;
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; float3 normal : TEXCOORD2; UNITY_FOG_COORDS(3) UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert (appdata_base v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.pos = UnityWorldToClipPos(o.world);
                o.normal = UnityObjectToWorldNormal(v.normal);
                o.uv = TRANSFORM_TEX(v.texcoord, _MainTex);
                UNITY_TRANSFER_FOG(o, UdurghFogFrom(o.world));
                return o;
            }
            float4 frag (v2f i) : SV_Target
            {
                float3 n = normalize(i.normal), view = normalize(_WorldSpaceCameraPos - i.world);
                n = dot(n, view) < 0 ? -n : n;
                float4 pattern = tex2D(_MainTex, i.uv);
                float fresnel = 0.04 + 0.96 * pow(1 - saturate(dot(n, view)), 5);
                float3 L0, L1r, L1g, L1b;
                LightVolumeSH(i.world, L0, L1r, L1g, L1b);
                float3 light = max(0, LightVolumeEvaluate(n, L0, L1r, L1g, L1b));
                float body = saturate(_Color.a + pattern.a);
                float3 colour = lerp(_Color.rgb, pattern.rgb, pattern.a) * light * body;
                colour += UdurghReflection(i.world, n, view, 1 - _Glossiness) * fresnel * _Shine;
                // What is only a direction in the volume is no lamp: polished, it drew a hard white band across a dome.
                colour += min(0.3, LightVolumeSpecular(0.04, min(_Glossiness, 0.8), n, view, L0, L1r, L1g, L1b)) * _Shine;
                colour += _EmissionColor.rgb * (0.4 + pattern.a);
                UNITY_APPLY_FOG_COLOR(i.fogCoord, colour, unity_FogColor * body);
                return float4(colour, saturate(body + fresnel * 0.5 * saturate(_Shine)));  // without shine it is a stain
            }
            ENDCG
        }
    }
}
