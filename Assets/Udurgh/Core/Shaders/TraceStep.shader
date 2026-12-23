// One step of Traces.cs: what was there, a little fainter, and the new marks on top.
Shader "Hidden/Udurgh/TraceStep"
{
    Properties { _MainTex ("Before", 2D) = "black" {} }
    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        Pass
        {
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert_img
            #pragma fragment frag
            #include "UnityCG.cginc"
            sampler2D _MainTex;
            float4 _UdonMarks[16]; float _UdonRadii[16];
            float _UdonCount, _UdonFade; float4 _UdonSize;
            float4 frag (v2f_img i) : SV_Target
            {
                float v = max(0, tex2D(_MainTex, i.uv).r - _UdonFade);
                float2 p = (i.uv - 0.5) * _UdonSize.xy;
                for (int k = 0; k < (int)_UdonCount; k++)
                {
                    float2 a = _UdonMarks[k].xy, b = _UdonMarks[k].zw - a;
                    float d = length(p - a - b * saturate(dot(p - a, b) / max(dot(b, b), 1e-6)));
                    float r = _UdonRadii[k], s = smoothstep(abs(r) * 1.25, abs(r) * 0.6, d);
                    // Less than nothing across is a rubber.
                    v = r > 0 ? max(v, s) : min(v, 1 - s);
                }
                return v;
            }
            ENDCG
        }
    }
}
