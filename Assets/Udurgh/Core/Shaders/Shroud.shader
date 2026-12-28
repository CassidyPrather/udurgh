// A black box round a bolted room, on the machines of people who are not in it. See Locks.cs.
// From outside it hides what is in it like any other box. From inside it is all there is to see, whichever camera looks.
Shader "Udurgh/Shroud"
{
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Overlay+1000" "IgnoreProjector"="True" }
        Cull Off
        ZWrite On
        CGINCLUDE
        #pragma target 3.5
        #pragma vertex vert
        #pragma fragment frag
        #pragma multi_compile_instancing
        #include "UnityCG.cginc"
        struct appdata { float4 vertex : POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
        struct v2f { float4 pos : SV_POSITION; UNITY_VERTEX_OUTPUT_STEREO };
        // Whether whoever looks is in the box, which is a unit cube in its own space.
        bool Within()
        {
            float3 eye = mul(unity_WorldToObject, float4(_WorldSpaceCameraPos, 1)).xyz;
            return all(abs(eye) < 0.501);
        }
        float4 frag (v2f i) : SV_Target { return float4(0.004, 0.005, 0.008, 1); }
        ENDCG
        Pass
        {
            ZTest LEqual
            CGPROGRAM
            v2f vert (appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos = UnityObjectToClipPos(v.vertex);
                return o;
            }
            ENDCG
        }
        Pass
        {
            ZTest Always
            CGPROGRAM
            v2f vert (appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos = UnityObjectToClipPos(v.vertex);
                // As near as can be, so that nothing drawn later gets in front, and nothing is too far off to be drawn.
                #if defined(UNITY_REVERSED_Z)
                o.pos.z = o.pos.w * 0.9999;
                #else
                o.pos.z = -o.pos.w * 0.9999;
                #endif
                if (!Within()) o.pos = float4(0, 0, 0, -1);
                return o;
            }
            ENDCG
        }
    }
}
