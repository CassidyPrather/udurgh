// A picture that is wet: rings run over it from wherever Hole.cs says it was touched.
Shader "Udurgh/Painting"
{
    Properties
    {
        _MainTex ("Picture", 2D) = "white" {}
        _Glossiness ("Smoothness", Range(0,1)) = 0.4
        [HDR] _EmissionColor ("How much of it shines by itself", Color) = (0,0,0,1)
        _RingSpeed ("Ring speed, metres a second", Float) = 1.5
        _RingLife ("Ring life, seconds", Float) = 2.4
        _Bend ("How far a ring bends the picture, metres", Float) = 0.09
        [HideInInspector] _Across ("", Vector) = (0,0,0,0)
        [HideInInspector] _Up ("", Vector) = (0,0,0,0)
        [HideInInspector] _Metres ("", Vector) = (1,1,0,0)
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
            #pragma multi_compile _ LIGHTMAP_ON
            #pragma multi_compile _ DIRLIGHTMAP_COMBINED
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #pragma multi_compile_fragment _ UNITY_SPECCUBE_BOX_PROJECTION
            #include "Udurgh.cginc"
            sampler2D _MainTex;
            float4 _EmissionColor, _Across, _Up, _Metres, _Rings[8];
            float _Glossiness, _RingSpeed, _RingLife, _Bend;
            struct appdata
            {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                float2 uv : TEXCOORD0;
                float2 uv1 : TEXCOORD1;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct v2f
            {
                float4 pos : SV_POSITION;
                float4 uv : TEXCOORD0;
                float3 world : TEXCOORD1;
                float3 normal : TEXCOORD2;
                UNITY_FOG_COORDS(3)
                UNITY_VERTEX_OUTPUT_STEREO
            };
            v2f vert (appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.pos = UnityWorldToClipPos(o.world);
                o.normal = UnityObjectToWorldNormal(v.normal);
                o.uv.xy = v.uv;
                #ifdef LIGHTMAP_ON
                o.uv.zw = v.uv1 * unity_LightmapST.xy + unity_LightmapST.zw;
                #endif
                UNITY_TRANSFER_FOG(o, UdurghFogFrom(o.world));
                return o;
            }
            float4 frag (v2f i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float2 at = float2(dot(_Across.xyz, i.world) + _Across.w, dot(_Up.xyz, i.world) + _Up.w) * _Metres.xy;
                float2 slope = 0;
                for (int k = 0; k < 8; k++)
                {
                    float age = _Time.y - _Rings[k].z;
                    float2 away = at - _Rings[k].xy;
                    float r = length(away) + 1e-3, far = age * _RingSpeed;
                    float alive = saturate(1 - age / _RingLife) * step(0, age) * _Rings[k].w;
                    // A few waves behind the first, and still water ahead of it.
                    float behind = far - r;
                    float wave = sin(behind * 21) * exp(-max(0, behind) * 2.2) * smoothstep(-0.02, 0.10, behind) * smoothstep(0, 0.12, r);
                    slope += away / r * wave * alive;
                }
                // Nothing moves at the frame.
                float2 edge = min(at, _Metres.xy - at);
                slope *= smoothstep(0, 0.12, min(edge.x, edge.y));
                float3 across = normalize(_Across.xyz + float3(1e-5, 0, 0)), up = normalize(_Up.xyz + float3(0, 1e-5, 0));
                float3 n = normalize(normalize(i.normal) - (across * slope.x + up * slope.y) * 0.35);
                float2 uv = clamp(i.uv.xy + slope * _Bend / _Metres.xy, 0.002, 0.998);
                float3 albedo = tex2Dgrad(_MainTex, uv, ddx(i.uv.xy), ddy(i.uv.xy)).rgb;
                float3 view = normalize(_WorldSpaceCameraPos - i.world);
                UdurghLight l = UdurghLighting(i.world, n, view, i.uv.zw, 0.04, _Glossiness);
                float3 colour = albedo * (l.diffuse + _EmissionColor.rgb) + l.specular + l.diffuse * saturate(slope.x * 0.4 + slope.y * 0.6) * 0.25;
                UNITY_APPLY_FOG(i.fogCoord, colour);
                return float4(colour, 1);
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
            sampler2D _MainTex;
            float4 _EmissionColor;
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; };
            v2f vert (float4 vertex : POSITION, float2 uv : TEXCOORD0, float2 uv1 : TEXCOORD1, float2 uv2 : TEXCOORD2)
            {
                v2f o;
                o.pos = UnityMetaVertexPosition(vertex, uv1, uv2, unity_LightmapST, unity_DynamicLightmapST);
                o.uv = uv;
                return o;
            }
            float4 frag (v2f i) : SV_Target
            {
                UnityMetaInput m;
                UNITY_INITIALIZE_OUTPUT(UnityMetaInput, m);
                m.Albedo = tex2D(_MainTex, i.uv).rgb;
                m.Emission = m.Albedo * _EmissionColor.rgb;
                return UnityMetaFragment(m);
            }
            ENDCG
        }
    }
}
