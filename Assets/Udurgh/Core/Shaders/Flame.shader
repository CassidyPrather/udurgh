// A flame on a card that turns to face you about its upright axis.
Shader "Udurgh/Flame"
{
    Properties
    {
        [HDR] _Core ("Core", Color) = (4,3,1.6,1)
        [HDR] _Edge ("Edge", Color) = (2.2,0.6,0.08,1)
        _Speed ("Speed", Float) = 1.6
        _Wild ("Wildness", Range(0,1)) = 0.35
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent+10" "DisableBatching"="True" }
        Blend One One
        ZWrite Off
        Cull Off
        Pass
        {
            CGPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "Udurgh.cginc"
            float4 _Core, _Edge; float _Speed, _Wild;
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float phase : TEXCOORD1; UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert (appdata_base v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float3 root = unity_ObjectToWorld._m03_m13_m23;
                float3 cam = _WorldSpaceCameraPos;
                #if defined(USING_STEREO_MATRICES)
                cam = (unity_StereoWorldSpaceCameraPos[0] + unity_StereoWorldSpaceCameraPos[1]) * 0.5;
                #endif
                float3 side = normalize(cross(float3(0,1,0), cam - root));
                float2 size = float2(length(unity_ObjectToWorld._m00_m10_m20), length(unity_ObjectToWorld._m01_m11_m21));
                float3 w = root + side * (v.texcoord.x - 0.5) * size.x + float3(0,1,0) * v.texcoord.y * size.y;
                o.pos = UnityWorldToClipPos(w);
                o.uv = v.texcoord;
                o.phase = dot(root, float3(3.1, 7.7, 5.3));
                return o;
            }
            float4 frag (v2f i) : SV_Target
            {
                float t = _Time.y * _Speed + i.phase;
                float2 p = i.uv;
                p.x += (UdurghNoise(float2(i.uv.x * 2 + i.phase, i.uv.y * 2.5 - t * 2)) - 0.5) * _Wild * i.uv.y;
                p.x = (p.x - 0.5) * 2;
                float tall = 0.82 + 0.16 * UdurghNoise(float2(t * 2.3, i.phase));
                float width = 0.42 * pow(saturate(1 - p.y / tall), 0.7) * smoothstep(-0.05, 0.22, p.y) + 1e-3;
                float body = smoothstep(1, 0.3, abs(p.x) / width) * step(p.y, tall);
                float core = smoothstep(0.8, 0, abs(p.x) / width) * smoothstep(0.75, 0.1, p.y);
                float halo = exp(-dot(float2(p.x, (p.y - 0.35) * 1.4), float2(p.x, (p.y - 0.35) * 1.4)) * 6) * 0.10;
                float fade = smoothstep(0, 0.1, i.uv.x) * smoothstep(1, 0.9, i.uv.x) * smoothstep(0,0.03,i.uv.y);
                return float4((_Edge.rgb * body + _Core.rgb * core * body + _Edge.rgb * halo * smoothstep(1, 0.7, i.uv.y)) * fade, 1);
            }
            ENDCG
        }
    }
}
