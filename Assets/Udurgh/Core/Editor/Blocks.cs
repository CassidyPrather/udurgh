using System;
using Unity.Burst;
using Unity.Collections;
using Unity.Jobs;
using Unity.Mathematics;
using UnityEditor;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// Textures for a PC, compressed so that they download smaller. A compressed texture is blocks of 4 by 4 texels, and a download
    /// is packed by leaving out what was there a little earlier. Of all the blocks that look right, this takes one that was there
    /// earlier. It starts from Unity's own, and a block only changes where the difference is less than the compression makes anyway.
    /// In memory nothing changes. It takes about a second for a texture, once.
    /// </summary>
    public class Blocks : AssetPostprocessor
    {
        /// <summary>How much worse a block may get to save one bit, in squared steps of 255 over its texels. More is smaller and worse.</summary>
        private const float ForColour = 3f, ForBumps = 1.5f, ForShape = 3f;
        private const int Back = 96, Strips = 16;

        // Textures come in again when this changes. Models and sounds do not.
        public override uint GetVersion() => 1;

        // After RoomImport has had its say.
        public override int GetPostprocessOrder() => 10;

        private bool Ours(out TextureImporter texture)
        {
            texture = assetImporter as TextureImporter;
            return texture != null && context.selectedBuildTarget == BuildTarget.StandaloneWindows64 && RoomImport.Sized(assetPath)
                && texture.textureCompression != TextureImporterCompression.Uncompressed;
        }

        private void OnPreprocessTexture()
        {
            if (!Ours(out TextureImporter texture)) return;
            // All of it, for OnPostprocessTexture to start from.
            TextureImporterPlatformSettings now = texture.GetPlatformTextureSettings("Standalone");
            now.name = "Standalone";
            if (!now.overridden) now.maxTextureSize = texture.maxTextureSize;
            now.overridden = true;
            now.format = TextureImporterFormat.RGBA32;
            texture.SetPlatformTextureSettings(now);
        }

        private void OnPostprocessTexture(Texture2D picture)
        {
            if (!Ours(out TextureImporter texture) || picture.format != TextureFormat.RGBA32) return;
            bool bumps = texture.textureType == TextureImporterType.NormalMap;
            Press(picture, bumps, !bumps && texture.DoesSourceTextureHaveAlpha());
        }

        /// <summary>Compresses a picture that is there in full.</summary>
        public static void Press(Texture2D picture, bool bumps, bool shape, float much = 1)
        {
            if (picture.width % 4 != 0 || picture.height % 4 != 0) { EditorUtility.CompressTexture(picture, bumps || shape ? TextureFormat.DXT5 : TextureFormat.DXT1, 100); return; }
            bool two = bumps || shape;
            int levels = picture.mipmapCount;
            var full = new NativeArray<Color32>[levels];
            for (int m = 0; m < levels; m++) full[m] = new NativeArray<Color32>(picture.GetPixelData<Color32>(m), Allocator.TempJob);
            EditorUtility.CompressTexture(picture, two ? TextureFormat.DXT5 : TextureFormat.DXT1, 100);
            for (int m = 0; m < levels; m++)
            {
                int w = Mathf.Max(1, picture.width >> m), h = Mathf.Max(1, picture.height >> m);
                NativeArray<ulong> halves = picture.GetPixelData<ulong>(m);
                if (w >= 16 && h >= 16)
                {
                    int rows = h / 4, strips = Mathf.Min(Strips, rows / 4);
                    new Repeat { from = full[m], to = halves, w = w, h = h, strips = strips, two = two, colour = much * (bumps ? ForBumps : ForColour), other = much * (bumps ? ForBumps : ForShape), green = bumps }
                        .Schedule(strips, 1).Complete();
                }
                full[m].Dispose();
            }
            picture.Apply(false);
        }

        [BurstCompile(OptimizeFor = OptimizeFor.Performance)]
        private struct Repeat : IJobParallelFor
        {
            [ReadOnly] public NativeArray<Color32> from;
            [NativeDisableParallelForRestriction] public NativeArray<ulong> to;
            public int w, h, strips;
            public bool two, green;
            public float colour, other;

            public void Execute(int strip)
            {
                int bw = w / 4, rows = h / 4, first = rows * strip / strips * bw, last = rows * (strip + 1) / strips * bw;
                int each = two ? 2 : 1, rep = 1;
                var c = new NativeArray<int3>(16, Allocator.Temp);
                var a = new NativeArray<int>(16, Allocator.Temp);
                for (int i = first; i < last; i++)
                {
                    int x = i % bw * 4, y = i / bw * 4;
                    for (int k = 0; k < 16; k++)
                    {
                        Color32 p = from[(y + k / 4) * w + x + k % 4];
                        c[k] = green ? new int3(0, p.g, 0) : new int3(p.r, p.g, p.b);
                        a[k] = p.a;
                    }
                    int near = math.max(first, i - Back);
                    if (two) to[i * 2] = Shape(a, to[i * 2], i, near, ref rep);
                    to[i * each + each - 1] = Colour(c, to[i * each + each - 1], i, near, each, ref rep);
                }
            }

            // What it takes to say how far back: next to nothing if it is as far as the last time.
            private static float Far(int distance, int rep) => distance == rep ? 4 : 9 + 2 * math.log2(distance + 1f);

            // Roughness hides what changes. In what is smooth hardly anything may.
            private static float Worth(float much, float spread) => much * math.min(6, 0.25f + math.sqrt(spread) / 4);

            private ulong Colour(NativeArray<int3> px, ulong was, int i, int near, int each, ref int rep)
            {
                float3 mean = 0;
                for (int k = 0; k < 16; k++) mean += (float3)px[k] / 16;
                float spread = 0;
                for (int k = 0; k < 16; k++) spread += math.lengthsq(px[k] - mean) / (green ? 16 : 48);
                float worth = Worth(colour, spread);
                // Unity writes the slope that is in green into blue as well, and no shader reads it there.
                if (green) was |= 0xf81ff81f;
                ulong best = was;
                int off = ErrorOf(px, was), distance = 0;
                ulong again = Fitted(px, Ends(px, (uint)(was >> 32)), out int better);
                if (better < off) { best = again; off = better; }
                float cost = off + worth * 66;
                for (int j = i - 1; j >= near; j--)
                {
                    ulong old = to[j * each + each - 1];
                    float far = Far(i - j, rep);
                    int e = ErrorOf(px, old);
                    float now = e + worth * far;
                    if (now < cost) { cost = now; best = old; distance = i - j; }
                    if (worth * (34 + far) >= cost) continue;
                    // Its pattern with other colours, and its colours with another pattern.
                    uint ends = Ends(px, (uint)(old >> 32));
                    if ((ushort)ends > (ushort)(ends >> 16))
                    {
                        ulong mixed = old >> 32 << 32 | ends;
                        now = ErrorOf(px, mixed) + worth * (34 + far);
                        if (now < cost) { cost = now; best = mixed; distance = i - j; }
                    }
                    if ((ushort)old > (ushort)(old >> 16))
                    {
                        ulong mixed = Fitted(px, (uint)old, out e);
                        now = e + worth * (34 + far);
                        if (now < cost) { cost = now; best = mixed; distance = i - j; }
                    }
                }
                if (distance > 0) rep = distance;
                return best;
            }

            private static int Square(int3 v) => math.dot(v, v);

            private static int3 Wide(uint c)
            {
                int r = (int)(c >> 11 & 31), g = (int)(c >> 5 & 63), b = (int)(c & 31);
                return new int3(r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2);
            }

            private void Four(uint ends, out int3 a, out int3 b, out int3 c, out int3 d)
            {
                uint x = ends & 0xffff, y = ends >> 16;
                a = Wide(x); b = Wide(y);
                // In a second half these always are four. In DXT1 the order says so.
                if (two || x > y) { c = (2 * a + b) / 3; d = (a + 2 * b) / 3; } else { c = (a + b) / 2; d = 0; }
                if (green) { a.x = a.z = b.x = b.z = c.x = c.z = d.x = d.z = 0; }
            }

            private int ErrorOf(NativeArray<int3> px, ulong block)
            {
                Four((uint)block, out int3 a, out int3 b, out int3 c, out int3 d);
                uint s = (uint)(block >> 32);
                int e = 0;
                for (int k = 0; k < 16; k++, s >>= 2)
                {
                    int3 p = px[k] - ((s & 3) == 0 ? a : (s & 3) == 1 ? b : (s & 3) == 2 ? c : d);
                    e += math.dot(p, p);
                }
                return e;
            }

            private ulong Fitted(NativeArray<int3> px, uint ends, out int error)
            {
                uint x = ends & 0xffff, y = ends >> 16;
                if (x < y) { ends = y | x << 16; }
                Four(ends, out int3 a, out int3 b, out int3 c, out int3 d);
                uint s = 0;
                error = 0;
                bool same = x == y;
                for (int k = 0; k < 16; k++)
                {
                    int ea = Square(px[k] - a), eb = Square(px[k] - b), ec = Square(px[k] - c), ed = Square(px[k] - d);
                    int e = ea;
                    uint n = 0;
                    if (!same)
                    {
                        if (eb < e) { e = eb; n = 1; }
                        if (ec < e) { e = ec; n = 2; }
                        if (ed < e) { e = ed; n = 3; }
                    }
                    s |= n << 2 * k;
                    error += e;
                }
                return ends | (ulong)s << 32;
            }

            private static uint Narrow(float3 c)
            {
                int3 n = math.clamp((int3)math.round(c * new float3(31, 63, 31) / 255), 0, new int3(31, 63, 31));
                return (uint)(n.x << 11 | n.y << 5 | n.z);
            }

            // The best two colours for a pattern.
            private uint Ends(NativeArray<int3> px, uint s)
            {
                float aa = 0, ab = 0, bb = 0;
                float3 ax = 0, bx = 0;
                for (int k = 0; k < 16; k++)
                {
                    uint n = s >> 2 * k & 3;
                    float u = n == 0 ? 1 : n == 1 ? 0 : n == 2 ? 2 / 3f : 1 / 3f, v = 1 - u;
                    aa += u * u; ab += u * v; bb += v * v;
                    ax += u * (float3)px[k]; bx += v * (float3)px[k];
                }
                float all = aa * bb - ab * ab;
                float3 a = (ax + bx) / 16, b = a;
                if (math.abs(all) > 1e-4f) { a = (ax * bb - bx * ab) / all; b = (bx * aa - ax * ab) / all; }
                if (green) { a.x = a.z = b.x = b.z = 255; }
                return Narrow(a) | Narrow(b) << 16;
            }

            // The other half: one number for each texel, in eight steps between two ends.
            private ulong Shape(NativeArray<int> px, ulong was, int i, int near, ref int rep)
            {
                float mean = 0, spread = 0;
                for (int k = 0; k < 16; k++) mean += px[k] / 16f;
                for (int k = 0; k < 16; k++) spread += (px[k] - mean) * (px[k] - mean) / 16;
                float worth = Worth(other, spread);
                ulong best = was;
                float cost = ErrorOf(px, was) + worth * 66;
                int distance = 0;
                for (int j = i - 1; j >= near; j--)
                {
                    ulong old = to[j * 2];
                    float far = Far(i - j, rep);
                    float now = ErrorOf(px, old) + worth * far;
                    if (now < cost) { cost = now; best = old; distance = i - j; }
                    // Its two ends with another pattern are 16 bits that were there, and its pattern with other ends 48.
                    if (worth * (18 + far) < cost)
                    {
                        ulong mixed = old & ~0xfffful | Ends(px, old);
                        now = ErrorOf(px, mixed) + worth * (18 + far);
                        if (now < cost) { cost = now; best = mixed; distance = i - j; }
                    }
                    if (worth * (50 + far) < cost)
                    {
                        ulong mixed = Fitted(px, old & 0xffff, out int e);
                        now = e + worth * (50 + far);
                        if (now < cost) { cost = now; best = mixed; distance = i - j; }
                    }
                }
                if (distance > 0) rep = distance;
                return best;
            }

            private static int Step(int a, int b, int n) =>
                n == 0 ? a : n == 1 ? b : a > b ? ((8 - n) * a + (n - 1) * b) / 7 : n < 6 ? ((6 - n) * a + (n - 1) * b) / 5 : n == 6 ? 0 : 255;

            private static int ErrorOf(NativeArray<int> px, ulong block)
            {
                int a = (int)(block & 255), b = (int)(block >> 8 & 255), e = 0;
                block >>= 16;
                for (int k = 0; k < 16; k++, block >>= 3) { int d = px[k] - Step(a, b, (int)(block & 7)); e += d * d; }
                return e;
            }

            private static ulong Fitted(NativeArray<int> px, ulong ends, out int error)
            {
                int a = (int)(ends & 255), b = (int)(ends >> 8 & 255);
                ulong all = ends;
                error = 0;
                for (int k = 0; k < 16; k++)
                {
                    int e = int.MaxValue;
                    ulong at = 0;
                    for (int n = 0; n < 8; n++) { int d = px[k] - Step(a, b, n); if (d * d < e) { e = d * d; at = (ulong)n; } }
                    all |= at << 16 + 3 * k;
                    error += e;
                }
                return all;
            }

            private static ulong Ends(NativeArray<int> px, ulong block)
            {
                // Those with fewer steps and the two extremes keep what they have.
                if ((block & 255) <= (block >> 8 & 255)) return block & 0xffff;
                float aa = 0, ab = 0, bb = 0, ax = 0, bx = 0;
                for (int k = 0; k < 16; k++)
                {
                    int n = (int)(block >> 16 + 3 * k & 7);
                    float u = n == 0 ? 1 : n == 1 ? 0 : (8 - n) / 7f, v = 1 - u;
                    aa += u * u; ab += u * v; bb += v * v; ax += u * px[k]; bx += v * px[k];
                }
                float all = aa * bb - ab * ab;
                if (math.abs(all) < 1e-4f) return block & 0xffff;
                int a = math.clamp((int)math.round((ax * bb - bx * ab) / all), 0, 255), b = math.clamp((int)math.round((bx * aa - ax * ab) / all), 0, 255);
                return a > b ? (ulong)(a | b << 8) : block & 0xffff;
            }
        }
    }
}
