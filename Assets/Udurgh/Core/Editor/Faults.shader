// Which triangle is seen at each pixel, and whether from behind. For RoomFaults.
Shader "Hidden/Udurgh/Faults"
{
    SubShader
    {
        Cull Off ZWrite On ZTest LEqual
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 4.0
            #include "UnityCG.cginc"
            float3 _Eye;
            float _Honest;
            struct v2f { float4 pos : SV_POSITION; float3 at : TEXCOORD0; nointerpolation float3 n : TEXCOORD1; nointerpolation float2 id : TEXCOORD2; };
            v2f vert(float4 p : POSITION, float3 n : NORMAL, float2 id : TEXCOORD0)
            {
                v2f o;
                o.pos = mul(UNITY_MATRIX_VP, float4(p.xyz, 1));
                o.at = p.xyz; o.n = n; o.id = id;
                return o;
            }
            float4 frag(v2f i) : SV_Target
            {
                float front = dot(i.n, _Eye - i.at) > 0 ? 1 : 0;
                // Drawn as the material would be: no backs, unless it has two sides.
                if (_Honest > .5 && front < .5 && i.id.y < .5) discard;
                return float4(i.id.x + 1, front, i.id.y, distance(i.at, _Eye));
            }
            ENDCG
        }
    }
}
