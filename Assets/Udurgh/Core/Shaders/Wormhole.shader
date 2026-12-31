// A ball with another place in it. Space here is cut along a sphere, and so is space there, and the two are sewn
// together: a line of sight that meets the ball goes on from the same point of the other one. So from far off the whole
// other place is wrapped up small, from near by it opens out, and at the surface half of what there is to see is here
// and half is there, with no seam. The other place is a photograph from the middle of its ball, and how far off
// everything in it was, so that near things move past far ones. See Wormhole.cs.
Shader "Udurgh/Wormhole"
{
    Properties
    {
        [NoScaleOffset] _Window ("Far side", Cube) = "black" {}
        [NoScaleOffset] _Far ("How far off it is, metres", Cube) = "white" {}
        _Radius ("Radius, metres", Float) = 1
        _Mirror ("Across the plane that the two are sewn together over", Vector) = (0,0,1,0)
        _Lift ("How far the far ball is over where the picture was taken", Float) = 0
        _Shut ("Stopped up", Range(0,1)) = 0
        [Header(For somebody who is about to go in. Wormhole.cs sees to these)]
        [NoScaleOffset] _Left ("Left eye, or the screen", 2D) = "black" {}
        [NoScaleOffset] _Right ("Right eye", 2D) = "black" {}
        _Live ("How much of that to show", Range(0,1)) = 0
        _There ("Where the picture was taken", Vector) = (0,0,0,0)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry+11" "IgnoreProjector"="True" "DisableBatching"="True" }
        Pass
        {
            // The back of it, which is still there when an eye is inside.
            Cull Front
            ZClip False
            AlphaToMask On
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #include "Udurgh.cginc"
            samplerCUBE _Window, _Far; half4 _Window_HDR;
            sampler2D _Left, _Right;
            float4x4 _LeftSees, _RightSees;
            float4 _Mirror, _There;
            float _Radius, _Lift, _Shut, _Live;
            struct v2f
            {
                float4 pos : SV_POSITION;
                float3 world : TEXCOORD0;
                nointerpolation float3 middle : TEXCOORD1;
                UNITY_FOG_COORDS(2)
                UNITY_VERTEX_OUTPUT_STEREO
            };
            v2f vert (appdata_base v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.middle = mul(unity_ObjectToWorld, float4(0, 0, 0, 1)).xyz;
                o.pos = UnityWorldToClipPos(o.world);
                UNITY_TRANSFER_FOG(o, UdurghFogFrom(o.world));
                return o;
            }
            #if defined(SHADER_API_MOBILE)
            #define STEPS 12
            #else
            #define STEPS 28
            #endif
            float Sq(float v) { return v * v; }
            float3 Over(float3 v) { return v - 2 * dot(v, _Mirror.xyz) * _Mirror.xyz; }
            float4 frag (v2f i, out float depth : SV_Depth) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float3 eye = _WorldSpaceCameraPos - i.middle, ray = normalize(i.world - _WorldSpaceCameraPos);
                float along = dot(eye, ray), off = length(eye);
                float3 at = eye;
                float cover = 1;
                if (off > _Radius)
                {
                    // How near the line of sight comes to the middle; and so how much of this pixel the ball covers.
                    float miss = length(eye - ray * along);
                    cover = saturate((_Radius - miss) / max(fwidth(miss), 1e-5) + 0.5);
                    at = eye + ray * (-along - sqrt(max(0, _Radius * _Radius - miss * miss)));
                }
                // An eye that is in already looks back out at where it came from, which is there to be seen.
                else cover = step(along, 0);
                clip(cover - 0.01);
                float3 n = normalize(at);
                float3 on = Over(reflect(ray, n)), from = Over(n) * _Radius;
                // So near a curve so tight, two eyes would each see another way. Close to, they see what they will once they
                // are through: the other place laid over this one, and turned level.
                #if defined(USING_STEREO_MATRICES)
                float3 head = (unity_StereoWorldSpaceCameraPos[0] + unity_StereoWorldSpaceCameraPos[1]) * 0.5 - i.middle;
                #else
                float3 head = eye;
                #endif
                float high = length(head), level = smoothstep(0.55, 0.12, high - _Radius);
                float3 way = normalize(float3(head.x, 1e-6, head.z));
                #define TURN(v) Over((v) - 2 * dot(v, way) * way)
                from = lerp(from, Over(head / high) * (2 * _Radius - high) + TURN(eye - head), level);
                on = normalize(lerp(on, TURN(ray), level));
                from.y += _Lift;
                // Along that line, in steps that are even to somebody in the middle, to the first place that is further
                // off than what the photograph has that way. Then half way back, and half of that.
                float before = 0, now = 1, step_ = 1.0 / STEPS;
                for (float s = step_; s < 0.999; s += step_)
                {
                    float3 p = from + on * (_Radius * s / (1 - s));
                    if (dot(p, p) > Sq(texCUBElod(_Far, float4(p, 0)).r)) { now = s; break; }
                    before = s;
                }
                for (int k = 0; k < 5; k++)
                {
                    float s = (before + now) * 0.5;
                    float3 p = from + on * (_Radius * s / (1 - s));
                    if (dot(p, p) > Sq(texCUBElod(_Far, float4(p, 0)).r)) now = s;
                    else before = s;
                }
                float3 hit = from + on * (_Radius * before / (1 - before));
                float3 colour = DecodeHDR(texCUBEgrad(_Window, normalize(hit), ddx(on), ddy(on)), _Window_HDR);
                if (_Live > 0)
                {
                    bool byRight = unity_StereoEyeIndex > 0;
                    float4 spot = mul(byRight ? _RightSees : _LeftSees, float4(_There.xyz + hit, 1));
                    float2 at2 = spot.xy / max(spot.w, 1e-4), edge = smoothstep(1, 0.97, abs(at2));
                    // At the end it is the same line of sight, and the whole of the screen.
                    float whole = spot.w > 0.01 ? max(edge.x * edge.y, all(abs(at2) <= 1.001) ? step(0.999, level) : 0) : 0;
                    float2 uv = at2 * 0.5 + 0.5;
                    float3 now2 = byRight ? tex2Dlod(_Right, float4(uv, 0, 0)).rgb : tex2Dlod(_Left, float4(uv, 0, 0)).rgb;
                    colour = lerp(colour, now2, _Live * whole);
                }
                colour = lerp(colour, dot(colour, 0.33) * 0.15 + 0.02, _Shut);
                UNITY_APPLY_FOG(i.fogCoord, colour);
                float4 clipped = UnityWorldToClipPos(i.middle + at + ray * 0.001);
                depth = clipped.z / clipped.w;
                #if !defined(UNITY_REVERSED_Z)
                depth = depth * 0.5 + 0.5;
                #endif
                depth = saturate(depth);
                return float4(colour, cover);
            }
            ENDCG
        }
    }
}
