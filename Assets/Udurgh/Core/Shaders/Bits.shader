// Every particle: a soft dot, a streak, a flake, a shard, a ring or a note, drawn from arithmetic.
Shader "Udurgh/Bits"
{
    Properties
    {
        [HDR] _Color ("Tint", Color) = (1,1,1,1)
        [Enum(Dot,0,Streak,1,Petal,2,Shard,3,Bubble,4,Note,5)] _Shape ("Shape", Float) = 0
        [Enum(Additive,1,Alpha,10)] _Blend ("Blend", Float) = 10
        _Lit ("How much the room's light tints it", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent+20" "IgnoreProjector"="True" }
        Blend One [_Blend]
        ZWrite Off
        Cull Off
        Pass
        {
            CGPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile_fog
            #include "Udurgh.cginc"
            float4 _Color; float _Shape, _Lit, _Blend;
            struct appdata { float4 vertex : POSITION; float4 color : COLOR; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct v2f { float4 pos : SV_POSITION; float4 color : COLOR; float2 uv : TEXCOORD0; UNITY_FOG_COORDS(1) UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert (appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv * 2 - 1;
                float3 world = mul(unity_ObjectToWorld, v.vertex).xyz;
                float3 light = max(0, LightVolumeSH_L0(world));
                o.color = float4(v.color.rgb * _Color.rgb * lerp(1, light, _Lit), v.color.a * _Color.a);
                UNITY_TRANSFER_FOG(o, UdurghFogFrom(world));
                return o;
            }
            float4 frag (v2f i) : SV_Target
            {
                float2 p = i.uv; float a = 0; float r = length(p);
                if (_Shape < 0.5) { a = saturate(1 - r); a *= a; }
                else if (_Shape < 1.5) a = saturate(1 - abs(p.x)) * saturate(1 - abs(p.y)) * 0.8;
                else if (_Shape < 2.5) a = smoothstep(1, 0.85, length(float2(p.x * (1.6 + p.y * 0.5), p.y)));
                else if (_Shape < 3.5) a = step(p.y + abs(p.x) * 1.7, 0.75) * step(-0.8, p.y) * (0.5 + 0.5 * saturate(p.x + p.y));
                else if (_Shape < 4.5) a = smoothstep(1, 0.93, r) * (0.12 + 0.88 * smoothstep(0.72, 0.95, r)) + smoothstep(0.22, 0.1, length(p - float2(-0.35, 0.4)));
                else a = max(smoothstep(0.34, 0.28, length((p - float2(-0.28, -0.55)) * float2(0.9, 1.2))),
                             max(step(abs(p.x - 0.0), 0.05) * step(-0.55, p.y) * step(p.y, 0.8), step(abs(p.y - 0.62 + p.x * 0.5), 0.11) * step(0, p.x) * step(p.x, 0.45)));
                a *= i.color.a;
                float4 c = float4(i.color.rgb * a, a);
                UNITY_APPLY_FOG_COLOR(i.fogCoord, c, unity_FogColor * (_Blend > 5 ? a : 0));
                return c;
            }
            ENDCG
        }
    }
}
