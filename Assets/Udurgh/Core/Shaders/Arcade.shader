// The picture tube of an arcade machine while somebody plays on it: the picture, a little glow round what is bright, and
// dark corners.
Shader "Udurgh/Arcade"
{
    Properties { [NoScaleOffset] _MainTex ("Picture", 2D) = "black" {} }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        Pass
        {
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            sampler2D _MainTex;
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert (appdata_base v) { v2f o; UNITY_SETUP_INSTANCE_ID(v); UNITY_INITIALIZE_OUTPUT(v2f, o); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o); o.pos = UnityObjectToClipPos(v.vertex); o.uv = v.texcoord; return o; }
            float4 frag (v2f i) : SV_Target
            {
                float2 edge = abs(i.uv * 2 - 1);
                float3 c = tex2D(_MainTex, i.uv).rgb + 0.35 * tex2Dbias(_MainTex, float4(i.uv, 0, 4)).rgb;
                c *= 1 - 0.35 * (pow(edge.x, 4) + pow(edge.y, 4)) * 0.5;
                float2 corner = saturate((edge - float2(0.86, 0.82)) / float2(0.14, 0.18));
                c *= saturate((1 - dot(corner, corner)) / 0.06);
                return float4(c * 0.95 + 0.003, 1);
            }
            ENDCG
        }
    }
}
