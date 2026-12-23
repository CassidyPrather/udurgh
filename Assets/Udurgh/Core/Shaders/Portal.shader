// The room behind the nearest door as it is now, drawn by Portal.cs for each eye and laid over the baked
// picture. Clear where there is no such drawing: in mirrors, in photographs and while it fades in.
Shader "Udurgh/Portal"
{
    Properties
    {
        [NoScaleOffset] _Left ("Left eye, or the screen", 2D) = "black" {}
        [NoScaleOffset] _Right ("Right eye", 2D) = "black" {}
        _Live ("How far it has faded in", Range(0,1)) = 0
        _Drawn ("Drawn for whoever is looking", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry+12" "IgnoreProjector"="True" }
        Pass
        {
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            ZClip False
            Offset -1, -1
            CGPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            sampler2D _Left, _Right; float _Live, _Drawn;
            struct v2f { float4 pos : SV_POSITION; float4 screen : TEXCOORD0; UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert (appdata_base v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos = UnityObjectToClipPos(v.vertex);
                o.screen = ComputeNonStereoScreenPos(o.pos);
                return o;
            }
            float4 frag (v2f i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                clip(_Live * _Drawn - 0.001);
                float2 at = i.screen.xy / i.screen.w;
                float3 seen = unity_StereoEyeIndex == 0 ? tex2Dlod(_Left, float4(at, 0, 0)).rgb : tex2Dlod(_Right, float4(at, 0, 0)).rgb;
                return float4(seen, _Live);
            }
            ENDCG
        }
    }
}
