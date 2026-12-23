// Breath on a window. Traces.cs says where it has been wiped; wiped edges gather beads.
Shader "Udurgh/Fogged"
{
    Properties
    {
        _Color ("Fog", Color) = (0.78,0.84,0.88,0.8)
        _Trace ("Wiped", 2D) = "black" {}
        [HideInInspector] _TraceU ("", Vector) = (0,0,0,0.5)
        [HideInInspector] _TraceV ("", Vector) = (0,0,0,0.5)
        [HideInInspector] _TraceSize ("", Vector) = (1,1,0,0)
        [Toggle(_CHALK)] _Chalk ("Chalk: show the marks, not what is round them", Float) = 0
        _Clear ("Clear in the middle of the pane", Range(0,1)) = 0.35
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent-20" "IgnoreProjector"="True" }
        Pass
        {
            Tags { "LightMode"="ForwardBase" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma shader_feature_local_fragment _CHALK
            #include "Udurgh.cginc"
            sampler2D _Trace; float4 _Color, _TraceU, _TraceV, _TraceSize; float _Clear;
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 light : TEXCOORD1; UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert (appdata_base v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float3 world = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.pos = UnityWorldToClipPos(world);
                o.uv = float2(dot(_TraceU.xyz, world) + _TraceU.w, dot(_TraceV.xyz, world) + _TraceV.w);
                float3 L0, r, g, b;
                LightVolumeSH(world, L0, r, g, b);
                o.light = L0 + unity_AmbientSky.rgb * 0.25;
                return o;
            }
            float4 frag (v2f i) : SV_Target
            {
                float2 m = i.uv * _TraceSize.xy;
                float n = UdurghNoise(m * 9) * 0.6 + UdurghNoise(m * 31) * 0.4;
                float wiped = tex2D(_Trace, i.uv).r;
                #ifdef _CHALK
                return float4(_Color.rgb * (i.light * 1.5 + 0.06), _Color.a * smoothstep(0.02, 0.5, wiped) * lerp(0.35, 1, smoothstep(0.25, 0.65, UdurghNoise(m * 420) * 0.6 + n * 0.4)));
                #endif
                float mist = 1 - smoothstep(0.08, 0.62, wiped + (n - 0.5) * 0.22 * step(0.02, wiped));
                float2 e = min(i.uv, 1 - i.uv) * _TraceSize.xy;
                float edge = smoothstep(0.55, 0, min(e.x, e.y * 1.4) + (n - 0.5) * 0.25);
                float body = lerp(1 - _Clear, 1, edge) * lerp(0.8, 1, n);
                // Beads, where a finger has pushed the wet to one side.
                float2 q = m * 260, c = floor(q);
                float bead = smoothstep(0.42, 0.2, length(frac(q) - 0.5)) * step(0.6, UdurghHash(c));
                bead *= smoothstep(0.1, 0.35, wiped) * smoothstep(0.8, 0.45, wiped) * saturate(1.6 - fwidth(q.x) * 1.4);
                float3 colour = _Color.rgb * i.light;
                return float4(lerp(colour, colour * 1.7 + 0.05, bead), saturate(_Color.a * mist * body + bead * 0.5));
            }
            ENDCG
        }
    }
}
