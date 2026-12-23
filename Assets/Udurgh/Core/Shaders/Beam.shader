// Light in haze: a cone that is brightest at the lamp, soft at its edges, and gone before it reaches you.
Shader "Udurgh/Beam"
{
    Properties { [HDR] _Color ("Colour", Color) = (0.4,1,0.95,1) _Length ("Metres to nothing", Float) = 5.2 _Soft ("Softness", Range(0.5,6)) = 2.5 }
    SubShader
    {
        Tags { "Queue"="Transparent+20" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Pass
        {
            Blend One One ZWrite Off Cull Back
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            float4 _Color; float _Length, _Soft;
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; float3 normal : TEXCOORD2; UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert (appdata_base v)
            {
                v2f o; UNITY_SETUP_INSTANCE_ID(v); UNITY_INITIALIZE_OUTPUT(v2f, o); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz; o.pos = UnityWorldToClipPos(o.world); o.normal = UnityObjectToWorldNormal(v.normal); o.uv = v.texcoord; return o;
            }
            float4 frag (v2f i) : SV_Target
            {
                float3 view = _WorldSpaceCameraPos - i.world;
                float near = saturate(length(view) * 0.5 - 0.35);
                float edge = pow(saturate(dot(normalize(i.normal), normalize(view))), _Soft);
                float along = saturate(1 - i.uv.y / _Length);
                return float4(_Color.rgb * edge * along * along * near, 1);
            }
            ENDCG
        }
    }
}
