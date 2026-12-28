using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// Fewer triangles for a headset: as many as can be told apart from where people can get to, and a budget for each room.
    /// What is far may be coarse, small loose pieces go, and a tree has fewer and larger leaves. What people hold keeps its
    /// shape. It works on lists and knows nothing of a scene.
    /// </summary>
    public static class Lighter
    {
        // In thousandths of the distance, which is about one point of a headset. They are tried in turn, until the room is within
        // its budget: how far a surface may be off, and how large a loose piece is that nobody misses.
        private static readonly float[] Off = { 0.0013f, 0.0022f, 0.0035f, 0.0055f, 0.0085f }, Crumb = { 0.004f, 0.006f, 0.009f, 0.012f, 0.015f };
        // How many leaves stay, and what is a leaf: so long at most, and of so few triangles.
        private static readonly float[] Leaves = { 0.75f, 0.65f, 0.55f, 0.5f, 0.5f };
        private const float Leaf = 2.2f, Broadest = 1.4f;
        private const int Flat = 14, Bush = 120;
        // The share of its triangles a room may keep, a number that is always all right, and the share of a room for one part.
        private const float Share = 0.4f, OnePart = 0.1f;
        private const int Enough = 30000;
        // Nobody gets nearer than a metre with more than a glance. In the hand it is less than half.
        private const float Nearest = 1, InHand = 0.45f;
        private const float Longest = 3;

        public class Part
        {
            public string name;
            public Shape shape;
            /// <summary>Everywhere it is, and which room that is.</summary>
            public Matrix4x4[] places;
            public int[] rooms;
            /// <summary>In somebody's hand; never moved; not to be touched at all.</summary>
            public bool held, still, whole;
            /// <summary>For each material: cut out or blowing in the wind, and giving light.</summary>
            public bool[] leaves, glows;
            /// <summary>In place of the texture's coordinates, for what is laid by where it stands.</summary>
            public Vector2[] laid;

            public int before;
            /// <summary>What was chosen.</summary>
            public Shape result;
            public int step = -1;
            public Shape Step(int k) => steps?[k];
            internal Shape[] steps;
            internal int[] counts;
            internal Pieces pieces;
            internal float[] far;
            internal float scale;
        }

        internal class Pieces
        {
            public int[] of;                // the piece of each corner
            public float[] size, far;
            public Vector3[] middle;
            public int[] triangles;
            public bool[] leaf, glows, open;
            public float[] luck;            // of a leaf: from 0 to 1, the same for its front and its back
            public int leaves;
        }

        private static Vector3 To(in Matrix4x4 m, Vector3 p) => new Vector3(m.m00 * p.x + m.m01 * p.y + m.m02 * p.z + m.m03, m.m10 * p.x + m.m11 * p.y + m.m12 * p.z + m.m13, m.m20 * p.x + m.m21 * p.y + m.m22 * p.z + m.m23);
        private static float Scale(in Matrix4x4 m) => Math.Max(1e-4f, Math.Max(new Vector3(m.m00, m.m10, m.m20).magnitude, Math.Max(new Vector3(m.m01, m.m11, m.m21).magnitude, new Vector3(m.m02, m.m12, m.m22).magnitude)));

        /// <param name="run">What does the work of Simplify.Steps for all of them.</param>
        /// <returns>A line for each room.</returns>
        public static List<string> Run(Part[] parts, Sight sight, string[] rooms, Func<Simplify.Job[], int[][][][]> run)
        {
            foreach (Part p in parts) p.before = p.shape.Triangles;
            Part[] all = parts.Where(p => !p.whole && p.shape.at.Length >= 12).ToArray();
            Parallel.ForEach(all, p => Prepare(p, sight));
            Part[] order = all.OrderByDescending(p => p.shape.at.Length).ToArray();
            bool[][] hold = Rims(order);
            var jobs = new Simplify.Job[order.Length];
            Parallel.For(0, order.Length, i =>
            {
                Part p = order[i];
                float size = p.scale;
                jobs[i] = new Simplify.Job
                {
                    at = Array.ConvertAll(p.shape.at, v => v * size),
                    // Leaves are few triangles each, all rim. They are thinned out instead.
                    parts = p.shape.parts.Select(part => Kept(part, c => !p.pieces.leaf[p.pieces.of[c]])).ToArray(),
                    errors = Off.Select((o, k) => k == 0 ? o : o - Off[k - 1]).ToArray(),
                    care = new Simplify.Care
                    {
                        normals = p.shape.normals, uv = p.laid ?? p.shape.uv, light = p.shape.light, colours = p.shape.colours, longest = Longest,
                        far = p.far, hold = hold[i], turned = p.held ? 0.15f : 0.3f, tinted = p.held ? 12 : 20,
                    },
                };
            });
            int[][][][] less = run(jobs);
            Parallel.For(0, order.Length, i =>
            {
                Part p = order[i];
                p.steps = new Shape[Off.Length];
                p.counts = new int[Off.Length];
                for (int k = 0; k < Off.Length; k++) { p.steps[k] = Finish(p, less[i][k], k); p.counts[k] = p.steps[k].Triangles; }
            });
            return Choose(parts, rooms);
        }

        private static int[] Kept(int[] part, Func<int, bool> stays)
        {
            var left = new List<int>(part.Length);
            for (int i = 0; i < part.Length; i += 3) if (stays(part[i])) { left.Add(part[i]); left.Add(part[i + 1]); left.Add(part[i + 2]); }
            return left.ToArray();
        }

        // What hangs together, how large it is, and how near one can get.
        private static void Prepare(Part part, Sight sight)
        {
            Shape s = part.shape;
            int n = s.at.Length;
            part.scale = part.places.Max(m => Scale(m));
            var leader = new int[n];
            int Find(int i) { while (leader[i] != i) i = leader[i] = leader[leader[i]]; return i; }
            var places = new Dictionary<Vector3, int>(n, Mix.It);
            for (int i = 0; i < n; i++) { leader[i] = i; if (places.TryGetValue(s.at[i], out int same)) leader[i] = same; else places[s.at[i]] = i; }
            foreach (int[] t in s.parts) for (int i = 0; i < t.Length; i += 3) { leader[Find(t[i + 1])] = Find(t[i]); leader[Find(t[i + 2])] = Find(t[i]); }
            var number = new Dictionary<int, int>();
            var of = new int[n];
            for (int i = 0; i < n; i++) { int l = Find(i); if (!number.TryGetValue(l, out of[i])) number[l] = of[i] = number.Count; }
            int count = number.Count;
            var q = part.pieces = new Pieces { of = of, size = new float[count], far = new float[count], middle = new Vector3[count], triangles = new int[count], leaf = new bool[count], glows = new bool[count], open = new bool[count], luck = new float[count] };
            var low = new Vector3[count];
            var high = new Vector3[count];
            for (int i = 0; i < count; i++) { low[i] = Vector3.one * float.MaxValue; high[i] = -low[i]; q.far[i] = float.MaxValue; }
            for (int i = 0; i < n; i++) { low[of[i]] = Vector3.Min(low[of[i]], s.at[i]); high[of[i]] = Vector3.Max(high[of[i]], s.at[i]); }
            for (int k = 0; k < s.parts.Length; k++)
                for (int i = 0; i < s.parts[k].Length; i += 3)
                {
                    int[] t = s.parts[k];
                    int piece = of[t[i]];
                    q.triangles[piece]++;
                    if (part.glows[k]) q.glows[piece] = true;
                    if (part.leaves[k]) q.leaf[piece] = true;
                }
            for (int i = 0; i < count; i++) { q.size[i] = (high[i] - low[i]).magnitude * part.scale; q.middle[i] = (high[i] + low[i]) / 2; }
            // A leaf is a few triangles, and there are many. Its front and back are two pieces in one place.
            var pairs = new Dictionary<Vector3Int, int>(Mix.It);
            for (int i = 0; i < count; i++)
            {
                q.leaf[i] &= !part.held && q.triangles[i] <= Flat && q.size[i] <= Leaf;
                if (!q.leaf[i]) continue;
                Vector3 m = q.middle[i] * (part.scale * 500);
                var key = new Vector3Int(Mathf.RoundToInt(m.x), Mathf.RoundToInt(m.y), Mathf.RoundToInt(m.z));
                if (!pairs.TryGetValue(key, out int mine)) pairs[key] = mine = pairs.Count;
                // Evenly through the plant, however few stay.
                q.luck[i] = (float)(mine * 0.6180339887 % 1);
            }
            q.leaves = pairs.Count;
            if (q.leaves < Bush) for (int i = 0; i < count; i++) q.leaf[i] = false;
            part.far = new float[n];
            for (int i = 0; i < n; i++)
            {
                float near = InHand;
                if (!part.held)
                {
                    near = float.MaxValue;
                    foreach (Matrix4x4 m in part.places) near = Math.Min(near, Math.Max(Nearest, sight.Distance(To(m, s.at[i]))));
                }
                part.far[i] = near;
                q.far[of[i]] = Math.Min(q.far[of[i]], near);
            }
        }

        // Corners on an open edge where another mesh has one too: floors that meet, a wall in two parts.
        private static bool[][] Rims(Part[] parts)
        {
            var open = new int[parts.Length][];
            Parallel.For(0, parts.Length, i =>
            {
                Shape s = parts[i].shape;
                var places = new Dictionary<Vector3, int>(s.at.Length, Mix.It);
                var place = new int[s.at.Length];
                for (int c = 0; c < place.Length; c++) if (!places.TryGetValue(s.at[c], out place[c])) places[s.at[c]] = place[c] = c;
                var edges = new Dictionary<(int, int), int>();
                foreach (int[] t in s.parts)
                    for (int k = 0; k < t.Length; k++)
                    {
                        if (parts[i].pieces.leaf[parts[i].pieces.of[t[k]]]) continue;
                        int a = place[t[k]], b = place[t[k % 3 == 2 ? k - 2 : k + 1]];
                        if (a == b) continue;
                        var key = a < b ? (a, b) : (b, a);
                        edges.TryGetValue(key, out int n);
                        edges[key] = n + 1;
                    }
                var rim = new HashSet<int>();
                foreach (var e in edges) if (e.Value == 1) { rim.Add(e.Key.Item1); rim.Add(e.Key.Item2); }
                open[i] = rim.ToArray();
            });
            const float cell = 0.002f;
            var owner = new Dictionary<Vector3Int, int>(Mix.It);
            Vector3Int Cell(Vector3 p) => new Vector3Int(Mathf.FloorToInt(p.x / cell), Mathf.FloorToInt(p.y / cell), Mathf.FloorToInt(p.z / cell));
            int id = 0;
            for (int i = 0; i < parts.Length; i++)
                foreach (Matrix4x4 m in parts[i].still ? parts[i].places : new Matrix4x4[0])
                {
                    id++;
                    foreach (int c in open[i])
                    {
                        Vector3Int key = Cell(To(m, parts[i].shape.at[c]));
                        if (!owner.TryGetValue(key, out int other)) owner[key] = id;
                        else if (other != id) owner[key] = -1;
                    }
                }
            var hold = new bool[parts.Length][];
            id = 0;
            for (int i = 0; i < parts.Length; i++)
            {
                Shape s = parts[i].shape;
                var stays = new HashSet<Vector3>(Mix.It);
                foreach (Matrix4x4 m in parts[i].still ? parts[i].places : new Matrix4x4[0])
                {
                    id++;
                    foreach (int c in open[i])
                    {
                        Vector3 w = To(m, s.at[c]);
                        Vector3Int a = Cell(w - Vector3.one * (cell / 4)), b = Cell(w + Vector3.one * (cell / 4));
                        for (int k = 0; k < 8; k++)
                            if (owner.TryGetValue(new Vector3Int((k & 1) == 0 ? a.x : b.x, (k & 2) == 0 ? a.y : b.y, (k & 4) == 0 ? a.z : b.z), out int other) && other != id) { stays.Add(s.at[c]); break; }
                    }
                }
                hold[i] = Array.ConvertAll(s.at, p => stays.Contains(p));
            }
            return hold;
        }

        // What is left at one of the steps, without crumbs and with fewer leaves.
        private static Shape Finish(Part part, int[][] less, int step)
        {
            Shape s = part.shape;
            Pieces q = part.pieces;
            var stays = new bool[q.size.Length];
            int some = 0;
            for (int i = 0; i < stays.Length; i++)
            {
                stays[i] = q.leaf[i] ? q.luck[i] < Leaves[step] : part.held || q.glows[i] || q.size[i] >= Crumb[step] * q.far[i];
                if (stays[i]) some++;
            }
            if (some == 0) for (int i = 0; i < stays.Length; i++) stays[i] = true;
            Vector3[] at = s.at;
            if (q.leaves >= Bush)
            {
                // The leaves that stay cover for the others.
                float grow = Math.Min(Broadest, (float)Math.Sqrt(1 / Leaves[step]));
                at = new Vector3[s.at.Length];
                for (int i = 0; i < at.Length; i++) { int p = q.of[i]; at[i] = q.leaf[p] ? q.middle[p] + (s.at[i] - q.middle[p]) * grow : s.at[i]; }
            }
            var parts = new int[s.parts.Length][];
            for (int k = 0; k < parts.Length; k++)
            {
                int[] left = Kept(less[k], c => stays[q.of[c]]);
                parts[k] = left.Concat(Kept(s.parts[k], c => q.leaf[q.of[c]] && stays[q.of[c]])).ToArray();
            }
            if (parts.All(p => p.Length == 0)) parts = less;
            return new Shape { at = at, normals = s.normals, tangents = s.tangents, colours = s.colours, uv = s.uv, light = s.light, parts = parts };
        }

        // The first step at which a room is within its budget. What several rooms have is as the one that needs it finest.
        private static List<string> Choose(Part[] parts, string[] rooms)
        {
            var lines = new List<string>();
            var steps = new int[rooms.Length];
            int Drawn(Part p, int room, int step) => p.rooms.Count(r => r == room) * (p.counts == null ? p.before : step < 0 ? p.before : p.counts[step]);
            var mine = new Part[rooms.Length][];
            for (int r = 0; r < rooms.Length; r++)
            {
                mine[r] = parts.Where(p => p.rooms.Contains(r)).ToArray();
                float budget = Math.Max(Enough, mine[r].Sum(p => Drawn(p, r, -1)) * Share);
                while (steps[r] < Off.Length - 1 && mine[r].Sum(p => Drawn(p, r, steps[r])) > budget) steps[r]++;
                // One thing may not take the room of all the others.
                foreach (Part p in mine[r])
                    if (p.counts != null && !p.held) p.step = Math.Max(p.step, Math.Min(Off.Length - 1, steps[r] + (Drawn(p, r, steps[r]) > budget * OnePart ? 1 : 0)));
            }
            foreach (Part p in parts)
            {
                if (p.counts == null) { p.result = p.shape; continue; }
                if (p.held) p.step = 0;
                else if (p.rooms.Length > 1) p.step = Math.Min(p.step, p.rooms.Min(r => r < 0 ? 0 : steps[r]));
                p.step = Math.Max(0, p.step);
                p.result = p.steps[p.step];
            }
            for (int r = 0; r < rooms.Length; r++)
                if (mine[r].Length > 0)
                    lines.Add($"{rooms[r],-16}{mine[r].Sum(p => Drawn(p, r, -1)),8} -> {mine[r].Sum(p => p.rooms.Count(x => x == r) * p.result.Triangles),7}, step {steps[r] + 1} of {Off.Length}");
            return lines;
        }
    }
}
