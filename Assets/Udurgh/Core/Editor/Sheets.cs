using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace Udurgh.Editor
{
    /// <summary>
    /// Lays the baked light out again for a PC's build. The lightmapper packs its patches so close that two often lie in one
    /// block of 4 by 4 texels, and a compressed block with two colours in it stains both, so the light had to go uncompressed.
    /// Here each patch moves by whole texels to blocks of its own. Nothing is sampled again, and every texel keeps its
    /// value. Then the light can be compressed, to a quarter. Each room gets a sheet to itself, so that a graphics card can let go of the
    /// light of rooms that nobody is in. It works on the copy of the scene that is being built.
    /// </summary>
    public static class Sheets
    {
        /// <summary>False, and a build has the light as it was baked.</summary>
        public static bool Apart = true;

        // A texel that is reached into by less than this has no weight worth keeping.
        private const float Edge = 1 / 64f;
        private const int Block = 4, Widest = 4096;

        public class Build : IProcessSceneWithReport
        {
            // After Settled, which gives each mesh its place on the light, and before anything changes its corners.
            public int callbackOrder => -2500;
            public void OnProcessScene(Scene scene, BuildReport report) => Must.Do("light sheets", () =>
            {
                // Playing in the editor is not worth the wait.
                if (report == null || !Apart || Phones.Here) return;
                Debug.Log("[Udurgh] " + Run(scene));
            });
        }

        private class Chart
        {
            public int part;            // whose
            public int x, y, w, h;      // what it reads of the old sheet, in texels
            public ulong[] reads;       // a bit for each texel of that, row by row
            public int stride;          // words in a row
            public float[] shows;       // how much of each texel is seen
            public int phaseX, phaseY;  // how far into a block it starts
            public int bw, bh, blocks;
            public ulong[] takes;       // a bit for each block
            public int bstride;
            public int toX, toY;        // where it goes, in blocks
            public bool Reads(int i, int j) => (reads[j * stride + (i >> 6)] >> (i & 63) & 1) != 0;
            public bool Takes(int i, int j) => (takes[j * bstride + (i >> 6)] >> (i & 63) & 1) != 0;
        }

        private class Part
        {
            public MeshRenderer r;
            public MeshFilter filter;
            public Vector2[] uv;        // in texels of the old sheet, where whole numbers are the middles
            public int[] chart;         // of each corner, or -1
            public List<Chart> charts;
            public int from, room;
        }

        /// <summary>What they are compressed to. RGBAHalf and RGBA32 are not at all, to see what is the compression's doing.</summary>
        public static TextureFormat Light = TextureFormat.BC6H, Way = TextureFormat.BC7;

        /// <summary>A room keeps its light as it was baked if more of it than this would have another colour.</summary>
        public static float Stained = 0.05f;

        /// <summary>What became of each room's.</summary>
        public static readonly List<string> Told = new List<string>();

        /// <returns>What it did, in words.</returns>
        public static string Run(Scene scene)
        {
            var clock = System.Diagnostics.Stopwatch.StartNew();
            Told.Clear();
            LightmapData[] old = LightmapSettings.lightmaps;
            Room[] rooms = scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<Room>(true)).ToArray();
            var parts = new List<Part>();
            var meshes = new List<int[]>();
            foreach (var r in scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<Renderer>(true)))
            {
                if (r.lightmapIndex < 0 || r.lightmapIndex >= old.Length) continue;
                var filter = r.GetComponent<MeshFilter>();
                if (!(r is MeshRenderer plain) || filter == null || filter.sharedMesh == null || plain.enlightenVertexStream != null) return $"the light stays as it was baked: {r.name} is not understood";
                Texture2D map = old[r.lightmapIndex].lightmapColor;
                Mesh mesh = filter.sharedMesh;
                Vector2[] uv = mesh.uv2.Length == mesh.vertexCount ? mesh.uv2 : mesh.uv;
                if (map == null || uv.Length != mesh.vertexCount) return $"the light stays as it was baked: {r.name} has no place on it";
                Vector4 st = r.lightmapScaleOffset;
                for (int i = 0; i < uv.Length; i++) uv[i] = new Vector2((uv[i].x * st.x + st.z) * map.width - 0.5f, (uv[i].y * st.y + st.w) * map.height - 0.5f);
                parts.Add(new Part { r = plain, filter = filter, uv = uv, from = r.lightmapIndex, room = Array.IndexOf(rooms, r.GetComponentInParent<Room>(true)) });
                meshes.Add(mesh.triangles);
            }
            if (parts.Count == 0) return "there is no baked light to lay out";

            Parallel.For(0, parts.Count, i => Cut(parts[i], i, meshes[i]));
            var wide = old.Select(m => m.lightmapColor == null ? 0 : m.lightmapColor.width).ToArray();
            var high = old.Select(m => m.lightmapColor == null ? 0 : m.lightmapColor.height).ToArray();
            var light = new Dictionary<int, Color[]>();
            var way = new Dictionary<int, Color32[]>();
            foreach (int i in parts.Select(p => p.from).Distinct())
            {
                light[i] = Pixels(old[i].lightmapColor).GetPixels();
                if (old[i].lightmapDir != null) way[i] = Pixels(old[i].lightmapDir).GetPixels32();
            }

            var now = new List<LightmapData>();
            double before = old.SelectMany(m => new Texture[] { m.lightmapColor, m.lightmapDir }).Where(t => t != null).Distinct().Sum(Size), after = 0;
            long texels = 0, taken = 0;
            foreach (var room in parts.GroupBy(p => p.room).OrderBy(g => g.Key))
            {
                var charts = room.SelectMany(p => p.charts).ToList();
                foreach (var sheet in Pack(charts))
                {
                    int w = sheet.w * Block, h = sheet.h * Block;
                    texels += (long)w * h;
                    taken += sheet.charts.Sum(c => (long)c.blocks) * Block * Block;
                    string name = (room.Key < 0 ? "World" : rooms[room.Key].id) + (sheet.number == 0 ? "" : " " + (sheet.number + 1));
                    var colours = new Color[w * h];
                    var ways = way.Count > 0 ? new Color[w * h] : null;
                    Parallel.ForEach(sheet.charts, c => Move(c, parts[c.part].from, wide[parts[c.part].from], high[parts[c.part].from], light, way, colours, ways, w));
                    var like = old[room.First().from];
                    var made = new LightmapData { lightmapColor = Finish(name + " light", colours, w, h, like.lightmapColor, TextureFormat.RGBAHalf, Light) };
                    if (ways != null) made.lightmapDir = Finish(name + " way", ways, w, h, like.lightmapDir, TextureFormat.RGBA32, Way);
                    after += Size(made.lightmapColor) + Size(made.lightmapDir);
                    foreach (Chart c in sheet.charts) c.part = ~c.part; // laid, on the sheet that is now[now.Count]
                    foreach (Part p in room.Where(p => p.charts.Count > 0 && p.charts.All(c => c.part < 0) && p.chart != null)) Write(p, now.Count, w, h);
                    now.Add(made);
                }
            }
            if (parts.Any(p => p.chart != null)) throw new Exception("some of the light was not laid out");
            LightmapSettings.lightmaps = now.ToArray();
            return $"the light of {parts.Count} parts in {parts.Sum(p => (long)p.charts.Count)} patches is on {now.Count} sheets, each patch in blocks of its own: {before / 1e6:0.0} -> {after / 1e6:0.0} MB, {taken * 100.0 / texels:0}% full, {clock.Elapsed.TotalSeconds:0} s\n" + string.Join("\n", Told);
        }

        private static double Size(Texture t) => t == null ? 0 : t is Texture2D flat ? Enumerable.Range(0, flat.mipmapCount).Sum(m => (double)UnityEngine.Experimental.Rendering.GraphicsFormatUtility.ComputeMipmapSize(Math.Max(1, flat.width >> m), Math.Max(1, flat.height >> m), flat.graphicsFormat)) : 0;

        // Which corners hang together on the sheet, and which texels each such patch reads.
        private static void Cut(Part part, int index, int[] t)
        {
            Vector2[] uv = part.uv;
            int n = uv.Length;
            var leader = new int[n];
            int Find(int i) { while (leader[i] != i) i = leader[i] = leader[leader[i]]; return i; }
            var places = new Dictionary<Vector2, int>(n);
            for (int i = 0; i < n; i++) { leader[i] = i; if (places.TryGetValue(uv[i], out int same)) leader[i] = same; else places[uv[i]] = i; }
            for (int i = 0; i < t.Length; i += 3) { leader[Find(t[i + 1])] = Find(t[i]); leader[Find(t[i + 2])] = Find(t[i]); }
            var number = new Dictionary<int, int>();
            part.chart = new int[n];
            for (int i = 0; i < n; i++) part.chart[i] = -1;
            foreach (int i in t) { int l = Find(i); if (!number.TryGetValue(l, out int c)) number[l] = c = number.Count; part.chart[i] = c; }
            var low = new Vector2[number.Count];
            var high = new Vector2[number.Count];
            for (int i = 0; i < low.Length; i++) { low[i] = Vector2.one * float.MaxValue; high[i] = -low[i]; }
            for (int i = 0; i < n; i++) { int c = part.chart[i]; if (c < 0) continue; low[c] = Vector2.Min(low[c], uv[i]); high[c] = Vector2.Max(high[c], uv[i]); }
            part.charts = new List<Chart>(low.Length);
            for (int c = 0; c < low.Length; c++)
            {
                int x = Mathf.FloorToInt(low[c].x + Edge), y = Mathf.FloorToInt(low[c].y + Edge);
                int w = Mathf.Max(1, Mathf.CeilToInt(high[c].x - Edge) - x + 1), h = Mathf.Max(1, Mathf.CeilToInt(high[c].y - Edge) - y + 1);
                int stride = (w + 63) >> 6;
                part.charts.Add(new Chart { part = index, x = x, y = y, w = w, h = h, stride = stride, reads = new ulong[stride * h], shows = new float[w * h] });
            }
            const float reach = 1 - Edge;
            for (int i = 0; i < t.Length; i += 3)
            {
                Chart c = part.charts[part.chart[t[i]]];
                Vector2 o = new Vector2(c.x, c.y), p0 = uv[t[i]] - o, p1 = uv[t[i + 1]] - o, p2 = uv[t[i + 2]] - o;
                float turn = (p1.x - p0.x) * (p2.y - p0.y) - (p2.x - p0.x) * (p1.y - p0.y) < 0 ? -1 : 1;
                int x0 = Mathf.Max(0, Mathf.FloorToInt(Mathf.Min(p0.x, p1.x, p2.x) + Edge)), x1 = Mathf.Min(c.w - 1, Mathf.CeilToInt(Mathf.Max(p0.x, p1.x, p2.x) - Edge));
                int y0 = Mathf.Max(0, Mathf.FloorToInt(Mathf.Min(p0.y, p1.y, p2.y) + Edge)), y1 = Mathf.Min(c.h - 1, Mathf.CeilToInt(Mathf.Max(p0.y, p1.y, p2.y) - Edge));
                // A point takes from a texel that is less than one away, across and up. So it is a square against a triangle.
                bool Clear(Vector2 a, Vector2 b, float x, float y)
                {
                    float ex = b.x - a.x, ey = b.y - a.y;
                    return turn * (ex * (y - a.y) - ey * (x - a.x)) + reach * (Mathf.Abs(ex) + Mathf.Abs(ey)) <= 0 && (ex != 0 || ey != 0);
                }
                for (int y = y0; y <= Mathf.Max(y0, y1); y++)
                    for (int x = x0; x <= Mathf.Max(x0, x1); x++)
                        if (y < c.h && x < c.w && !Clear(p0, p1, x, y) && !Clear(p1, p2, x, y) && !Clear(p2, p0, x, y)) c.reads[y * c.stride + (x >> 6)] |= 1ul << (x & 63);
            }
            for (int i = 0; i < t.Length; i += 3) Show(part.charts[part.chart[t[i]]], uv[t[i]], uv[t[i + 1]], uv[t[i + 2]]);
            foreach (Chart c in part.charts) Phase(c);
        }

        // Sixteen points to a texel, and each of them shows something of four.
        private static void Show(Chart c, Vector2 p0, Vector2 p1, Vector2 p2)
        {
            const float step = 0.25f;
            var o = new Vector2(c.x, c.y);
            p0 -= o; p1 -= o; p2 -= o;
            float area = (p1.x - p0.x) * (p2.y - p0.y) - (p2.x - p0.x) * (p1.y - p0.y);
            if (Mathf.Abs(area) < 1e-9f) return;
            int x0 = Mathf.CeilToInt(Mathf.Min(p0.x, p1.x, p2.x) / step - 0.5f), x1 = Mathf.FloorToInt(Mathf.Max(p0.x, p1.x, p2.x) / step - 0.5f);
            int y0 = Mathf.CeilToInt(Mathf.Min(p0.y, p1.y, p2.y) / step - 0.5f), y1 = Mathf.FloorToInt(Mathf.Max(p0.y, p1.y, p2.y) / step - 0.5f);
            for (int j = y0; j <= y1; j++)
                for (int i = x0; i <= x1; i++)
                {
                    float x = (i + 0.5f) * step, y = (j + 0.5f) * step;
                    float a = ((p1.x - x) * (p2.y - y) - (p2.x - x) * (p1.y - y)) / area, b = ((p2.x - x) * (p0.y - y) - (p0.x - x) * (p2.y - y)) / area;
                    if (a < 0 || b < 0 || a + b > 1) continue;
                    int fx = Mathf.FloorToInt(x), fy = Mathf.FloorToInt(y);
                    for (int k = 0; k < 4; k++)
                    {
                        int tx = fx + k % 2, ty = fy + k / 2;
                        if (tx < 0 || ty < 0 || tx >= c.w || ty >= c.h) continue;
                        c.shows[ty * c.w + tx] += (1 - Mathf.Abs(x - tx)) * (1 - Mathf.Abs(y - ty)) * step * step;
                    }
                }
        }

        // It may start anywhere in a block. Wherever it takes the fewest.
        private static void Phase(Chart c)
        {
            if (c.reads.All(r => r == 0)) c.reads[0] = 1;
            c.blocks = int.MaxValue;
            for (int phase = 0; phase < Block * Block; phase++)
            {
                int px = phase % Block, py = phase / Block, bw = (c.w + px + Block - 1) / Block, bh = (c.h + py + Block - 1) / Block, stride = (bw + 63) >> 6;
                var takes = new ulong[stride * bh];
                for (int y = 0; y < c.h; y++)
                    for (int x = 0; x < c.w; x++)
                        if (c.Reads(x, y)) { int b = (x + px) / Block; takes[(y + py) / Block * stride + (b >> 6)] |= 1ul << (b & 63); }
                int blocks = 0;
                foreach (ulong all in takes) for (ulong left = all; left != 0; left &= left - 1) blocks++;
                if (blocks >= c.blocks) continue;
                c.blocks = blocks; c.takes = takes; c.bw = bw; c.bh = bh; c.bstride = stride; c.phaseX = px; c.phaseY = py;
            }
        }

        private class Sheet
        {
            public int w, h, number;
            public List<Chart> charts;
        }

        // The largest first, each in the first place where it fits. The many small ones fill what the large ones leave.
        private static IEnumerable<Sheet> Pack(List<Chart> charts)
        {
            charts.Sort((a, b) => b.blocks != a.blocks ? b.blocks.CompareTo(a.blocks) : b.bh != a.bh ? b.bh.CompareTo(a.bh) : a.part != b.part ? a.part.CompareTo(b.part) : a.y != b.y ? a.y.CompareTo(b.y) : a.x.CompareTo(b.x));
            long need = charts.Sum(c => (long)c.blocks);
            int wide = 64;
            while (wide < Widest / Block && ((long)wide * wide < need || wide < charts.Max(c => c.bw))) wide *= 2;
            int most = Widest / Block;
            // A part's patches have to be on one sheet. The largest room takes less than half of one, so there is only ever one.
            int stride = wide >> 6;
            var full = new ulong[stride * most];
            var open = new int[most]; // blocks that are free in each row
            for (int i = 0; i < most; i++) open[i] = wide;
            int last = 0;
            // Where a shape of this size was put last: nothing of its size fits before that.
            var begin = new Dictionary<(int, int, int), int>();
            foreach (Chart c in charts)
            {
                var size = (c.bw, c.bh, c.blocks);
                begin.TryGetValue(size, out int y);
                int first = -1;
                for (; y + c.bh <= most; y++)
                {
                    if (open[y] == 0) continue;
                    first = Fits(c, full, stride, wide, y);
                    if (first >= 0) break;
                }
                if (first < 0) throw new Exception("the light of one room does not fit on one sheet");
                begin[size] = y;
                c.toX = first; c.toY = y;
                for (int j = 0; j < c.bh; j++)
                    for (int i = 0; i < c.bw; i++)
                        if (c.Takes(i, j)) { full[(y + j) * stride + ((first + i) >> 6)] |= 1ul << ((first + i) & 63); open[y + j]--; }
                last = Mathf.Max(last, y + c.bh);
            }
            // Halves that come out whole for as many of its smaller copies as matter.
            yield return new Sheet { w = wide, h = Mathf.Min(most, (last + 15) / 16 * 16), charts = charts };
        }

        private static int Fits(Chart c, ulong[] full, int stride, int wide, int y)
        {
            for (int x = 0; x + c.bw <= wide; x++)
            {
                bool clash = false;
                for (int j = 0; j < c.bh && !clash; j++)
                    for (int k = 0; k < c.bstride && !clash; k++)
                    {
                        ulong mine = c.takes[j * c.bstride + k];
                        if (mine == 0) continue;
                        int at = x + k * 64, word = (y + j) * stride + (at >> 6), by = at & 63;
                        if ((full[word] & mine << by) != 0 || by > 0 && mine >> (64 - by) != 0 && (full[word + 1] & mine >> (64 - by)) != 0) clash = true;
                    }
                if (!clash) return x;
            }
            return -1;
        }

        // The light's alpha says how much of a texel is seen: a little of whatever is read at all, and nearly nothing of the rest.
        private const float Hardly = 0.001f;
        private static void Move(Chart c, int from, int wide, int high, Dictionary<int, Color[]> light, Dictionary<int, Color32[]> way, Color[] colours, Color[] ways, int w)
        {
            Color[] all = light[from];
            way.TryGetValue(from, out Color32[] turned);
            int left = c.toX * Block, low = c.toY * Block;
            for (int y = 0; y < c.h; y++)
                for (int x = 0; x < c.w; x++)
                {
                    if (!c.Reads(x, y)) continue;
                    int was = Mathf.Clamp(c.y + y, 0, high - 1) * wide + Mathf.Clamp(c.x + x, 0, wide - 1), now = (low + c.phaseY + y) * w + left + c.phaseX + x;
                    Color l = all[was];
                    l.a = Mathf.Clamp(c.shows[y * c.w + x], 0.02f, 1);
                    colours[now] = l;
                    if (ways != null && turned != null) ways[now] = turned[was];
                }
            // What nobody reads of its blocks is as what is read, which is easiest to compress.
            for (int j = 0; j < c.bh; j++)
                for (int i = 0; i < c.bw; i++)
                {
                    if (!c.Takes(i, j)) continue;
                    Color sum = Color.clear, way_ = Color.clear;
                    int n = 0;
                    for (int k = 0; k < Block * Block; k++)
                    {
                        int at = (low + j * Block + k / Block) * w + left + i * Block + k % Block;
                        if (colours[at].a <= Hardly) continue;
                        sum += colours[at]; n++;
                        if (ways != null) way_ += ways[at];
                    }
                    for (int k = 0; k < Block * Block; k++)
                    {
                        int at = (low + j * Block + k / Block) * w + left + i * Block + k % Block;
                        if (colours[at].a > Hardly) continue;
                        colours[at] = new Color(sum.r / n, sum.g / n, sum.b / n, Hardly);
                        if (ways != null) ways[at] = way_ / n;
                    }
                }
        }

        private static void Write(Part p, int sheet, int w, int h)
        {
            var uv = new Vector2[p.uv.Length];
            for (int i = 0; i < uv.Length; i++)
            {
                if (p.chart[i] < 0) continue;
                Chart c = p.charts[p.chart[i]];
                uv[i] = new Vector2((p.uv[i].x - c.x + c.toX * Block + c.phaseX + 0.5f) / w, (p.uv[i].y - c.y + c.toY * Block + c.phaseY + 0.5f) / h);
            }
            Mesh own = Object.Instantiate(p.filter.sharedMesh);
            own.name = p.filter.sharedMesh.name;
            own.uv2 = uv;
            p.filter.sharedMesh = own;
            p.r.lightmapIndex = sheet;
            p.r.lightmapScaleOffset = new Vector4(1, 1, 0, 0);
            p.chart = null;
        }

        // The smaller copies leave out what is nobody's, so that no dark comes in from between the patches.
        private static Texture2D Finish(string name, Color[] top, int w, int h, Texture2D like, TextureFormat plain, TextureFormat packed)
        {
            var levels = new List<(Color[] c, int w, int h)> { (top, w, h) };
            while (w > 1 || h > 1)
            {
                var (from, fw, fh) = levels[levels.Count - 1];
                w = Mathf.Max(1, fw / 2); h = Mathf.Max(1, fh / 2);
                var to = new Color[w * h];
                int tw = w, th = h;
                Parallel.For(0, th, y =>
                {
                    for (int x = 0; x < tw; x++)
                    {
                        Color sum = Color.clear;
                        float n = 0;
                        for (int k = 0; k < 4; k++)
                        {
                            Color c = from[Mathf.Min(fh - 1, y * 2 + k / 2) * fw + Mathf.Min(fw - 1, x * 2 + k % 2)];
                            // A direction's alpha is a number of its own. What is nobody's has nothing in it at all.
                            if (c.r == 0 && c.g == 0 && c.b == 0 && c.a == 0) continue;
                            sum += c; n++;
                        }
                        if (n > 0) to[y * tw + x] = sum / n;
                    }
                });
                levels.Add((to, w, h));
            }
            // What nobody reads must not cost what is beside it anything.
            var counts = packed == TextureFormat.BC6H ? levels.Select(l => Array.ConvertAll(l.c, c => c.a > Hardly * 2 ? Mathf.Min(1, c.a) : 0)).ToArray() : null;
            // And what is still empty is as the next smaller copy has it.
            for (int m = levels.Count - 2; m >= 0; m--)
            {
                var (c, cw, ch) = levels[m];
                var (less, lw, lh) = levels[m + 1];
                Parallel.For(0, ch, y => { for (int x = 0; x < cw; x++) { int i = y * cw + x; if (c[i].r == 0 && c[i].g == 0 && c[i].b == 0 && c[i].a == 0) c[i] = less[Mathf.Min(lh - 1, y / 2) * lw + Mathf.Min(lw - 1, x / 2)]; } });
            }
            var picture = new Texture2D(top.Length == 0 ? 4 : levels[0].w, levels[0].h, plain, true, true) { name = name };
            for (int m = 0; m < levels.Count && m < picture.mipmapCount; m++) picture.SetPixels(levels[m].c, m);
            picture.Apply(false);
            if (packed != plain) EditorUtility.CompressTexture(picture, packed, UnityEditor.TextureCompressionQuality.Best);
            if (picture.format != packed) throw new Exception($"{name} did not compress");
            if (packed == TextureFormat.BC6H)
            {
                float off = 0;
                for (int m = 0; m < levels.Count && m < picture.mipmapCount; m++) { float here = LightBlocks.Better(picture, m, levels[m].c, counts[m]); if (m == 0) off = here; }
                bool whole = off > Stained;
                if (whole)
                {
                    Object.DestroyImmediate(picture);
                    picture = LightBlocks.Whole(name, levels[0].w, levels[0].h, levels);
                }
                Told.Add($"{name}: the colour is off on {off:0.00%}{(whole ? ", so it stays as it is" : "")}");
                picture.Apply(false);
            }
            picture.filterMode = like.filterMode;
            picture.wrapMode = TextureWrapMode.Clamp;
            picture.anisoLevel = like.anisoLevel;
            // What the baked one says of itself: that it is light, and that it may be fetched as it is needed.
            using (var mine = new SerializedObject(picture))
            using (var its = new SerializedObject(like))
            {
                mine.FindProperty("m_LightmapFormat").intValue = its.FindProperty("m_LightmapFormat").intValue;
                mine.FindProperty("m_StreamingMipmaps").boolValue = its.FindProperty("m_StreamingMipmaps").boolValue;
                mine.FindProperty("m_IsReadable").boolValue = false;
                mine.ApplyModifiedPropertiesWithoutUndo();
            }
            return picture;
        }

        /// <summary>A baked texture in full, whatever it was imported as. The copy beside it is gone again at the end.</summary>
        private static Texture2D Pixels(Texture2D baked)
        {
            string path = AssetDatabase.GetAssetPath(baked), copy = Path.GetDirectoryName(path).Replace('\\', '/') + "/sheets-temp" + Path.GetExtension(path);
            File.Copy(path, copy, true);
            try
            {
                AssetDatabase.ImportAsset(copy, ImportAssetOptions.ForceSynchronousImport);
                var importer = (TextureImporter)AssetImporter.GetAtPath(copy);
                bool exr = path.EndsWith(".exr");
                importer.textureType = TextureImporterType.Default;
                importer.sRGBTexture = importer.mipmapEnabled = false;
                importer.isReadable = true;
                importer.npotScale = TextureImporterNPOTScale.None;
                importer.alphaIsTransparency = false;
                importer.maxTextureSize = 8192;
                importer.SetPlatformTextureSettings(new TextureImporterPlatformSettings { name = "Standalone", overridden = true, maxTextureSize = 8192, format = exr ? TextureImporterFormat.RGBAHalf : TextureImporterFormat.RGBA32 });
                importer.SaveAndReimport();
                var picture = Object.Instantiate(AssetDatabase.LoadAssetAtPath<Texture2D>(copy));
                if (picture.width != baked.width || picture.height != baked.height) throw new Exception($"{path} is {picture.width} wide, and {baked.width} in the scene");
                return picture;
            }
            finally { AssetDatabase.DeleteAsset(copy); }
        }
    }
}
