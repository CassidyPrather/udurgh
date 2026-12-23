// A window with weather on it. What is outside (dark, and lights out of focus) is made up here from the
// view direction, so there is nothing out there to draw, and the drops bend it.
Shader "Udurgh/RainGlass"
{
    Properties
    {
        _Low ("Outside, low", Color) = (0.05,0.09,0.12,1)
        _High ("Outside, high", Color) = (0.12,0.16,0.22,1)
        [HDR] _LightA ("Lights", Color) = (1.4,0.8,0.35,1)
        [HDR] _LightB ("Other lights", Color) = (0.3,0.7,0.9,1)
        _Horizon ("Where the lights are", Range(-1,1)) = 0
        _Scale ("Drops across a metre", Float) = 5
        _Rain ("How hard", Range(0,1)) = 0.75
        _Glossiness ("Smoothness", Range(0,1)) = 0.92
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Tags { "LightMode"="ForwardBase" }
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile_fragment _ UNITY_SPECCUBE_BOX_PROJECTION
            #include "Udurgh.cginc"
            float4 _Low, _High, _LightA, _LightB; float _Horizon, _Scale, _Rain, _Glossiness;
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; float3 normal : TEXCOORD2; float3 side : TEXCOORD3; UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert (appdata_tan v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.pos = UnityWorldToClipPos(o.world);
                o.normal = UnityObjectToWorldNormal(v.normal);
                o.side = normalize(cross(float3(0,1,0), o.normal) + 1e-4);
                o.uv = float2(dot(o.world, o.side), o.world.y);
                return o;
            }
            // A column of cells, each with a drop that slides, stops, and slides again, and what it leaves behind.
            float3 slide(float2 uv, float t)
            {
                float2 grid = float2(6, 1);
                uv.y += t * 0.35;
                float col = floor(uv.x * grid.x);
                uv.y += UdurghHash(float2(col, 3.1)) * 7;
                float2 id = floor(uv * grid), st = frac(uv * grid) - float2(0.5, 0);
                float r = UdurghHash(id + 0.7), tt = frac(t * 0.6 + r);
                float x = (r - 0.5) * 0.6 + 0.12 * sin(uv.y * 14 + r * 20);
                float y = (smoothstep(0, 0.85, tt) * smoothstep(1, 0.85, tt) - 0.5) * 0.9 + 0.5;
                float2 q = (st - float2(x, y)) * grid.yx;
                float drop = smoothstep(0.32, 0, length(q));
                float trail = smoothstep(0.18, 0, abs(st.x - x)) * smoothstep(-0.02, 0.06, st.y - y) * smoothstep(1, y, st.y);
                float beads = smoothstep(0.3, 0, length((float2(st.x - x, (frac(st.y * 8) - 0.5) / 8) ) * grid.yx * float2(1, 6))) * trail;
                float on = step(1 - _Rain, UdurghHash(id + 5.3));
                return float3(drop + beads * 0.6, trail * 0.7, 0) * on;
            }
            float still(float2 uv, float t)
            {
                uv *= 12;
                float2 id = floor(uv); float r = UdurghHash(id), s = UdurghHash(id + 9.1);
                float2 q = frac(uv) - 0.5 - (float2(r, s) - 0.5) * 0.6;
                return smoothstep(0.24, 0.02, length(q)) * step(0.45, frac(r * 9.7)) * smoothstep(0, 0.1, frac(t * 0.25 + r)) * smoothstep(1, 0.4, frac(t * 0.25 + r));
            }
            float2 drops(float2 uv, float t)
            {
                float3 a = slide(uv, t), b = slide(uv * 1.7 + 3.3, t * 1.15);
                return float2(a.x + b.x * 0.8 + still(uv, t) * 0.7, max(a.y, b.y));
            }
            float3 outside(float3 d, float3 side, float blur)
            {
                float2 p = float2(atan2(d.x, d.z), d.y);
                float3 c = lerp(_Low.rgb, _High.rgb, smoothstep(-0.3, 0.6, d.y));
                for (int k = 0; k < 2; k++)
                {
                    float n = k ? 9 : 5.5;
                    float2 g = p * n + k * 3.7, id = floor(g);
                    for (int j = 0; j < 2; j++)
                    {
                        float2 cell = id + float2(j, 0);
                        float r = UdurghHash(cell + k * 11), s = UdurghHash(cell + 4.4);
                        float2 at = cell + float2(r, s * 0.8 + 0.1);
                        float size = (0.09 + 0.13 * s) * lerp(0.55, 1, blur);
                        float disc = smoothstep(size, size * lerp(0.3, 0.72, blur), length(g - at));
                        float band = exp(-pow((at.y / n - k * 3.7 / n - _Horizon * 0.3) * 4.5, 2));
                        c += lerp(_LightA.rgb, _LightB.rgb, step(0.62, r)) * disc * band * (0.25 + 0.75 * s) * lerp(1.6, 0.7, blur);
                    }
                }
                return c;
            }
            float4 frag (v2f i) : SV_Target
            {
                float t = _Time.y * 0.55;
                float2 uv = i.uv * _Scale / 5;
                float2 c = drops(uv, t), e = float2(0.004, 0);
                float2 slope = float2(drops(uv + e, t).x - c.x, drops(uv + e.yx, t).x - c.x) * 0.9;
                slope *= saturate(1.5 - fwidth(uv.x) * 90);
                float3 view = normalize(i.world - _WorldSpaceCameraPos);
                float3 bent = normalize(view + i.side * slope.x * 1.1 + float3(0,1,0) * slope.y * 1.1);
                float clear = saturate(c.y + c.x);
                float3 colour = outside(bent, i.side, 1 - clear * 0.8) * lerp(0.82, 1.12, clear);
                float3 n = normalize(normalize(i.normal) + (i.side * -slope.x - float3(0,1,0) * slope.y) * 0.8);
                float fresnel = 0.04 + 0.6 * pow(1 - saturate(dot(n, -view)), 5);
                colour += UdurghReflection(i.world, n, -view, 1 - _Glossiness) * fresnel;
                return float4(colour, 1);
            }
            ENDCG
        }
    }
}
