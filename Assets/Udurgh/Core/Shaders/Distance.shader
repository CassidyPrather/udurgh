// How far off everything is, for the photograph in a wormhole. Only the editor draws with it. See WorldTools.Photograph.
Shader "Hidden/Udurgh/Distance"
{
    SubShader
    {
        Pass
        {
            Cull Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            struct v2f { float4 pos : SV_POSITION; float3 world : TEXCOORD0; };
            v2f vert (appdata_base v)
            {
                v2f o;
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.pos = UnityWorldToClipPos(o.world);
                return o;
            }
            float4 frag (v2f i) : SV_Target { return distance(i.world, _WorldSpaceCameraPos); }
            ENDCG
        }
    }
}
