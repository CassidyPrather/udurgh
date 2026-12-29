// A beam of light, for Bow.cs: a bright core, a soft skin round it and two ribbons that wind along it. The mesh says only which
// part of which of them a point is (x round it, y which one, z along it), and the shape is made here, so that a metre is a metre
// however far it goes.
Shader "Udurgh/Ray"
{
    Properties
    {
        [HDR] _Core ("In the middle", Color) = (1, 0.90, 0.96, 1)
        [HDR] _Skin ("Round it", Color) = (1, 0.30, 0.64, 1)
        [HDR] _Ribbon ("Ribbons", Color) = (1, 0.8, 0.42, 1)
        _Speed ("Metres a second", Float) = 70
        _Shape ("Seconds old, metres long, how wide, how long it lasts", Vector) = (0, 0, 1, 0.75)
    }
    SubShader
    {
        Tags { "Queue"="Transparent+20" "RenderType"="Transparent" "IgnoreProjector"="True" "DisableBatching"="True" }
        Pass
        {
            Blend One OneMinusSrcAlpha ZWrite Off Cull Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            float4 _Core, _Skin, _Ribbon, _Shape; float _Speed;
            struct v2f { float4 pos : SV_POSITION; float3 at : TEXCOORD0; float3 world : TEXCOORD1; float3 normal : TEXCOORD2; UNITY_VERTEX_OUTPUT_STEREO };

            v2f vert (appdata_base v)
            {
                v2f o; UNITY_SETUP_INSTANCE_ID(v); UNITY_INITIALIZE_OUTPUT(v2f, o); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float age = _Shape.x, far = max(_Shape.y, 0.001), part = v.vertex.y;
                float z = v.vertex.z * far;
                // Quickly there, a moment of it, and then thinner and thinner, from where it began.
                float wide = _Shape.z * smoothstep(0, 0.05, age) * (1 - smoothstep(0.30, 1, age / _Shape.w + 0.25 * (1 - v.vertex.z)));
                wide *= smoothstep(-0.02, 0.5, z) * (1 + 0.10 * sin(z * 5 - age * 46));
                float a = v.vertex.x * 6.2831853, r = 0.042 * wide;
                if (part > 0.5) r = 0.17 * wide;
                float3 p = float3(cos(a) * r, sin(a) * r, z), n = float3(cos(a), sin(a), 0);
                if (part > 1.5)
                {
                    // Tighter where it starts, and looser as it goes.
                    a = z * 4.2 - age * 15 + (part > 2.5 ? 3.14159 : 0);
                    float out_ = (0.15 + 0.10 * age / _Shape.w + 0.03 * sin(z * 2.3)) * _Shape.z;
                    float half_ = (v.vertex.x - 0.5) * 0.042 * wide;
                    p = float3(cos(a) * out_, sin(a) * out_, z + half_ * 2);
                    n = float3(cos(a), sin(a), 0);
                    if (wide < 0.001) p = float3(0, 0, z);
                }
                o.at = float3(v.vertex.x, part, z);
                o.world = mul(unity_ObjectToWorld, float4(p, 1)).xyz;
                o.normal = UnityObjectToWorldNormal(n);
                o.pos = UnityWorldToClipPos(o.world);
                return o;
            }

            float4 frag (v2f i) : SV_Target
            {
                float3 view = _WorldSpaceCameraPos - i.world;
                float away = length(view), facing = abs(dot(normalize(i.normal), view / max(away, 0.0001)));
                // Not in the face of whoever shot it.
                float near = saturate(away * 1.6 - 0.25), age = _Shape.x / _Shape.w, part = i.at.y;
                float fade = saturate(1.25 - age * 1.25);
                // It covers what is behind it as well as lighting it up: in a pale room light that only adds is no colour at all.
                float3 c; float cover;
                if (part < 0.5) { c = _Core.rgb; cover = 0.5 + 0.5 * facing; }
                else if (part < 1.5) { c = _Skin.rgb; cover = facing * facing * 0.42 * (0.8 + 0.2 * sin(i.at.z * 11 - _Shape.x * 60)); }
                else { c = _Ribbon.rgb; cover = 0.9 * smoothstep(0, 0.3, 0.5 - abs(i.at.x - 0.5)); }
                cover *= near * fade;
                return float4(c * cover, cover * 0.85);
            }
            ENDCG
        }
    }
}
