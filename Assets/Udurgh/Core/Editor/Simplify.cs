using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// Fewer triangles for the same shape. It pulls one end of an edge onto the other, the cheapest first, for as long as the
    /// surface moves less than you said. Corners keep the texture and light coordinates they had, seams stay shut and open edges keep their line.
    /// </summary>
    public static class Simplify
    {
        private struct Quadric
        {
            public double a2, ab, ac, ad, b2, bc, bd, c2, cd, d2, w;
            public void Plane(Vector3 n, float d, double k)
            {
                a2 += k * n.x * n.x; ab += k * n.x * n.y; ac += k * n.x * n.z; ad += k * n.x * d;
                b2 += k * n.y * n.y; bc += k * n.y * n.z; bd += k * n.y * d;
                c2 += k * n.z * n.z; cd += k * n.z * d; d2 += k * d * d; w += k;
            }
            public void Add(in Quadric q)
            {
                a2 += q.a2; ab += q.ab; ac += q.ac; ad += q.ad; b2 += q.b2; bc += q.bc; bd += q.bd; c2 += q.c2; cd += q.cd; d2 += q.d2; w += q.w;
            }
            public double At(Vector3 p) => a2 * p.x * p.x + 2 * ab * p.x * p.y + 2 * ac * p.x * p.z + 2 * ad * p.x + b2 * p.y * p.y + 2 * bc * p.y * p.z + 2 * bd * p.y + c2 * p.z * p.z + 2 * cd * p.z + d2;
        }

        private struct Move { public float cost; public int from, to, stampFrom, stampTo; }

        private class Heap
        {
            private Move[] _h = new Move[1024];
            public int Count;
            public void Push(Move m)
            {
                if (Count == _h.Length) Array.Resize(ref _h, Count * 2);
                int i = Count++;
                while (i > 0 && _h[(i - 1) >> 1].cost > m.cost) { _h[i] = _h[(i - 1) >> 1]; i = (i - 1) >> 1; }
                _h[i] = m;
            }
            public Move Pop()
            {
                Move top = _h[0], last = _h[--Count];
                int i = 0;
                while (true)
                {
                    int c = i * 2 + 1;
                    if (c >= Count) break;
                    if (c + 1 < Count && _h[c + 1].cost < _h[c].cost) c++;
                    if (_h[c].cost >= last.cost) break;
                    _h[i] = _h[c]; i = c;
                }
                if (Count > 0) _h[i] = last;
                return top;
            }
        }

        /// <param name="error">How far the surface may move, in the mesh's own units.</param>
        /// <param name="careless">More than 1 lets what is thin or small lose more of its shape.</param>
        /// <param name="fewest">Stop at this many triangles, however cheap the next one would be.</param>
        /// <returns>The corners of the triangles that are left, a list for each material.</returns>
        public static int[][] Run(Vector3[] p, int[][] parts, float error, float careless = 1, int fewest = 0)
        {
            if (error <= 0) return parts;
            // Corners at one place are one point, whatever their normals and textures; but where more than two triangles
            // meet at an edge, as when a sheet has a front and a back, only those go together that go on from each other.
            var places = new Dictionary<Vector3, int>(p.Length);
            var place = new int[p.Length];
            for (int i = 0; i < p.Length; i++) if (!places.TryGetValue(p[i], out place[i])) places[p[i]] = place[i] = places.Count;
            int total = 0;
            foreach (int[] part in parts) total += part.Length / 3;
            var tri = new int[total * 3];
            var made = new int[total];
            var alive = new bool[total];
            var facing = new Vector3[total];
            int t = 0, left = 0;
            var sides = new Dictionary<long, List<int>>(total * 2);
            for (int m = 0; m < parts.Length; m++)
                for (int i = 0; i < parts[m].Length; i += 3, t++)
                {
                    int a = parts[m][i], b = parts[m][i + 1], c = parts[m][i + 2];
                    tri[t * 3] = a; tri[t * 3 + 1] = b; tri[t * 3 + 2] = c; made[t] = m;
                    if (place[a] == place[b] || place[b] == place[c] || place[a] == place[c]) continue;
                    alive[t] = true; left++;
                    facing[t] = Unit(Vector3.Cross(p[b] - p[a], p[c] - p[a]));
                    for (int k = 0; k < 3; k++)
                    {
                        long key = Key(place[tri[t * 3 + k]], place[tri[t * 3 + (k + 1) % 3]]);
                        if (!sides.TryGetValue(key, out var list)) sides[key] = list = new List<int>(2);
                        list.Add(t * 3 + k);
                    }
                }
            var leader = new int[total * 3];
            for (int i = 0; i < leader.Length; i++) leader[i] = i;
            int Find(int i) { while (leader[i] != i) i = leader[i] = leader[leader[i]]; return i; }
            int Next(int i) => i % 3 == 2 ? i - 2 : i + 1;
            void Join(int one, int two)          // sides that run opposite ways
            {
                leader[Find(one)] = Find(Next(two));
                leader[Find(Next(one))] = Find(two);
            }
            foreach (var list in sides.Values)
            {
                while (list.Count > 1)
                {
                    int one = -1, two = -1;
                    float best = -2;
                    for (int i = 0; i < list.Count; i++)
                        for (int j = i + 1; j < list.Count; j++)
                        {
                            if (place[tri[list[i]]] == place[tri[list[j]]]) continue;
                            float same = Vector3.Dot(facing[list[i] / 3], facing[list[j] / 3]);
                            if (same > best) { best = same; one = i; two = j; }
                        }
                    if (one < 0 || best < -0.98f) break;
                    Join(list[one], list[two]);
                    list.RemoveAt(two);
                    list.RemoveAt(one);
                }
            }
            sides = null;
            var from = new List<int>(p.Length);          // which corner of the mesh each of ours is
            var at = new List<int>(p.Length);            // and at which point
            var where = new List<Vector3>(p.Length);
            var near = new List<List<int>>(p.Length);
            var number = new Dictionary<int, int>();
            var ours = new Dictionary<long, int>();
            for (t = 0; t < total; t++)
            {
                if (!alive[t]) continue;
                for (int k = 0; k < 3; k++)
                {
                    int l = Find(t * 3 + k), v = tri[t * 3 + k];
                    if (!number.TryGetValue(l, out int point)) { number[l] = point = where.Count; where.Add(p[v]); near.Add(new List<int>(6)); }
                    long who = ((long)point << 32) | (uint)v;
                    if (!ours.TryGetValue(who, out int mine)) { ours[who] = mine = from.Count; from.Add(v); at.Add(point); }
                    tri[t * 3 + k] = mine;
                    near[point].Add(t);
                }
            }
            int points = where.Count;
            float[] limit = Limits(error, careless, tri, alive, at, where);

            // How far from the surface, and how far from its edges and seams: apart, or a wide sheet drowns out its own edge.
            var q = new Quadric[points];
            var hem = new Quadric[points];
            var edges = new Dictionary<long, (int count, int va, int vb, int m)>(total * 2);
            var fixedPoint = new bool[points];
            var border = new HashSet<long>();
            var onBorder = new bool[points];
            for (t = 0; t < total; t++)
            {
                if (!alive[t]) continue;
                Vector3 a = where[at[tri[t * 3]]], b = where[at[tri[t * 3 + 1]]], c = where[at[tri[t * 3 + 2]]];
                Vector3 n = Vector3.Cross(b - a, c - a);
                float area = n.magnitude;
                if (area < 1e-14f) continue;
                n /= area;
                for (int k = 0; k < 3; k++) q[at[tri[t * 3 + k]]].Plane(n, -Vector3.Dot(n, a), area);
            }
            for (t = 0; t < total; t++)
            {
                if (!alive[t]) continue;
                for (int k = 0; k < 3; k++)
                {
                    int va = tri[t * 3 + k], vb = tri[t * 3 + (k + 1) % 3], a = at[va], b = at[vb];
                    long key = Key(a, b);
                    if (!edges.TryGetValue(key, out var e)) { edges[key] = (1, a < b ? va : vb, a < b ? vb : va, made[t]); continue; }
                    bool seam = e.va != (a < b ? va : vb) || e.vb != (a < b ? vb : va) || e.m != made[t];
                    if (e.count >= 2) fixedPoint[a] = fixedPoint[b] = true;
                    edges[key] = (e.count + 1, e.va, e.vb, e.m);
                    if (seam) Wall(t, a, b, 0.15);
                }
            }
            void Wall(int face, int a, int b, double k)
            {
                Vector3 along = where[b] - where[a];
                Vector3 n = Vector3.Cross(where[at[tri[face * 3 + 1]]] - where[at[tri[face * 3]]], where[at[tri[face * 3 + 2]]] - where[at[tri[face * 3]]]);
                n = Unit(Vector3.Cross(along, n));
                double w = along.magnitude * k;
                hem[a].Plane(n, -Vector3.Dot(n, where[a]), w);
                hem[b].Plane(n, -Vector3.Dot(n, where[b]), w);
            }
            for (t = 0; t < total; t++)
            {
                if (!alive[t]) continue;
                for (int k = 0; k < 3; k++)
                {
                    int a = at[tri[t * 3 + k]], b = at[tri[t * 3 + (k + 1) % 3]];
                    long key = Key(a, b);
                    if (edges[key].count != 1) continue;
                    border.Add(key); onBorder[a] = onBorder[b] = true;
                    Wall(t, a, b, 1);
                }
            }

            var stamp = new int[points];
            var gone = new bool[points];
            var heap = new Heap();
            void Offer(int a, int b)
            {
                if (fixedPoint[a] || onBorder[a] && !border.Contains(Key(a, b))) return;
                Quadric s = q[a], h = hem[a];
                s.Add(q[b]);
                h.Add(hem[b]);
                double e = Math.Max(s.w > 0 ? Math.Sqrt(Math.Max(0, s.At(where[b])) / s.w) : 0, h.w > 0 ? Math.Sqrt(Math.Max(0, h.At(where[b])) / h.w) : 0);
                if (e > Math.Min(limit[a], limit[b])) return;
                // Of two that cost the same, the short one.
                heap.Push(new Move { cost = (float)e + (where[a] - where[b]).magnitude * 0.004f, from = a, to = b, stampFrom = stamp[a], stampTo = stamp[b] });
            }
            foreach (var e in edges.Keys) { int a = (int)(e >> 32), b = (int)(e & 0xffffffff); Offer(a, b); Offer(b, a); }

            var turn = new Dictionary<int, int>();
            var around = new HashSet<int>();
            var shared = new List<int>();
            while (heap.Count > 0 && left > fewest)
            {
                Move m = heap.Pop();
                int a = m.from, b = m.to;
                if (gone[a] || gone[b] || stamp[a] != m.stampFrom || stamp[b] != m.stampTo) continue;
                if (near[a].Count + near[b].Count > 28) continue;        // no great fans
                // Which corner of b each corner of a becomes: the triangles they share say.
                turn.Clear(); shared.Clear(); around.Clear();
                bool ok = true;
                int kinds = 0, sharedKinds = 0;
                foreach (int f in near[a])
                {
                    int va = -1, vb = -1;
                    for (int k = 0; k < 3; k++) { int v = tri[f * 3 + k]; if (at[v] == a) va = v; else if (at[v] == b) vb = v; else around.Add(at[v]); }
                    kinds |= 1 << (made[f] & 31);
                    if (vb < 0) continue;
                    shared.Add(f); sharedKinds |= 1 << (made[f] & 31);
                    if (turn.TryGetValue(va, out int already) && already != vb) ok = false;
                    turn[va] = vb;
                }
                if (!ok || shared.Count == 0 || kinds != sharedKinds) continue;
                int common = 0;
                foreach (int f in near[b])
                    for (int k = 0; k < 3; k++) { int o = at[tri[f * 3 + k]]; if (o != b && around.Remove(o)) common++; }
                if (common > shared.Count) continue;                    // it would pinch
                Vector3 to = where[b];
                foreach (int f in near[a])
                {
                    int k = at[tri[f * 3]] == a ? 0 : at[tri[f * 3 + 1]] == a ? 1 : 2;
                    if (!turn.ContainsKey(tri[f * 3 + k])) { ok = false; break; }   // a seam that does not go that way
                    int i1 = at[tri[f * 3 + (k + 1) % 3]], i2 = at[tri[f * 3 + (k + 2) % 3]];
                    if (i1 == b || i2 == b) continue;
                    Vector3 p1 = where[i1], p2 = where[i2], was = Vector3.Cross(p1 - where[a], p2 - where[a]), now = Vector3.Cross(p1 - to, p2 - to);
                    if (Vector3.Dot(was, now) <= 0.35f * was.magnitude * now.magnitude) { ok = false; break; }
                }
                if (!ok) continue;

                foreach (int f in shared)
                {
                    alive[f] = false; left--;
                    for (int k = 0; k < 3; k++) { int o = at[tri[f * 3 + k]]; if (o != a) near[o].Remove(f); }
                }
                foreach (int f in near[a])
                {
                    if (!alive[f]) continue;
                    for (int k = 0; k < 3; k++)
                    {
                        int v = tri[f * 3 + k];
                        if (at[v] == a) tri[f * 3 + k] = turn[v];
                        else if (onBorder[a] && border.Contains(Key(a, at[v]))) border.Add(Key(b, at[v]));
                    }
                    near[b].Add(f);
                }
                near[a] = null; gone[a] = true;
                q[b].Add(q[a]); hem[b].Add(hem[a]); stamp[b]++;
                around.Clear();
                foreach (int f in near[b]) for (int k = 0; k < 3; k++) { int o = at[tri[f * 3 + k]]; if (o != b) around.Add(o); }
                foreach (int o in around) { Offer(b, o); Offer(o, b); }
            }

            var result = new List<int>[parts.Length];
            for (int m = 0; m < parts.Length; m++) result[m] = new List<int>();
            for (t = 0; t < total; t++) if (alive[t]) { result[made[t]].Add(from[tri[t * 3]]); result[made[t]].Add(from[tri[t * 3 + 1]]); result[made[t]].Add(from[tri[t * 3 + 2]]); }
            return Array.ConvertAll(result, l => l.ToArray());
        }

        /// <summary>What is thin or small may move less: a cable has to stay a cable. How far, for each point.</summary>
        private static float[] Limits(float error, float careless, int[] tri, bool[] alive, List<int> at, List<Vector3> where)
        {
            var leader = new int[where.Count];
            for (int i = 0; i < leader.Length; i++) leader[i] = i;
            int Find(int i) { while (leader[i] != i) i = leader[i] = leader[leader[i]]; return i; }
            for (int t = 0; t < alive.Length; t++)
            {
                if (!alive[t]) continue;
                leader[Find(at[tri[t * 3 + 1]])] = Find(at[tri[t * 3]]);
                leader[Find(at[tri[t * 3 + 2]])] = Find(at[tri[t * 3]]);
            }
            var low = new Vector3[where.Count];
            var high = new Vector3[where.Count];
            var volume = new double[where.Count];
            var area = new double[where.Count];
            for (int i = 0; i < where.Count; i++) low[i] = high[i] = where[i];
            for (int i = 0; i < where.Count; i++) { int l = Find(i); low[l] = Vector3.Min(low[l], where[i]); high[l] = Vector3.Max(high[l], where[i]); }
            for (int t = 0; t < alive.Length; t++)
            {
                if (!alive[t]) continue;
                int l = Find(at[tri[t * 3]]);
                Vector3 a = where[at[tri[t * 3]]] - low[l], b = where[at[tri[t * 3 + 1]]] - low[l], c = where[at[tri[t * 3 + 2]]] - low[l];
                volume[l] += Vector3.Dot(a, Vector3.Cross(b, c)) / 6;
                area[l] += Vector3.Cross(b - a, c - a).magnitude / 2;
            }
            var limit = new float[where.Count];
            for (int i = 0; i < limit.Length; i++)
            {
                int l = Find(i);
                // For a rod this is its radius.
                float thick = area[l] > 0 ? (float)(2 * Math.Abs(volume[l]) / area[l]) : 0, size = (high[l] - low[l]).magnitude;
                float most = Math.Min(error, size * 0.035f * careless);
                // A sheet with no inside has no thickness to lose.
                if (thick > 0.0008f) most = Math.Min(most, thick * 0.45f * careless);
                limit[i] = Math.Max(most, 0.0004f);
            }
            return limit;
        }

        // Unity calls anything shorter than 0.00001 nothing.
        private static Vector3 Unit(Vector3 v) { float m = v.magnitude; return m > 1e-14f ? v / m : Vector3.zero; }

        private static long Key(int a, int b) => a < b ? ((long)a << 32) | (uint)b : ((long)b << 32) | (uint)a;

        /// <summary>Copies of many meshes with fewer triangles, worked out on every core.</summary>
        /// <param name="error">For each mesh, how far its surface may move.</param>
        /// <param name="careless">More than 1 lets what is thin or small lose more of its shape.</param>
        public static Mesh[] Copy(Mesh[] from, Func<Mesh, float> error, float careless = 1)
        {
            int[][][] parts = Triangles(from, error, careless);
            var to = new Mesh[from.Length];
            for (int i = 0; i < to.Length; i++) to[i] = Take(from[i], parts[i]);
            return to;
        }

        /// <summary>The triangles that would be left of each, a list for each material. Library/Simplified keeps them for the next time.</summary>
        public static int[][][] Triangles(Mesh[] from, Func<Mesh, float> error, float careless = 1)
        {
            const string folder = "Library/Simplified";
            Directory.CreateDirectory(folder);
            string[] files = Array.ConvertAll(from, m => $"{folder}/{Hash128.Compute(AssetDatabase.GetAssetDependencyHash(AssetDatabase.GetAssetPath(m)) + m.name + m.vertexCount + "/" + error(m) + "/4" + (careless == 1 ? "" : " " + careless))}");
            int[][][] all = Array.ConvertAll(files, f => File.Exists(f) ? Read(f) : null);
            int[] missing = Enumerable.Range(0, from.Length).Where(i => all[i] == null).ToArray();
            int[][][] now = Work(Array.ConvertAll(missing, i => from[i]), error, careless);
            for (int k = 0; k < missing.Length; k++) Write(files[missing[k]], all[missing[k]] = now[k]);
            return all;
        }

        private static int[][] Read(string file)
        {
            using (var r = new BinaryReader(File.OpenRead(file)))
            {
                var parts = new int[r.ReadInt32()][];
                for (int i = 0; i < parts.Length; i++)
                {
                    parts[i] = new int[r.ReadInt32()];
                    for (int k = 0; k < parts[i].Length; k++) parts[i][k] = r.ReadInt32();
                }
                return parts;
            }
        }

        private static void Write(string file, int[][] parts)
        {
            using (var w = new BinaryWriter(File.Create(file)))
            {
                w.Write(parts.Length);
                foreach (int[] part in parts)
                {
                    w.Write(part.Length);
                    foreach (int i in part) w.Write(i);
                }
            }
        }

        private static int[][][] Work(Mesh[] from, Func<Mesh, float> error, float careless)
        {
            var p = Array.ConvertAll(from, m => m.vertices);
            var parts = Array.ConvertAll(from, m => { var all = new int[m.subMeshCount][]; for (int i = 0; i < all.Length; i++) all[i] = m.GetTriangles(i); return all; });
            var limit = Array.ConvertAll(from, m => error(m));
            var order = new int[from.Length];
            for (int i = 0; i < order.Length; i++) order[i] = i;
            Array.Sort(order, (a, b) => p[b].Length.CompareTo(p[a].Length));
            int next = -1;
            System.Threading.Tasks.Parallel.For(0, Math.Max(1, Environment.ProcessorCount - 1), _ =>
            {
                for (int k = System.Threading.Interlocked.Increment(ref next); k < order.Length; k = System.Threading.Interlocked.Increment(ref next))
                    parts[order[k]] = Run(p[order[k]], parts[order[k]], limit[order[k]], careless);
            });
            return parts;
        }

        /// <summary>A copy of a mesh with these triangles, and only the corners they use.</summary>
        public static Mesh Take(Mesh from, int[][] parts)
        {
            var map = new Dictionary<int, int>();
            var keep = new List<int>();
            foreach (int[] part in parts)
                for (int i = 0; i < part.Length; i++)
                {
                    if (!map.TryGetValue(part[i], out int k)) { map[part[i]] = k = keep.Count; keep.Add(part[i]); }
                    part[i] = k;
                }
            T[] Some<T>(T[] all) { if (all == null || all.Length == 0) return null; var s = new T[keep.Count]; for (int i = 0; i < s.Length; i++) s[i] = all[keep[i]]; return s; }
            var to = new Mesh { name = from.name, indexFormat = keep.Count > 65000 ? UnityEngine.Rendering.IndexFormat.UInt32 : UnityEngine.Rendering.IndexFormat.UInt16 };
            to.vertices = Some(from.vertices);
            to.normals = Some(from.normals);
            to.tangents = Some(from.tangents);
            to.uv = Some(from.uv);
            to.uv2 = Some(from.uv2);
            to.colors32 = Some(from.colors32);
            to.subMeshCount = parts.Length;
            for (int i = 0; i < parts.Length; i++) to.SetTriangles(parts[i], i, false);
            to.bounds = from.bounds;
            return to;
        }

        /// <summary>Which corners hang together: for each, the first of its piece. And how large each piece is.</summary>
        private static int[] Pieces(Mesh mesh, out Dictionary<int, Bounds> size)
        {
            Vector3[] p = mesh.vertices;
            var at = new Dictionary<Vector3, int>();
            var leader = new int[p.Length];
            int Find(int i) { while (leader[i] != i) i = leader[i] = leader[leader[i]]; return i; }
            for (int i = 0; i < p.Length; i++)
            {
                leader[i] = i;
                if (at.TryGetValue(p[i], out int same)) leader[i] = Find(same); else at[p[i]] = i;
            }
            for (int s = 0; s < mesh.subMeshCount; s++)
            {
                int[] t = mesh.GetTriangles(s);
                for (int i = 0; i < t.Length; i += 3) { leader[Find(t[i + 1])] = Find(t[i]); leader[Find(t[i + 2])] = Find(t[i]); }
            }
            size = new Dictionary<int, Bounds>();
            for (int i = 0; i < p.Length; i++)
            {
                leader[i] = Find(i);
                if (!size.TryGetValue(leader[i], out Bounds b)) b = new Bounds(p[i], Vector3.zero);
                b.Encapsulate(p[i]);
                size[leader[i]] = b;
            }
            return leader;
        }

        private static void Only(Mesh mesh, int[] piece, HashSet<int> stays)
        {
            for (int s = 0; s < mesh.subMeshCount; s++)
            {
                int[] t = mesh.GetTriangles(s);
                var left = new List<int>();
                for (int i = 0; i < t.Length; i += 3) if (stays.Contains(piece[t[i]])) { left.Add(t[i]); left.Add(t[i + 1]); left.Add(t[i + 2]); }
                mesh.SetTriangles(left, s, false);
            }
        }

        /// <summary>
        /// Corners that differ only in which way they face become one, so that a hard edge no longer holds its corners.
        /// The mesh has to be given its normals again afterwards.
        /// </summary>
        /// <param name="same">Given a material's number and a place on its texture, the place to use for all that look like it.</param>
        public static Mesh Weld(Mesh from, Func<int, Vector2, Vector2> same = null)
        {
            Vector3[] p = from.vertices;
            Vector2[] uv = from.uv;
            if (uv.Length == 0) uv = new Vector2[p.Length];
            var done = new bool[p.Length];
            for (int s = 0; same != null && s < from.subMeshCount; s++)
                foreach (int i in from.GetTriangles(s))
                    if (!done[i]) { uv[i] = same(s, uv[i]); done[i] = true; }
            var one = new Dictionary<(Vector3, int, int), int>();
            var map = new int[p.Length];
            var keep = new List<int>();
            for (int i = 0; i < p.Length; i++)
            {
                var who = (p[i], Mathf.RoundToInt(uv[i].x * 4096), Mathf.RoundToInt(uv[i].y * 4096));
                if (!one.TryGetValue(who, out map[i])) { one[who] = map[i] = keep.Count; keep.Add(i); }
            }
            var to = new Mesh { name = from.name, indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
            to.SetVertices(keep.ConvertAll(i => p[i]));
            to.SetUVs(0, keep.ConvertAll(i => uv[i]));
            to.subMeshCount = from.subMeshCount;
            for (int s = 0; s < from.subMeshCount; s++) to.SetTriangles(Array.ConvertAll(from.GetTriangles(s), i => map[i]), s, false);
            to.RecalculateBounds();
            return to;
        }

        /// <summary>Normals, rounded over every edge that turns less than this many degrees.</summary>
        public static Mesh Normals(Mesh from, float degrees)
        {
            float least = Mathf.Cos(degrees * Mathf.Deg2Rad);
            Vector3[] p = from.vertices;
            Vector2[] uv = from.uv;
            var at = new Dictionary<Vector3, List<Vector3>>();
            var parts = new int[from.subMeshCount][];
            Vector3 Face(int[] t, int i) => Vector3.Cross(p[t[i + 1]] - p[t[i]], p[t[i + 2]] - p[t[i]]);
            for (int s = 0; s < parts.Length; s++)
            {
                parts[s] = from.GetTriangles(s);
                for (int i = 0; i < parts[s].Length; i += 3)
                    for (int k = 0; k < 3; k++)
                    {
                        if (!at.TryGetValue(p[parts[s][i + k]], out var faces)) at[p[parts[s][i + k]]] = faces = new List<Vector3>();
                        faces.Add(Face(parts[s], i));
                    }
            }
            var P = new List<Vector3>();
            var N = new List<Vector3>();
            var U = new List<Vector2>();
            var seen = new Dictionary<(int, Vector3), int>();
            foreach (int[] t in parts)
                for (int i = 0; i < t.Length; i += 3)
                {
                    Vector3 own = Unit(Face(t, i));
                    int a = t[i], b = t[i + 1], c = t[i + 2];
                    for (int k = 0; k < 3; k++)
                    {
                        int v = k == 0 ? a : k == 1 ? b : c;
                        Vector3 sum = Vector3.zero;
                        foreach (Vector3 f in at[p[v]]) if (Vector3.Dot(Unit(f), own) >= least) sum += f;
                        Vector3 n = sum.sqrMagnitude > 0 ? Unit(sum) : own;
                        var who = (v, new Vector3(Mathf.Round(n.x * 200), Mathf.Round(n.y * 200), Mathf.Round(n.z * 200)));
                        if (!seen.TryGetValue(who, out int now)) { seen[who] = now = P.Count; P.Add(p[v]); N.Add(n); U.Add(uv[v]); }
                        t[i + k] = now;
                    }
                }
            var to = new Mesh { name = from.name, indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
            to.SetVertices(P);
            to.SetNormals(N);
            to.SetUVs(0, U);
            to.subMeshCount = parts.Length;
            for (int s = 0; s < parts.Length; s++) to.SetTriangles(parts[s], s, false);
            to.RecalculateBounds();
            return to;
        }

        /// <summary>Takes away every separate piece smaller than this, corner to corner.</summary>
        public static void Sweep(Mesh mesh, float smallest)
        {
            int[] piece = Pieces(mesh, out var size);
            Only(mesh, piece, new HashSet<int>(size.Where(s => s.Value.size.magnitude >= smallest).Select(s => s.Key)));
        }

        /// <summary>One leaf in so many stays, and grows to cover for the others, so that the plant looks as full.</summary>
        /// <param name="leaf">How long a piece can be and still count as a leaf.</param>
        public static void Thin(Mesh mesh, int oneIn, float leaf, float most)
        {
            Vector3[] p = mesh.vertices;
            int[] piece = Pieces(mesh, out var size);
            var stays = new HashSet<int>();
            int n = 0;
            foreach (var one in size) if (one.Value.size.magnitude > leaf || n++ % oneIn == 0) stays.Add(one.Key);
            float grow = Mathf.Min(most, Mathf.Sqrt(oneIn));
            for (int i = 0; i < p.Length; i++)
            {
                Bounds b = size[piece[i]];
                if (b.size.magnitude <= leaf) p[i] = b.center + (p[i] - b.center) * grow;
            }
            mesh.vertices = p;
            Only(mesh, piece, stays);
        }
    }
}
