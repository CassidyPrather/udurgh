// A television with nobody on the other end. Snow, a rolling bar and scan lines; no texture, no light of its own.
Shader "Udurgh/Static"
{
    Properties { _Tint ("Tint", Color) = (0.75,0.85,0.95,1) _Rows ("Rows", Float) = 120 }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            float4 _Tint; float _Rows;
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert (appdata_base v) { v2f o; UNITY_SETUP_INSTANCE_ID(v); UNITY_INITIALIZE_OUTPUT(v2f, o); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o); o.pos = UnityObjectToClipPos(v.vertex); o.uv = v.texcoord; return o; }
            float hash (float2 p) { float3 q = frac(p.xyx * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
            float4 frag (v2f i) : SV_Target
            {
                // Eight frames a second: busy enough to be snow, slow enough not to be a strobe.
                float t = floor(_Time.y * 8);
                float2 c = floor(i.uv * float2(_Rows * 1.3, _Rows));
                float n = hash(c + t * 17.3);
                n = lerp(0.42, n, saturate(1.6 - fwidth(i.uv.y) * _Rows));
                float bar = smoothstep(0.16, 0, abs(frac(i.uv.y + _Time.y * 0.07) - 0.5));
                float2 e = i.uv * 2 - 1;
                float edge = saturate(1.25 - dot(e * e, e * e) * 0.55);
                return float4(_Tint.rgb * (0.16 + 0.5 * n + 0.10 * bar) * edge, 1);
            }
            ENDCG
        }
    }
}
