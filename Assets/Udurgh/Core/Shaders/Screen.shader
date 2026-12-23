// What is on. One picture for every screen in the world: the video player hands it to each of them as
// _EmissionMap and says whether it came from AVPro, which hands them over upside down and in sRGB.
Shader "Udurgh/Screen"
{
    Properties
    {
        [NoScaleOffset] _EmissionMap ("Picture", 2D) = "black" {}
        [NoScaleOffset] _MainTex ("Standby, for the light bake", 2D) = "black" {}
        [ToggleUI] _IsAVProInput ("From AVPro", Float) = 0
        _Aspect ("Width over height", Float) = 1.7777
        _Bright ("Brightness", Range(0,1.5)) = 0.95
    }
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
            sampler2D _EmissionMap; float4 _EmissionMap_TexelSize;
            float _IsAVProInput, _Aspect, _Bright;
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert (appdata_base v) { v2f o; UNITY_SETUP_INSTANCE_ID(v); UNITY_INITIALIZE_OUTPUT(v2f, o); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o); o.pos = UnityObjectToClipPos(v.vertex); o.uv = v.texcoord; return o; }
            float4 frag (v2f i) : SV_Target
            {
                // The whole picture, with bars if it is not the shape of the screen. Standby is stored square-ish and is meant to fill.
                float shape = _EmissionMap_TexelSize.z / max(_EmissionMap_TexelSize.w, 1);
                if (abs(shape - 2) < 0.001 || _EmissionMap_TexelSize.z < 32) shape = _Aspect;
                float2 fit = shape > _Aspect ? float2(1, _Aspect / shape) : float2(shape / _Aspect, 1);
                float2 uv = (i.uv - 0.5) / fit + 0.5;
                float2 edge = min(uv, 1 - uv) / max(fwidth(uv), 1e-5) + 0.5;
                float inside = saturate(min(edge.x, edge.y));
                if (_IsAVProInput > 0.5) uv.y = 1 - uv.y;
                float3 c = tex2D(_EmissionMap, uv).rgb;
                if (_IsAVProInput > 0.5) c = GammaToLinearSpace(c);
                return float4(c * inside * _Bright + 0.0035, 1);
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
            #include "UnityCG.cginc"
            #include "UnityMetaPass.cginc"
            struct v2f { float4 pos : SV_POSITION; };
            v2f vert (appdata_full v) { v2f o; o.pos = UnityMetaVertexPosition(v.vertex, v.texcoord1, v.texcoord2, unity_LightmapST, unity_DynamicLightmapST); return o; }
            float4 frag (v2f i) : SV_Target { UnityMetaInput m; UNITY_INITIALIZE_OUTPUT(UnityMetaInput, m); m.Albedo = 0.02; return UnityMetaFragment(m); }
            ENDCG
        }
    }
}
