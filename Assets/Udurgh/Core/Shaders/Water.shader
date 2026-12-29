// Water that answers a touch: eight rings, kept by Ripples.cs, over two drifting waves.
Shader "Udurgh/Water"
{
    Properties
    {
        _Color ("Shallow, alpha is how clear", Color) = (0.1,0.3,0.35,0.6)
        _Deep ("Deep", Color) = (0.01,0.05,0.08,1)
        [HDR] _Glow ("Glow in the rings", Color) = (0,0,0,1)
        _Glossiness ("Smoothness", Range(0,1)) = 0.95
        _WaveSize ("Wave size, metres", Float) = 1.5
        _WaveHeight ("Wave strength", Range(0,1)) = 0.12
        _WaveSpeed ("Wave speed", Float) = 0.25
        _RingSpeed ("Ring speed, metres a second", Float) = 0.9
        _RingLife ("Ring life, seconds", Float) = 2.2
        _Thin ("How far the vertex alpha thins it", Range(0,1)) = 0
        [Normal] [NoScaleOffset] _BumpMap ("Waves", 2D) = "bump" {}
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent-20" }
        Blend SrcAlpha OneMinusSrcAlpha
        ZWrite Off
        Pass
        {
            Tags { "LightMode"="ForwardBase" }
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #pragma multi_compile_fragment _ UNITY_SPECCUBE_BOX_PROJECTION
            #include "Udurgh.cginc"
            float4 _Color, _Deep, _Glow, _Rings[8];
            float _Glossiness, _WaveSize, _WaveHeight, _WaveSpeed, _RingSpeed, _RingLife, _Thin;
            sampler2D _BumpMap;
            struct v2f { float4 pos : SV_POSITION; float3 world : TEXCOORD0; float thin : TEXCOORD2; UNITY_FOG_COORDS(1) UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert (appdata_full v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.pos = UnityWorldToClipPos(o.world);
                o.thin = lerp(1, v.color.a, _Thin);
                UNITY_TRANSFER_FOG(o, UdurghFogFrom(o.world));
                return o;
            }
            float4 frag (v2f i) : SV_Target
            {
                float2 p = i.world.xz / _WaveSize, drift = _Time.y * _WaveSpeed * float2(0.13, 0.07);
                float2 slope = (UnpackNormal(tex2D(_BumpMap, p + drift)).xy + UnpackNormal(tex2D(_BumpMap, p * 1.7 - drift.yx)).xy) * _WaveHeight;
                float crest = 0;
                for (int k = 0; k < 8; k++)
                {
                    float age = _Time.y - _Rings[k].z;
                    float2 away = i.world.xz - _Rings[k].xy;
                    float r = length(away) + 1e-4;
                    float x = (r - age * _RingSpeed) * 22;
                    float alive = saturate(1 - age / _RingLife) * step(0, age) * _Rings[k].w;
                    float wave = exp(-x * x * 0.08) * alive / (1 + r * 1.5);
                    slope += away / r * sin(x) * wave;
                    crest += wave * saturate(cos(x));
                }
                float3 n = normalize(float3(-slope.x, 1, -slope.y));
                float3 view = normalize(_WorldSpaceCameraPos - i.world);
                float facing = saturate(dot(n, view));
                float fresnel = 0.02 + 0.98 * pow(1 - facing, 5);
                float3 L0, L1r, L1g, L1b;
                LightVolumeSH(i.world, L0, L1r, L1g, L1b);
                float3 light = max(0, LightVolumeEvaluate(n, L0, L1r, L1g, L1b));
                float3 colour = lerp(_Deep.rgb, _Color.rgb, facing) * light;
                // A wave far off leans away and would show what is under the horizon: the beach, in the middle of the sea.
                float3 up = reflect(-view, n);
                up.y = abs(up.y) + 0.04;
                colour += UdurghReflection(i.world, normalize(normalize(up) + view), view, 1 - _Glossiness) * fresnel;
                colour += LightVolumeSpecular(0.04, _Glossiness * 0.9, n, view, L0, L1r, L1g, L1b);
                colour += _Glow.rgb * crest + light * crest * 0.35;
                float alpha = saturate(lerp(_Deep.a, _Color.a, facing) + fresnel + crest * 0.4) * smoothstep(0, 1, i.thin);
                UNITY_APPLY_FOG(i.fogCoord, colour);
                return float4(colour, alpha);
            }
            ENDCG
        }
    }
}
