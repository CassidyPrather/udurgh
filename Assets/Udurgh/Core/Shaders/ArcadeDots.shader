// What Arcade.cs says is on a machine's screen, drawn into its picture: 136 dots by 102, two pixels to the dot. The
// pictures are those of Art/lib/make_arcade.py, eight dots square, a byte to the row: first what is in the thing's own
// colour, then what is in its other one. The numbers are ArcadeRules'.
Shader "Hidden/Udurgh/ArcadeDots"
{
    Properties { _MainTex ("Nothing", 2D) = "black" {} }
    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        Pass
        {
            CGPROGRAM
            #pragma target 4.0
            #pragma vertex vert_img
            #pragma fragment frag
            #include "UnityCG.cginc"
            float _UdonTiles[216]; float4 _UdonThings[24]; float _UdonScroll; float4 _UdonNight;

            static const uint4 Pictures[21] =
            {
                uint4(0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u),
                uint4(0x2424247eu, 0x5a7e3c18u, 0x00000000u, 0x24000000u),
                uint4(0x66ffbfffu, 0x7e3c1800u, 0x00004000u, 0x00000000u),
                uint4(0x1818ff7eu, 0x3c7e6600u, 0x00000000u, 0x00000000u),
                uint4(0x0000183cu, 0x3c706080u, 0x0a060600u, 0x00000000u),
                uint4(0x3c70e0e0u, 0xe0723e00u, 0x00000200u, 0x00000000u),
                uint4(0x815a3ca5u, 0x7ebd5a81u, 0x00000018u, 0x00000000u),
                uint4(0x18181818u, 0x00000000u, 0x00000000u, 0x18000000u),
                uint4(0xff81ffffu, 0xffffff00u, 0x007e0000u, 0x00000000u),
                uint4(0xffdffffbu, 0xffbffdffu, 0x00200004u, 0x00400200u),
                uint4(0x00003c3cu, 0x3c3c0000u, 0x00000000u, 0x00000000u),
                uint4(0x384c5454u, 0x54643800u, 0x00000000u, 0x00000000u),
                uint4(0x10301010u, 0x10103800u, 0x00000000u, 0x00000000u),
                uint4(0x38440418u, 0x20407c00u, 0x00000000u, 0x00000000u),
                uint4(0x78040438u, 0x04047800u, 0x00000000u, 0x00000000u),
                uint4(0x08182848u, 0x7c080800u, 0x00000000u, 0x00000000u),
                uint4(0x7c407804u, 0x04443800u, 0x00000000u, 0x00000000u),
                uint4(0x38404078u, 0x44443800u, 0x00000000u, 0x00000000u),
                uint4(0x7c040810u, 0x10202000u, 0x00000000u, 0x00000000u),
                uint4(0x38444438u, 0x44443800u, 0x00000000u, 0x00000000u),
                uint4(0x3844443cu, 0x04043800u, 0x00000000u, 0x00000000u)
            };
            static const float3 Colours[8] =
            {
                float3(1, 0.953, 0.863), float3(1, 0.36, 0.29), float3(0.43, 0.62, 1), float3(1, 0.80, 0.30),
                float3(0.40, 0.90, 0.72), float3(1, 0.54, 0.75), float3(1, 0.55, 0.24), float3(0.50, 0.28, 0.14)
            };
            static const float3 Others[8] =
            {
                float3(1, 0.37, 0.48), float3(1, 1, 1), float3(0.62, 0.77, 1), float3(1, 0.96, 0.75),
                float3(0.75, 1, 0.90), float3(1, 0.86, 0.92), float3(0.35, 0.85, 0.42), float3(0.68, 0.42, 0.22)
            };

            void Draw (uint what, uint colour, int2 at, inout float3 c)
            {
                if (any(at < 0) || any(at > 7)) return;
                uint4 p = Pictures[min(what, 20u)];
                uint shift = 31u - uint(at.y % 4) * 8u - uint(at.x);
                if (((at.y < 4 ? p.x : p.y) >> shift) & 1u) c = Colours[colour];
                else if (((at.y < 4 ? p.z : p.w) >> shift) & 1u) c = Others[colour];
            }

            float4 frag (v2f_img i) : SV_Target
            {
                float2 pixel = floor(float2(i.uv.x, 1 - i.uv.y) * float2(272, 204));
                int2 dot = int2(pixel / 2) - int2(0, 3);
                float3 c = _UdonNight.rgb * (0.35 + 0.65 * i.uv.y);
                if (dot.y >= 0 && dot.y < 96)
                {
                    int2 slid = dot;
                    if (dot.y >= 8) slid.x += int(_UdonScroll);
                    else c = 0;
                    uint tile = uint(_UdonTiles[slid.y / 8 * 18 + slid.x / 8] + 0.5);
                    Draw(tile % 32u, tile / 32u, slid % 8, c);
                    if (tile % 32u == 9u) c *= 0.5;
                    for (int k = 23; k >= 0; k--)
                    {
                        float4 one = _UdonThings[k];
                        if (one.z > 0.5) Draw(uint(one.z + 0.5), uint(one.w + 0.5) % 8u, dot - int2(floor(one.xy + 0.5)) + 4, c);
                    }
                }
                // The colours above are as a screen has them, and the picture keeps them that way.
                c = GammaToLinearSpace(c);
                return float4(c * (fmod(pixel.y, 2) > 0.5 ? 0.72 : 1), 1);
            }
            ENDCG
        }
    }
}
