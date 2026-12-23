// The view through a door into a room that is not being drawn: a cubemap taken at the far threshold,
// pushed out onto the far room's box so it slides like the real thing as you move. Set by RoomTools.
Shader "Udurgh/Doorway"
{
    Properties
    {
        [NoScaleOffset] _Window ("Far side", Cube) = "black" {}
        _BoxMin ("Far room, low corner from the threshold", Vector) = (-5,0,0,0)
        _BoxMax ("Far room, high corner from the threshold", Vector) = (5,4,10,0)
        _Eye ("Where the picture was taken", Vector) = (0,1.6,0.3,0)
        _Haze ("Haze", Color) = (0,0,0,0)
        _Shimmer ("Shimmer", Range(0,1)) = 0.25
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry+10" }
        Pass
        {
            CGPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            samplerCUBE _Window; half4 _Window_HDR;
            float4 _BoxMin, _BoxMax, _Eye, _Haze; float _Shimmer;
            struct v2f { float4 pos : SV_POSITION; float3 at : TEXCOORD0; float3 cam : TEXCOORD1; UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert (appdata_base v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos = UnityObjectToClipPos(v.vertex);
                o.at = v.vertex.xyz;
                o.cam = mul(unity_WorldToObject, float4(_WorldSpaceCameraPos, 1)).xyz;
                return o;
            }
            float4 frag (v2f i) : SV_Target
            {
                float3 dir = normalize(i.at - i.cam);
                float edge = min(0.76 - abs(i.at.x), min(i.at.y, 3.1 - i.at.y));
                float wave = _Shimmer * 0.02 * exp(-edge * 9);
                dir.xy += wave * sin(float2(i.at.y * 17 + _Time.y * 2, i.at.x * 19 - _Time.y * 1.7));
                float3 inverse = 1 / (dir + 1e-5 * (step(0, dir) * 2 - 1));
                float3 a = (_BoxMin.xyz - i.at) * inverse, b = (_BoxMax.xyz - i.at) * inverse;
                float3 far = max(a, b);
                float d = max(0, min(far.x, min(far.y, far.z)));
                float3 hit = i.at + dir * d - _Eye.xyz;
                half4 c = texCUBE(_Window, hit);
                float3 colour = DecodeHDR(c, _Window_HDR);
                colour = lerp(colour, _Haze.rgb, _Haze.a * saturate(d / 20));
                return float4(colour, 1);
            }
            ENDCG
        }
    }
}
