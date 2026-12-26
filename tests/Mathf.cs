using System;

namespace UnityEngine
{
    /// <summary>As much of Unity's as the rules use, so that they run without it.</summary>
    public static class Mathf
    {
        public const float Rad2Deg = 57.29578f;

        public static float Sqrt(float v) => (float)Math.Sqrt(v);
        public static float Sin(float v) => (float)Math.Sin(v);
        public static float Cos(float v) => (float)Math.Cos(v);
        public static float Atan2(float y, float x) => (float)Math.Atan2(y, x);
        public static float Abs(float v) => Math.Abs(v);
        public static int Abs(int v) => Math.Abs(v);
        public static float Min(float a, float b) => a < b ? a : b;
        public static int Min(int a, int b) => a < b ? a : b;
        public static float Max(float a, float b) => a > b ? a : b;
        public static int Max(int a, int b) => a > b ? a : b;
        public static float Clamp(float v, float a, float b) => v < a ? a : v > b ? b : v;
        public static int Clamp(int v, int a, int b) => v < a ? a : v > b ? b : v;
        public static float Clamp01(float v) => Clamp(v, 0f, 1f);
        public static float Lerp(float a, float b, float k) => a + (b - a) * Clamp01(k);
        public static float Repeat(float v, float length) => Clamp(v - (float)Math.Floor(v / length) * length, 0f, length);
        public static int FloorToInt(float v) => (int)Math.Floor(v);
        public static float MoveTowards(float v, float to, float most) => Math.Abs(to - v) <= most ? to : v + Math.Sign(to - v) * most;
    }
}
