using System.Collections.Generic;
using Unity.Burst;
using Unity.Collections;
using Unity.Jobs;
using Unity.Mathematics;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// Baked light in BC6H, without stains. Unity's own encoder is off by a tenth here and there, in one colour more than in the
    /// others, and on a plain wall that is a green or a pink patch. This tries the four ways to write a block that has one run of
    /// colours and four of the ten for two, where one light ends and another begins, and keeps Unity's where that is nearer. Only
    /// what somebody reads counts.
    /// </summary>
    public static class LightBlocks
    {
        /// <summary>What a wrong colour counts against a wrong brightness, and a block that is off as a whole against one that is grainy; and how many ways to part it are tried.</summary>
        public static float Colour = 10, Leaning = 4;
        public static int Tries = 8;

        // In steps of 255, without what is only brightness.
        private const float Passes = 5;

        /// <summary>The same light as it is, in four times the room.</summary>
        public static Texture2D Whole(string name, int w, int h, List<(Color[] c, int w, int h)> levels)
        {
            var picture = new Texture2D(w, h, TextureFormat.RGB9e5Float, true, true) { name = name };
            for (int m = 0; m < levels.Count && m < picture.mipmapCount; m++)
                picture.SetPixelData(System.Array.ConvertAll(levels[m].c, c =>
                {
                    // Three numbers of nine bits that share one of five.
                    float most = Mathf.Clamp(Mathf.Max(c.r, c.g, c.b), 0, 65408);
                    int by = Mathf.Max(-16, most > 0 ? Mathf.FloorToInt(Mathf.Log(most, 2)) : -16) + 16;
                    if (Mathf.FloorToInt(most / Mathf.Pow(2, by - 24) + 0.5f) > 511) by++;
                    uint Part(float v) => (uint)Mathf.Clamp(Mathf.FloorToInt(Mathf.Max(0, v) / Mathf.Pow(2, by - 24) + 0.5f), 0, 511);
                    return Part(c.r) | Part(c.g) << 9 | Part(c.b) << 18 | (uint)by << 27;
                }), m);
            return picture;
        }

        // Which texels are in the second run of colours, for each of the 32 ways to part a block, a bit for each from the first on.
        private static readonly ushort[] Parted =
        {
            0xcccc, 0x8888, 0xeeee, 0xecc8, 0xc880, 0xfeec, 0xfec8, 0xec80, 0xc800, 0xffec, 0xfe80, 0xe800, 0xffe8, 0xff00, 0xfff0, 0xf000,
            0xf710, 0x008e, 0x7100, 0x08ce, 0x008c, 0x7310, 0x3100, 0x8cce, 0x088c, 0x3110, 0x6666, 0x366c, 0x17e8, 0x0ff0, 0x718e, 0x399c
        };
        // And the texel of the second run that has a bit less.
        private static readonly byte[] Less = { 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 2, 8, 2, 2, 8, 8, 15, 2, 8, 2, 2, 8, 8, 2, 2 };

        // Where the bits of the four ends go: w and x are those of the first run, y and z of the second. From Microsoft's description of the format.
        private static readonly string[] Written =
        {
            "gy4 by4 bz4 rw0-9 gw0-9 bw0-9 rx0-4 gz4 gy0-3 gx0-4 bz0 gz0-3 bx0-4 bz1 by0-3 ry0-4 bz2 rz0-4 bz3",
            "gy5 gz4 gz5 rw0-6 bz0 bz1 by4 gw0-6 by5 bz2 gy4 bw0-6 bz3 bz5 bz4 rx0-5 gy0-3 gx0-5 gz0-3 bx0-5 by0-3 ry0-5 rz0-5",
            "rw0-8 by4 gw0-8 gy4 bw0-8 bz4 rx0-4 gz4 gy0-3 gx0-4 bz0 gz0-3 bx0-4 bz1 by0-3 ry0-4 bz2 rz0-4 bz3",
            "rw0-5 gz4 bz0 bz1 by4 gw0-5 gy5 by5 bz2 gy4 bw0-5 gz5 bz3 bz5 bz4 rx0-5 gy0-3 gx0-5 gz0-3 bx0-5 by0-3 ry0-5 rz0-5"
        };

        // One number for each bit: which of the twelve values it is of, times 16, and which bit of that.
        private static byte[] Places()
        {
            var all = new List<byte>();
            foreach (string way in Written)
            {
                int start = all.Count;
                foreach (string part in way.Split(' '))
                {
                    int value = "wxyz".IndexOf(part[1]) * 3 + "rgb".IndexOf(part[0]);
                    string[] span = part.Substring(2).Split('-');
                    for (int i = int.Parse(span[0]); i <= int.Parse(span[span.Length - 1]); i++) all.Add((byte)(value * 16 + i));
                }
                while (all.Count < start + 80) all.Add(255);
            }
            return all.ToArray();
        }

        /// <summary>Improves one level of a picture that Unity has compressed. counts: how much of each texel is seen, of 1.</summary>
        /// <returns>Of what is seen, how much has a colour that is off by more than an eye lets pass.</returns>
        public static float Better(Texture2D picture, int level, Color[] light, float[] counts)
        {
            int w = Mathf.Max(1, picture.width >> level), h = Mathf.Max(1, picture.height >> level);
            if (w < 4 || h < 4) return default;
            var job = new Fit
            {
                w = w,
                light = new NativeArray<Color>(light, Allocator.TempJob).Reinterpret<float4>(),
                counts = new NativeArray<float>(counts, Allocator.TempJob),
                theirs = new NativeArray<Color>(picture.GetPixels(level), Allocator.TempJob).Reinterpret<float4>(),
                blocks = picture.GetPixelData<ulong2>(level),
                colour = Colour,
                lean = Leaning,
                tries = Tries,
                parted = new NativeArray<ushort>(Parted, Allocator.TempJob),
                less = new NativeArray<byte>(Less, Allocator.TempJob),
                places = new NativeArray<byte>(Places(), Allocator.TempJob),
                after = new NativeArray<float>(w / 4 * (h / 4), Allocator.TempJob)
            };
            job.Schedule(job.after.Length, 64).Complete();
            // Read back by somebody else, every block has to be what was meant.
            Color[] shown = picture.GetPixels(level);
            var check = new Check { w = w, light = job.light, counts = job.counts, shown = new NativeArray<Color>(shown, Allocator.TempJob).Reinterpret<float4>(), meant = job.after, wrong = new NativeArray<int>(job.after.Length, Allocator.TempJob), off = new NativeArray<float2>(job.after.Length, Allocator.TempJob) };
            check.Schedule(job.after.Length, 64).Complete();
            int wrong = 0;
            foreach (int one in check.wrong) wrong += one;
            double off = 0, all = 0;
            foreach (float2 one in check.off) { off += one.x; all += one.y; }
            check.shown.Dispose(); check.wrong.Dispose(); check.off.Dispose();
            job.light.Dispose(); job.counts.Dispose(); job.theirs.Dispose(); job.after.Dispose(); job.parted.Dispose(); job.less.Dispose(); job.places.Dispose();
            if (wrong > 0) throw new System.Exception($"{picture.name}: {wrong} blocks of light do not say what they should");
            return all > 0 ? (float)(off / all) : 0;
        }


        public struct ulong2 { public ulong a, b; }

        [BurstCompile]
        private struct Check : IJobParallelFor
        {
            public int w;
            [ReadOnly] public NativeArray<float4> light, shown;
            [ReadOnly] public NativeArray<float> counts;
            [ReadOnly] public NativeArray<float> meant;
            public NativeArray<int> wrong;
            public NativeArray<float2> off;

            public void Execute(int block)
            {
                float worst = 0;
                for (int k = 0; k < 16; k++)
                {
                    int i = (block / (w / 4) * 4 + k / 4) * w + block % (w / 4) * 4 + k % 4;
                    if (counts[i] <= 0) continue;
                    float3 by = Fit.Seen(shown[i].xyz) - Fit.Seen(math.clamp(light[i].xyz, 0, 65000));
                    worst = math.max(worst, math.cmax(math.abs(by)));
                    off[block] += new float2(math.length(by - math.csum(by) / 3) > Passes ? counts[i] : 0, counts[i]);
                }
                wrong[block] = math.abs(worst - meant[block]) > 0.5f ? 1 : 0;
            }
        }

        [BurstCompile]
        private struct Fit : IJobParallelFor
        {
            public int w;
            [ReadOnly] public NativeArray<float4> light, theirs;
            [ReadOnly] public NativeArray<float> counts;
            [ReadOnly] public NativeArray<ushort> parted;
            [ReadOnly] public NativeArray<byte> less, places;
            [NativeDisableParallelForRestriction] public NativeArray<ulong2> blocks;
            public NativeArray<float> after;

            // What a screen shows of it, in steps.
            public static float3 Seen(float3 v) => 255 * math.pow(math.max(v, 0), 1 / 2.2f);

            public float colour, lean;
            public int tries;

            // A wrong colour is seen sooner than a wrong brightness.
            private float Wrong(float3 off)
            {
                float mean = math.csum(off) / 3;
                return math.lengthsq(off) + colour * math.lengthsq(off - mean);
            }

            // All of a block off to the same side is what makes a stain. Grain is not seen.
            private float Lean(float3 sum, float used) => lean * Wrong(sum) / used;

            private static float3 Open(int3 q, int bits)
            {
                float3 v = math.floor((float3)((q * 2 + 1) * (1 << 16 - bits)) / 2);
                return math.select(math.select(v, 65535, q == (1 << bits) - 1), 0, q == 0);
            }

            private static int Share(int n) => (n * 64 + 7) / 15;

            private static int ShareOfEight(int n) => (n * 64 + 3) / 7;

            private static float3 Value(float3 a, float3 b, int s)
            {
                int3 v = ((int3)a * (64 - s) + (int3)b * s + 32) >> 6;
                v = (v * 31) >> 6;
                return new float3(math.f16tof32((uint)v.x), math.f16tof32((uint)v.y), math.f16tof32((uint)v.z));
            }

            public void Execute(int block)
            {
                int bw = w / 4, x = block % bw * 4, y = block / bw * 4;
                var seen = new NativeArray<float3>(16, Allocator.Temp);
                var at = new NativeArray<float3>(16, Allocator.Temp);
                var much = new NativeArray<float3>(16, Allocator.Temp);
                var share = new NativeArray<float>(16, Allocator.Temp);
                float old = 0, oldWorst = 0;
                float3 leans = 0;
                float used = 0;
                var count = new NativeArray<float>(16, Allocator.Temp);
                for (int k = 0; k < 16; k++)
                {
                    int i = (y + k / 4) * w + x + k % 4;
                    if (counts[i] <= 0) continue;
                    used += count[k] = counts[i];
                    float3 v = math.clamp(light[i].xyz, 0, 65000);
                    seen[k] = Seen(v);
                    at[k] = new float3(math.f32tof16(v.x), math.f32tof16(v.y), math.f32tof16(v.z)) * 64 / 31;
                    // One step of these numbers is a part of the value, and a part of something dark is hardly seen.
                    much[k] = count[k] * (seen[k] + 2) * (seen[k] + 2);
                    float3 off = Seen(theirs[i].xyz) - seen[k];
                    old += count[k] * Wrong(off);
                    leans += count[k] * off;
                    oldWorst = math.max(oldWorst, math.cmax(math.abs(off)));
                }
                after[block] = oldWorst;
                if (used == 0) return;
                old += Lean(leans, used);

                uint everything = 0;
                for (int k = 0; k < 16; k++) if (much[k].x > 0) everything |= 1u << k;
                Ends(at, much, share, everything, 16, 4, out float3 a, out float3 b);

                float least = old;
                for (int mode = 0; mode < 4; mode++)
                {
                    int bits = mode == 0 ? 10 : mode == 1 ? 11 : mode == 2 ? 12 : 16, step = mode == 0 ? 10 : mode == 1 ? 9 : mode == 2 ? 8 : 4;
                    int top = (1 << bits) - 1, reach = 1 << step - 1;
                    for (int nudge = 0; nudge < 3; nudge++)
                    {
                        // As near as it goes, and with the far end as near as this way of writing reaches from the near one, or both in the middle.
                        float unit = 1 << 16 - bits;
                        int3 p = math.clamp((int3)math.floor(a / unit), 0, top), q = math.clamp((int3)math.floor(b / unit), 0, top);
                        if (mode > 0)
                        {
                            bool3 far = math.abs(q - p) >= reach;
                            if (math.any(far))
                            {
                                if (nudge == 2 || math.any(math.abs(q - p) >= reach * 2)) break;
                                int3 middle = (p + q) / 2;
                                p = math.select(p, math.clamp(middle - math.select(new int3(-reach / 2), new int3(reach / 2), q > p), 0, top), far);
                                q = math.clamp(p + math.clamp(q - p, 1 - reach, reach - 1), 0, top);
                            }
                        }
                        if (nudge == 1) { p = math.clamp(p + 1, 0, top); q = mode > 0 ? math.clamp(p + math.clamp(q - p, 1 - reach, reach - 1), 0, top) : q; }
                        if (nudge == 2) q = mode > 0 ? math.clamp(p + math.clamp(q + 1 - p, 1 - reach, reach - 1), 0, top) : math.clamp(q + 1, 0, top);
                        float3 from = Open(p, bits), to = Open(q, bits);
                        var shown = new FixedList512Bytes<float3>();
                        for (int n = 0; n < 16; n++) shown.Add(Seen(Value(from, to, Share(n))));
                        float e = 0, worst = 0;
                        float3 all = 0;
                        ulong picks = 0;
                        for (int k = 0; k < 16; k++)
                        {
                            if (much[k].x == 0) continue;
                            float best = float.MaxValue;
                            int pick = 0;
                            for (int n = 0; n < 16; n++) { float o = Wrong(shown[n] - seen[k]); if (o < best) { best = o; pick = n; } }
                            picks |= (ulong)pick << 4 * k;
                            e += count[k] * best;
                            worst = math.max(worst, math.cmax(math.abs(shown[pick] - seen[k])));
                            all += count[k] * (shown[pick] - seen[k]);
                        }
                        e += Lean(all, used);
                        if (e >= least) continue;
                        least = e;
                        after[block] = worst;
                        blocks[block] = Written(mode, bits, step, p, q, picks);
                    }
                }
                // Nobody sees less than half a step.
                if (least > used * 0.25f) Two(block, seen, at, much, share, count, everything, used, ref least);
            }

            /// <summary>The two ends of the run that fits these texels best, and how far off it still is.</summary>
            private static float Ends(NativeArray<float3> at, NativeArray<float3> much, NativeArray<float> share, uint which, int steps, int turns, out float3 a, out float3 b)
            {
                float3 sum = 0, mean = 0;
                for (int k = 0; k < 16; k++) if ((which >> k & 1) != 0) { sum += much[k]; mean += much[k] * at[k]; }
                a = b = 0;
                if (sum.x == 0) return 0;
                mean /= sum;
                // The longest way through the colours.
                float3 scale = math.sqrt(sum / math.countbits(which)), way = 1;
                float3 xx = 0, xy = 0; // the spread, as rr gg bb and rg gb br
                for (int k = 0; k < 16; k++) if ((which >> k & 1) != 0) { float3 d = (at[k] - mean) * math.sqrt(much[k]); xx += d * d; xy += d * d.yzx; }
                for (int turn = 0; turn < 6; turn++)
                {
                    float3 next = xx * way + xy * way.yzx + xy.zxy * way.zxy;
                    float size = math.length(next);
                    if (size < 1e-3f) break;
                    way = next / size;
                }
                float low = float.MaxValue, high = float.MinValue;
                for (int k = 0; k < 16; k++) if ((which >> k & 1) != 0) { float t = math.dot((at[k] - mean) * scale, way); low = math.min(low, t); high = math.max(high, t); }
                a = math.clamp(mean + way * low / scale, 0, 65535);
                b = math.clamp(mean + way * high / scale, 0, 65535);
                // What lies beside that way is lost whatever the ends are.
                float beside = math.csum(xx) - math.dot(way, xx * way + xy * way.yzx + xy.zxy * way.zxy);
                // And then the two ends that fit best, a few times over.
                for (int turn = 0; turn < turns; turn++)
                {
                    float3 aa = 0, ab = 0, bb = 0, ax = 0, bx = 0;
                    for (int k = 0; k < 16; k++)
                    {
                        if ((which >> k & 1) == 0) continue;
                        float best = float.MaxValue;
                        for (int n = 0; n < steps; n++)
                        {
                            float s = (steps == 16 ? Share(n) : ShareOfEight(n)) / 64f;
                            float3 d = math.lerp(a, b, s) - at[k];
                            float e = math.csum(much[k] * d * d);
                            if (e < best) { best = e; share[k] = s; }
                        }
                        float v = share[k], u = 1 - v;
                        aa += much[k] * u * u; ab += much[k] * u * v; bb += much[k] * v * v;
                        ax += much[k] * u * at[k]; bx += much[k] * v * at[k];
                    }
                    float3 all = aa * bb - ab * ab;
                    if (math.cmin(all / (sum * sum)) < 1e-5f) break;
                    a = math.clamp((ax * bb - bx * ab) / all, 0, 65535);
                    b = math.clamp((bx * aa - ax * ab) / all, 0, 65535);
                }
                return beside;
            }

            /// <summary>Two runs of colours.</summary>
            private void Two(int block, NativeArray<float3> seen, NativeArray<float3> at, NativeArray<float3> much, NativeArray<float> share, NativeArray<float> count, uint everything, float used, ref float least)
            {
                // The few ways of parting it that lose least beside their two runs.
                var lost = new FixedList512Bytes<float>();
                for (int way = 0; way < 32; way++)
                    lost.Add(Ends(at, much, share, everything & ~(uint)parted[way], 8, 0, out _, out _) + Ends(at, much, share, everything & parted[way], 8, 0, out _, out _));
                for (int tried = 0; tried < tries; tried++)
                {
                    int way = 0;
                    for (int n = 1; n < 32; n++) if (lost[n] < lost[way]) way = n;
                    lost[way] = float.MaxValue;
                    uint second = parted[way];
                    Ends(at, much, share, everything & ~second, 8, 3, out float3 w, out float3 x);
                    Ends(at, much, share, everything & second, 8, 3, out float3 y, out float3 z);
                    if ((everything & ~second) == 0) { w = y; x = z; }
                    if ((everything & second) == 0) { y = w; z = x; }
                    int last = less[way];
                    // Those two texels are always in the near half of their run.
                    if (math.csum(much[0] * (at[0] - x) * (at[0] - x)) < math.csum(much[0] * (at[0] - w) * (at[0] - w))) { float3 t = w; w = x; x = t; }
                    if (math.csum(much[last] * (at[last] - z) * (at[last] - z)) < math.csum(much[last] * (at[last] - y) * (at[last] - y))) { float3 t = y; y = z; z = t; }
                    for (int mode = 0; mode < 4; mode++)
                    {
                        int bits = mode == 0 ? 10 : mode == 1 ? 7 : mode == 2 ? 9 : 6, step = mode == 0 || mode == 2 ? 5 : 6, top = (1 << bits) - 1, reach = 1 << step - 1;
                        float unit = 1 << 16 - bits;
                        int3 p = Near(w, unit, top), q = Near(x, unit, top), r = Near(y, unit, top), s = Near(z, unit, top);
                        if (mode < 3)
                        {
                            q = math.clamp(p + math.clamp(q - p, -reach, reach - 1), 0, top);
                            r = math.clamp(p + math.clamp(r - p, -reach, reach - 1), 0, top);
                            s = math.clamp(p + math.clamp(s - p, -reach, reach - 1), 0, top);
                        }
                        var shown = new FixedList512Bytes<float3>();
                        float3 from = Open(p, bits), to = Open(q, bits);
                        for (int n = 0; n < 8; n++) shown.Add(Seen(Value(from, to, ShareOfEight(n))));
                        from = Open(r, bits); to = Open(s, bits);
                        for (int n = 0; n < 8; n++) shown.Add(Seen(Value(from, to, ShareOfEight(n))));
                        float e = 0, worst = 0;
                        float3 all = 0;
                        ulong picks = 0;
                        for (int k = 0; k < 16; k++)
                        {
                            if (much[k].x == 0) continue;
                            int run = (int)(second >> k & 1) * 8, many = k == 0 || k == last ? 4 : 8, pick = 0;
                            float best = float.MaxValue;
                            for (int n = 0; n < many; n++) { float o = Wrong(shown[run + n] - seen[k]); if (o < best) { best = o; pick = n; } }
                            picks |= (ulong)pick << 4 * k;
                            e += count[k] * best;
                            worst = math.max(worst, math.cmax(math.abs(shown[run + pick] - seen[k])));
                            all += count[k] * (shown[run + pick] - seen[k]);
                        }
                        e += Lean(all, used);
                        if (e >= least) continue;
                        least = e;
                        after[block] = worst;
                        var made = new ulong2();
                        int bit = 0;
                        Put(ref made, ref bit, mode == 0 ? 0u : mode == 1 ? 1u : mode == 2 ? 14u : 30u, mode < 2 ? 2 : 5);
                        if (mode < 3) { q -= p; r -= p; s -= p; }
                        for (int i = mode * 80; i < mode * 80 + 80 && places[i] != 255; i++)
                        {
                            int value = places[i] >> 4;
                            int3 of = value < 3 ? p : value < 6 ? q : value < 9 ? r : s;
                            Put(ref made, ref bit, (uint)(of[value % 3] >> (places[i] & 15)) & 1, 1);
                        }
                        Put(ref made, ref bit, (uint)way, 5);
                        for (int k = 0; k < 16; k++) Put(ref made, ref bit, (uint)(picks >> 4 * k) & 7, k == 0 || k == last ? 2 : 3);
                        blocks[block] = made;
                    }
                }
            }

            private static int3 Near(float3 v, float unit, int top) => math.clamp((int3)math.floor(v / unit), 0, top);

            private static ulong2 Written(int mode, int bits, int step, int3 p, int3 q, ulong picks)
            {
                // The first texel has a bit less, and so is always in the first half.
                if ((picks & 8) != 0) { int3 t = p; p = q; q = t; picks = ~picks; }
                var to = new ulong2();
                int at = 0;
                Put(ref to, ref at, mode == 0 ? 3u : mode == 1 ? 7u : mode == 2 ? 11u : 15u, 5);
                for (int c = 0; c < 3; c++) Put(ref to, ref at, (uint)p[c] & 1023, 10);
                for (int c = 0; c < 3; c++)
                {
                    Put(ref to, ref at, (uint)(mode == 0 ? q[c] : q[c] - p[c]) & (1u << step) - 1, step);
                    // What is left of the near end, from the top.
                    for (int i = bits - 1; i >= 10 && mode > 0; i--) Put(ref to, ref at, (uint)p[c] >> i & 1, 1);
                }
                Put(ref to, ref at, (uint)(picks & 7), 3);
                to.b |= picks >> 4 << 4;
                return to;
            }

            private static void Put(ref ulong2 to, ref int at, uint what, int bits)
            {
                for (int i = 0; i < bits; i++, at++)
                {
                    ulong bit = what >> i & 1;
                    if (at < 64) to.a |= bit << at; else to.b |= bit << at - 64;
                }
            }
        }
    }
}
