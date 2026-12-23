// A few flat tones laid down by an ordered dither in screen pixels, shadow to light. After
// WirenookDither in Wirenook World, Cassidy Prather's, AGPL-3.0-or-later.
Shader "Udurgh/Dither"
{
    Properties
    {
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Shadow ("Shadow tone", Color) = (0.15, 0.08, 0.45, 1)
        _Light ("Light tone", Color) = (0.84, 0.98, 1, 1)
        _Pixel ("Screen pixels to a dither cell", Float) = 2
        _LightDir ("Light direction (world)", Vector) = (0.4, 0.8, -0.3, 0)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Tags { "LightMode"="ForwardBase" }
            CGPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            float4 _Color, _Shadow, _Light, _LightDir;
            float _Pixel;
            struct appdata { float4 vertex : POSITION; float3 normal : NORMAL; float4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct v2f { float4 pos : SV_POSITION; float3 normal : TEXCOORD0; float4 color : COLOR; UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert (appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos = UnityObjectToClipPos(v.vertex);
                o.normal = UnityObjectToWorldNormal(v.normal);
                o.color = v.color * _Color;
                return o;
            }
            fixed4 frag (v2f i) : SV_Target
            {
                uint2 c = uint2(i.pos.xy / max(_Pixel, 1.0)) % 4;
                static const float bayer[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
                // Three bands, shadow, the thing's own colour, light, with the dither between each.
                float level = saturate(dot(normalize(i.normal), normalize(_LightDir.xyz)) * 0.5 + 0.5) * 2.0;
                float band = floor(level + (bayer[c.x + c.y * 4] + 0.5) / 16.0);
                return fixed4(band < 0.5 ? _Shadow.rgb : band < 1.5 ? i.color.rgb : _Light.rgb, 1);
            }
            ENDCG
        }
    }
    Fallback "VertexLit"
}
