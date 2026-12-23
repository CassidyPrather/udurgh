Shader "ARC/Commons" {
 SubShader {
  Tags { "RenderType"="Opaque" }
  Pass {
   Cull Off
   CGPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma multi_compile_instancing
   #include "UnityCG.cginc"
   struct vertex {float4 pos:POSITION; float3 normal:NORMAL; float4 color:COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID};
   struct output {float4 pos:SV_POSITION; half3 tint:COLOR; UNITY_VERTEX_OUTPUT_STEREO};
   output vert(vertex v) {
    output o;
    UNITY_SETUP_INSTANCE_ID(v);
    UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
    o.pos=UnityObjectToClipPos(v.pos);
    float3 n=UnityObjectToWorldNormal(v.normal);
    o.tint=v.color.rgb*(.65+.28*n.y+.12*n.x-.10*n.z);
    #ifndef UNITY_COLORSPACE_GAMMA
    o.tint=GammaToLinearSpace(o.tint);
    #endif
    return o;
   }
   half4 frag(output i):SV_Target {return half4(i.tint,1);}
   ENDCG
  }
 }
}
