// The inside of a room's own sky: a dome of three colours with stars, clouds, a moon and curtains of
// light, any of which can be nothing. It glows in the bake, so it is also what lights the room.
Shader "Udurgh/Sky"
{
    Properties
    {
        [HDR] _Top ("Top", Color) = (0.02,0.03,0.1,1)
        [HDR] _Middle ("Middle", Color) = (0.1,0.1,0.25,1)
        [HDR] _Low ("Horizon", Color) = (0.3,0.2,0.3,1)
        _Curve ("How low the horizon stays", Range(0.2,4)) = 1.2
        _BakeBoost ("Brightness in the bake", Float) = 1
        [HDR] _Stars ("Stars", Color) = (0,0,0,1)
        _StarSize ("Star density", Float) = 60
        [HDR] _Clouds ("Clouds, alpha is how much", Color) = (0.5,0.5,0.6,0)
        _CloudScale ("Cloud size", Float) = 2.5
        _CloudSpeed ("Cloud drift", Float) = 0.01
        [HDR] _Moon ("Moon", Color) = (0,0,0,1)
        _MoonAt ("Moon direction, w is its size", Vector) = (0.3,0.5,0.8,0.06)
        [HDR] _Curtain ("Curtains of light", Color) = (0,0,0,1)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry+100" }
        Cull Off
        CGINCLUDE
        #include "UnityCG.cginc"
        float4 _Top, _Middle, _Low, _Stars, _Clouds, _Moon, _MoonAt, _Curtain;
        float _Curve, _BakeBoost, _StarSize, _CloudScale, _CloudSpeed;
        float hash(float3 p) { p = frac(p * 0.3183099 + 0.1); p *= 17; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
        float noise(float3 x)
        {
            float3 i = floor(x), f = frac(x); f = f * f * (3 - 2 * f);
            return lerp(lerp(lerp(hash(i), hash(i + float3(1,0,0)), f.x), lerp(hash(i + float3(0,1,0)), hash(i + float3(1,1,0)), f.x), f.y),
                        lerp(lerp(hash(i + float3(0,0,1)), hash(i + float3(1,0,1)), f.x), lerp(hash(i + float3(0,1,1)), hash(i + 1), f.x), f.y), f.z);
        }
        float3 gradient(float3 d)
        {
            float h = pow(saturate(d.y), 1 / _Curve);
            return h < 0.4 ? lerp(_Low.rgb, _Middle.rgb, smoothstep(0, 0.4, h)) : lerp(_Middle.rgb, _Top.rgb, smoothstep(0.4, 1, h));
        }
        ENDCG
        Pass
        {
            CGPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            struct v2f { float4 pos : SV_POSITION; float3 dir : TEXCOORD0; UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert (appdata_base v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos = UnityObjectToClipPos(v.vertex);
                o.dir = mul(unity_ObjectToWorld, v.vertex).xyz - _WorldSpaceCameraPos;
                return o;
            }
            float4 frag (v2f i) : SV_Target
            {
                float3 d = normalize(i.dir), c = gradient(d);
                float cover = 0;
                if (_Clouds.a > 0.001)
                {
                    float3 p = float3(d.xz / (d.y + 0.35), 0) * _CloudScale + _Time.y * _CloudSpeed;
                    cover = smoothstep(0.45, 0.8, noise(p) * 0.6 + noise(p * 2.3) * 0.3 + noise(p * 5.1) * 0.15) * _Clouds.a * smoothstep(-0.02, 0.2, d.y);
                }
                float3 cell = d * _StarSize, id = floor(cell);
                float star = step(0.93, hash(id)) * smoothstep(0.35, 0, length(frac(cell) - 0.5)) * (0.6 + 0.4 * sin(_Time.y * (1 + hash(id + 7) * 2) + hash(id + 3) * 40));
                c += _Stars.rgb * star * (1 - cover) * smoothstep(-0.05, 0.25, d.y);
                float3 m = normalize(_MoonAt.xyz);
                float off = length(cross(d, m)) / max(1e-3, _MoonAt.w), front = step(0, dot(d, m));
                float3 q = d * 9 / max(0.02, _MoonAt.w) * 0.35;
                c += _Moon.rgb * front * (smoothstep(1, 0.94, off) * (0.7 + 0.3 * noise(q)) + 0.12 * exp(-off * 0.8));
                if (dot(_Curtain.rgb, 1) > 0.001)
                {
                    // Noise by the direction, not by its angle, which jumps behind you.
                    float a = atan2(d.x, d.z);
                    float2 way = normalize(d.xz + 1e-5);
                    float w = noise(float3(way.x * 3, _Time.y * 0.05, way.y * 3)) * 2;
                    float band = pow(saturate(sin(a * 5 + w * 3 + _Time.y * 0.08)), 3) * noise(float3(way.x * 40, _Time.y * 0.2 + 2, way.y * 40));
                    c += _Curtain.rgb * band * smoothstep(0.1, 0.35, d.y) * smoothstep(0.85, 0.3, d.y);
                }
                c = lerp(c, _Clouds.rgb * (0.7 + 0.3 * d.y), cover);
                return float4(c, 1);
            }
            ENDCG
        }
        Pass
        {
            Name "META"
            Tags { "LightMode"="Meta" }
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityMetaPass.cginc"
            struct v2f { float4 pos : SV_POSITION; float3 dir : TEXCOORD0; };
            v2f vert (float4 vertex : POSITION, float2 uv1 : TEXCOORD1, float2 uv2 : TEXCOORD2)
            {
                v2f o;
                o.pos = UnityMetaVertexPosition(vertex, uv1, uv2, unity_LightmapST, unity_DynamicLightmapST);
                o.dir = mul((float3x3)unity_ObjectToWorld, vertex.xyz);
                return o;
            }
            float4 frag (v2f i) : SV_Target
            {
                UnityMetaInput m;
                UNITY_INITIALIZE_OUTPUT(UnityMetaInput, m);
                float3 d = normalize(i.dir);
                m.Emission = (gradient(d) + _Clouds.rgb * _Clouds.a * 0.4) * _BakeBoost * step(-0.02, d.y);
                return UnityMetaFragment(m);
            }
            ENDCG
        }
    }
}
