// A winter cabbage: a Calabi-Yau manifold (z1^n + z2^n = 1) turning through the dimension that a
// picture of it leaves out. After Manifold.cginc in Wirenook Coherence Works and WirenookCabbage in
// Wirenook World, both Cassidy Prather's, AGPL-3.0-or-later. _Fade takes it away in an ordered dither.
Shader "Udurgh/Cabbage"
{
    Properties
    {
        _Degree ("Degree (the mesh's number)", Float) = 5
        _Warm ("Film, one end", Color) = (1, 0.84, 0.96, 1)
        _Cool ("Film, the other", Color) = (0.45, 0.96, 1, 1)
        _High ("Reflected from above", Color) = (0.35, 0.55, 0.8, 1)
        _Low ("Reflected from below", Color) = (0.12, 0.06, 0.2, 1)
        _Rate ("Degrees a second, up and the hidden", Float) = 14
        _Second ("Degrees a second, across and the hidden", Float) = 5
        _Fade ("Fade", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "RenderType"="TransparentCutout" "Queue"="AlphaTest" }
        Cull Off
        Pass
        {
            Tags { "LightMode"="ForwardBase" }
            CGPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            float4 _Warm, _Cool, _High, _Low;
            float _Degree, _Rate, _Second, _Fade;

            struct appdata
            {
                float4 vertex : POSITION;
                float4 color : COLOR;
                float2 imaginary : TEXCOORD1;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct v2f
            {
                float4 pos : SV_POSITION;
                float3 world : TEXCOORD0;
                float3 normal : TEXCOORD1;
                float3 color : COLOR;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            float2 Times(float2 a, float2 b) { return float2(a.x * b.x - a.y * b.y, a.x * b.y + a.y * b.x); }
            float2 Power(float2 z, float n)
            {
                float2 made = float2(1, 0);
                for (int i = 0; i < 5; i++) if (i < n - 0.5) made = Times(made, z);
                return made;
            }
            // Four dimensions (re z1, im z1, re z2, im z2), turned, and the three of them that show.
            float3 Shown(float4 p, float turn, float second)
            {
                float s, c;
                sincos(turn, s, c);
                float up = c * p.y + s * p.w, hidden = c * p.w - s * p.y;
                sincos(second, s, c);
                return float3(c * p.x + s * hidden, up, p.z);
            }

            v2f vert (appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float turn = radians(45 + fmod(_Time.y * _Rate, 360)), second = radians(fmod(_Time.y * _Second, 360));
                float2 z1 = float2(v.vertex.x, v.imaginary.x), z2 = float2(v.vertex.z, v.imaginary.y);
                // Along the surface z1^(n-1) dz1 + z2^(n-1) dz2 = 0, which gives both ways along it.
                float2 w1 = Power(z2, _Degree - 1), w2 = -Power(z1, _Degree - 1);
                float3 at = Shown(float4(z1, z2), turn, second);
                float3 n = cross(Shown(float4(w1, w2), turn, second), Shown(float4(-w1.y, w1.x, -w2.y, w2.x), turn, second));
                n /= max(length(n), 1e-6);
                o.pos = UnityObjectToClipPos(at);
                o.world = mul(unity_ObjectToWorld, float4(at, 1)).xyz;
                o.normal = UnityObjectToWorldNormal(n);
                o.color = v.color.rgb;
                return o;
            }

            float3 Sky(float3 d) { return lerp(_Low.rgb, _High.rgb, smoothstep(-0.5, 0.7, d.y)); }

            fixed4 frag (v2f i) : SV_Target
            {
                uint2 c = uint2(i.pos.xy * 0.5) % 4;
                static const float bayer[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
                clip((bayer[c.x + c.y * 4] + 0.5) / 16.0 - _Fade * 1.001);
                float3 view = normalize(_WorldSpaceCameraPos - i.world), n = normalize(i.normal);
                n = dot(n, view) < 0 ? -n : n;
                float edge = 1 - saturate(dot(n, view));
                float wrap = saturate(dot(n, normalize(float3(0.4, 0.8, -0.3))) * 0.5 + 0.5);
                float3 colour = i.color * (Sky(refract(-view, n, 0.76)) * 0.5 + (0.25 + 0.75 * wrap * wrap) * 0.45);
                // The film: thicker at the edge, so its colour runs.
                float film = 0.5 + 0.5 * cos(6.2831853 * (edge * 2.3 + n.y * 0.6));
                colour = lerp(colour, lerp(_Cool.rgb, _Warm.rgb, film) * (0.45 + 0.55 * wrap), 0.18 + 0.5 * edge);
                // Lacquer: what is round it, and two long soft lamps that are not there.
                float3 bounce = reflect(-view, n);
                float strip = smoothstep(0.10, 0.04, abs(bounce.y - 0.42)) * smoothstep(0.75, 0.55, abs(bounce.x));
                strip += smoothstep(0.05, 0.02, abs(bounce.x + 0.35)) * smoothstep(0.1, 0.3, bounce.y) * 0.7;
                colour = lerp(colour, Sky(bounce), saturate(0.17 + 0.8 * pow(edge, 5))) + strip * 0.6;
                return fixed4(colour, 1);
            }
            ENDCG
        }
    }
    Fallback Off
}
