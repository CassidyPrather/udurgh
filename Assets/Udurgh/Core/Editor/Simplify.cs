using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>What .NET makes of two neighbouring numbers in one, or of points on a grid, is nearly always the same: that took most of the time.</summary>
    public class Mix : IEqualityComparer<long>, IEqualityComparer<Vector3>, IEqualityComparer<Vector3Int>
    {
        public static readonly Mix It = new Mix();
        private static int Stir(ulong h) { h *= 0x9E3779B97F4A7C15; h ^= h >> 32; return (int)h; }
        public bool Equals(long a, long b) => a == b;
        public int GetHashCode(long a) => Stir((ulong)a);
        public bool Equals(Vector3 a, Vector3 b) => a.Equals(b);
        public int GetHashCode(Vector3 a) => Stir((((ulong)(uint)a.x.GetHashCode() * 31 + (uint)a.y.GetHashCode()) * 0x100000001B3) ^ (uint)a.z.GetHashCode());
        public bool Equals(Vector3Int a, Vector3Int b) => a.x == b.x && a.y == b.y && a.z == b.z;
        public int GetHashCode(Vector3Int a) => Stir((((ulong)(uint)a.x * 0x100000001B3) + (uint)a.y) * 0x100000001B3 + (uint)a.z);
    }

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

        /// <summary>What else may not change by much. A list that is null is one that nobody reads.</summary>
        public class Care
        {
            public Vector3[] normals;
            public Vector2[] uv, light;
            public Color32[] colours;
            /// <summary>For each corner, how many times the error it may be off. Null is once.</summary>
            public float[] far;
            /// <summary>Corners on open edges that have to stay, since another mesh goes on from there. Null is all of them.</summary>
            public bool[] hold;
            /// <summary>How far the shading, 0 to 1, and a colour, 0 to 255, may be off at a corner that is gone.</summary>
            public float turned = 0.15f, tinted = 12;
            /// <summary>No new edge is longer: on a headset fog is worked out at the corners, and wide triangles get it wrong.</summary>
            public float longest = float.MaxValue;
        }

        /// <param name="error">How far the surface may move, in the units of the points.</param>
        /// <param name="care">With it, open edges stay exactly where they are, so that no seam opens between two parts, and
        /// no corner that goes is further than the error from what is left. A texture may slide as far as the surface may move.</param>
        /// <returns>The corners of the triangles that are left, a list for each material.</returns>
        public static int[][] Run(Vector3[] p, int[][] parts, float error, Care care = null)
        {
            if (error <= 0) return parts;
            // Corners at one place are one point, whatever their normals and textures; but where more than two triangles
            // meet at an edge, as when a sheet has a front and a back, only those go together that go on from each other.
            var places = new Dictionary<Vector3, int>(p.Length, Mix.It);
            var place = new int[p.Length];
            for (int i = 0; i < p.Length; i++) if (!places.TryGetValue(p[i], out place[i])) places[p[i]] = place[i] = places.Count;
            int total = 0;
            foreach (int[] part in parts) total += part.Length / 3;
            var tri = new int[total * 3];
            var made = new int[total];
            var alive = new bool[total];
            var facing = new Vector3[total];
            int t = 0, left = 0;
            var sides = new Dictionary<long, List<int>>(total * 2, Mix.It);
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
            var ours = new Dictionary<long, int>(Mix.It);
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
            float[] limit = Limits(error, care, tri, alive, at, where, from);
            if (care?.far != null) Layers(limit, tri, alive, at, where);
            var strayed = new float[points];             // how much of what shading and textures may be off has been used up here
            var carried = new List<int>[points];         // the points that are gone and lay here, unless the surface is still where they were

            // How far from the surface, and how far from its edges and seams: apart, or a wide sheet drowns out its own edge.
            var q = new Quadric[points];
            var hem = new Quadric[points];
            var edges = new Dictionary<long, (int count, int va, int vb, int m)>(total * 2, Mix.It);
            var fixedPoint = new bool[points];
            var border = new HashSet<long>(Mix.It);
            var onBorder = new bool[points];
            if (care != null)
            {
                // The front and the back of a sheet lie on each other. Each with triangles of its own, they would flicker.
                var first = new Dictionary<int, int>(points);
                for (int i = 0; i < from.Count; i++)
                {
                    int here = place[from[i]], point = at[i];
                    if (care.hold != null && care.hold[from[i]]) fixedPoint[point] = true;
                    if (!first.TryGetValue(here, out int other)) first[here] = point;
                    else if (other != point) fixedPoint[other] = fixedPoint[point] = true;
                }
                // At its rim the two may be one point, but there is a triangle on the back of each.
                var seen = new Dictionary<(int, int, int), int>(left);
                for (t = 0; t < total; t++)
                {
                    if (!alive[t]) continue;
                    int a = place[from[tri[t * 3]]], b = place[from[tri[t * 3 + 1]]], c = place[from[tri[t * 3 + 2]]];
                    if (a > b) (a, b) = (b, a);
                    if (b > c) (b, c) = (c, b);
                    if (a > b) (a, b) = (b, a);
                    if (!seen.TryGetValue((a, b, c), out int twin)) { seen[(a, b, c)] = t; continue; }
                    for (int k = 0; k < 3; k++) fixedPoint[at[tri[t * 3 + k]]] = fixedPoint[at[tri[twin * 3 + k]]] = true;
                }
            }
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
                if (fixedPoint[a] || onBorder[a] && (care != null && care.hold == null || !border.Contains(Key(a, b)))) return;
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
            while (heap.Count > 0)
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
                    if (care != null && Math.Max((p1 - to).sqrMagnitude, (p2 - to).sqrMagnitude) > care.longest * care.longest) { ok = false; break; }
                }
                if (!ok) continue;
                if (care != null)
                {
                    float most = Math.Min(limit[a], limit[b]);
                    if (!Fits(a, b, most, out bool flat)) continue;
                    float off = strayed[a] + Off(a, b, most);
                    if (off > 1) continue;
                    strayed[b] = Math.Max(strayed[b], off);
                    if (!flat || carried[a] != null)
                    {
                        carried[b] = carried[b] ?? new List<int>(4);
                        if (carried[a] != null) carried[b].AddRange(carried[a]);
                        if (!flat) carried[b].Add(a);
                        carried[a] = null;
                    }
                }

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

            // Whether a, and all that went here before it, would be near enough to what is left if a went to b.
            bool Fits(int a, int b, float most, out bool flat)
            {
                float Away(Vector3 p)
                {
                    float least = float.MaxValue;
                    foreach (int f in near[a])
                    {
                        int k = at[tri[f * 3]] == a ? 0 : at[tri[f * 3 + 1]] == a ? 1 : 2, i1 = at[tri[f * 3 + (k + 1) % 3]], i2 = at[tri[f * 3 + (k + 2) % 3]];
                        if (i1 == b || i2 == b) continue;
                        Nearest(p, where[b], where[i1], where[i2], out float d);
                        least = Math.Min(least, d);
                    }
                    foreach (int f in near[b])
                    {
                        int i0 = at[tri[f * 3]], i1 = at[tri[f * 3 + 1]], i2 = at[tri[f * 3 + 2]];
                        if (i0 == a || i1 == a || i2 == a) continue;
                        Nearest(p, where[i0], where[i1], where[i2], out float d);
                        least = Math.Min(least, d);
                    }
                    return least;
                }
                float own = Away(where[a]);
                flat = own < 1e-5f;
                if (own > most) return false;
                // Many to look after take long, and are far enough simplified.
                if ((carried[a]?.Count ?? 0) + (carried[b]?.Count ?? 0) > 40) return false;
                if (carried[a] != null) foreach (int o in carried[a]) if (Away(where[o]) > most) return false;
                if (carried[b] != null) foreach (int o in carried[b]) if (Away(where[o]) > most) return false;
                return true;
            }

            // How far what is on the surface would be from what it was at a, if a went to b. 1 is as far as it may.
            float Off(int a, int b, float most)
            {
                float worst = 0;
                foreach (var pair in turn)
                {
                    int va = pair.Key, best = -1;
                    float close = float.MaxValue;
                    Vector3 share = Vector3.zero;
                    foreach (int f in near[a])
                    {
                        int k = tri[f * 3] == va ? 0 : tri[f * 3 + 1] == va ? 1 : tri[f * 3 + 2] == va ? 2 : -1;
                        if (k < 0 || at[tri[f * 3]] == b || at[tri[f * 3 + 1]] == b || at[tri[f * 3 + 2]] == b) continue;
                        Vector3 s = Nearest(where[a], where[b], where[at[tri[f * 3 + (k + 1) % 3]]], where[at[tri[f * 3 + (k + 2) % 3]]], out float d);
                        if (d < close) { close = d; share = s; best = f * 3 + k; }
                    }
                    if (best < 0) continue;
                    int v1 = best - best % 3 + (best + 1) % 3, v2 = best - best % 3 + (best + 2) % 3;
                    float l1 = (where[at[tri[v1]]] - where[a]).magnitude, l2 = (where[at[tri[v2]]] - where[a]).magnitude;
                    int i0 = from[va], ib = from[pair.Value], i1 = from[tri[v1]], i2 = from[tri[v2]];
                    if (care.normals != null)
                        worst = Math.Max(worst, (Unit(care.normals[ib] * share.x + care.normals[i1] * share.y + care.normals[i2] * share.z) - care.normals[i0]).magnitude / care.turned);
                    if (care.uv != null) worst = Math.Max(worst, Slid(care.uv));
                    if (care.light != null) worst = Math.Max(worst, Slid(care.light));
                    if (care.colours != null)
                    {
                        Color32 c0 = care.colours[i0], cb = care.colours[ib], c1 = care.colours[i1], c2 = care.colours[i2];
                        float Tint(byte x0, byte xb, byte x1, byte x2) => Math.Abs(xb * share.x + x1 * share.y + x2 * share.z - x0) / care.tinted;
                        worst = Math.Max(worst, Math.Max(Math.Max(Tint(c0.r, cb.r, c1.r, c2.r), Tint(c0.g, cb.g, c1.g, c2.g)), Math.Max(Tint(c0.b, cb.b, c1.b, c2.b), Tint(c0.a, cb.a, c1.a, c2.a))));
                    }
                    float Slid(Vector2[] uv)
                    {
                        float perMetre = Math.Max((uv[i1] - uv[i0]).magnitude / Math.Max(l1, 1e-6f), (uv[i2] - uv[i0]).magnitude / Math.Max(l2, 1e-6f));
                        return (uv[ib] * share.x + uv[i1] * share.y + uv[i2] * share.z - uv[i0]).magnitude / (perMetre * most + 1e-4f);
                    }
                }
                return worst;
            }

            var result = new List<int>[parts.Length];
            for (int m = 0; m < parts.Length; m++) result[m] = new List<int>();
            for (t = 0; t < total; t++) if (alive[t]) { result[made[t]].Add(from[tri[t * 3]]); result[made[t]].Add(from[tri[t * 3 + 1]]); result[made[t]].Add(from[tri[t * 3 + 2]]); }
            return Array.ConvertAll(result, l => l.ToArray());
        }

        /// <summary>The shares of a, b and c in the point of their triangle that is nearest to p, and how far that is.</summary>
        private static Vector3 Nearest(Vector3 p, Vector3 a, Vector3 b, Vector3 c, out float away)
        {
            Vector3 ab = b - a, ac = c - a, n = Vector3.Cross(ab, ac);
            float nn = n.sqrMagnitude;
            Vector3 share = Vector3.zero;
            if (nn > 1e-24f)
            {
                float v = Vector3.Dot(Vector3.Cross(p - a, ac), n) / nn, w = Vector3.Dot(Vector3.Cross(ab, p - a), n) / nn;
                share = new Vector3(1 - v - w, v, w);
            }
            if (nn <= 1e-24f || share.x < 0 || share.y < 0 || share.z < 0)
            {
                // Outside, so on an edge.
                float least = float.MaxValue;
                float Along(Vector3 s, Vector3 e) { Vector3 d = e - s; float l = d.sqrMagnitude; return l > 0 ? Math.Min(1, Math.Max(0, Vector3.Dot(p - s, d) / l)) : 0; }
                void Try(Vector3 s) { float d = (a * s.x + b * s.y + c * s.z - p).sqrMagnitude; if (d < least) { least = d; share = s; } }
                float t = Along(a, b); Try(new Vector3(1 - t, t, 0));
                t = Along(b, c); Try(new Vector3(0, 1 - t, t));
                t = Along(a, c); Try(new Vector3(1 - t, 0, t));
            }
            away = (a * share.x + b * share.y + c * share.z - p).magnitude;
            return share;
        }

        /// <summary>What is thin or small may move less: a cable has to stay a cable. How far, for each point.</summary>
        private static float[] Limits(float error, Care care, int[] tri, bool[] alive, List<int> at, List<Vector3> where, List<int> from)
        {
            bool careful = care != null;
            float[] far = null;
            if (care?.far != null)
            {
                far = new float[where.Count];
                for (int i = 0; i < from.Count; i++) far[at[i]] = care.far[from[i]];
            }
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
            // Which pieces are open somewhere, and so have no inside.
            var open = new bool[where.Count];
            if (careful)
            {
                var edges = new Dictionary<long, int>(alive.Length * 2, Mix.It);
                for (int t = 0; t < alive.Length; t++)
                    for (int k = 0; alive[t] && k < 3; k++)
                    {
                        long key = Key(at[tri[t * 3 + k]], at[tri[t * 3 + (k + 1) % 3]]);
                        edges.TryGetValue(key, out int n);
                        edges[key] = n + 1;
                    }
                foreach (var e in edges) if (e.Value == 1) open[Find((int)(e.Key >> 32))] = true;
            }
            var limit = new float[where.Count];
            for (int i = 0; i < limit.Length; i++)
            {
                int l = Find(i);
                // For a rod this is its radius.
                float thick = area[l] > 0 ? (float)(2 * Math.Abs(volume[l]) / area[l]) : 0, size = (high[l] - low[l]).magnitude;
                float allowed = far != null ? error * far[i] : error, small = far != null ? 0.12f : 0.035f, thin = far != null ? 0.6f : 0.45f;
                float most = Math.Min(allowed, size * small);
                // A sheet with no inside has no thickness to lose.
                if (thick > 0.0008f) most = Math.Min(most, thick * thin);
                limit[i] = Math.Max(most, Math.Min(allowed, 0.0004f));
                // Two sides closer than that would come through each other.
                if (careful && !open[l]) limit[i] = Math.Min(limit[i], thick * thin);
            }
            return limit;
        }

        // A label on a jar, a hair over it: two pieces that lie on each other may move less than half of what is between them.
        private static void Layers(float[] limit, int[] tri, bool[] alive, List<int> at, List<Vector3> where)
        {
            const float cell = 0.012f;
            var leader = new int[where.Count];
            var facing = new Vector3[where.Count];
            for (int i = 0; i < leader.Length; i++) leader[i] = i;
            int Find(int i) { while (leader[i] != i) i = leader[i] = leader[leader[i]]; return i; }
            for (int t = 0; t < alive.Length; t++)
            {
                if (!alive[t]) continue;
                int a = at[tri[t * 3]], b = at[tri[t * 3 + 1]], c = at[tri[t * 3 + 2]];
                leader[Find(b)] = Find(a);
                leader[Find(c)] = Find(a);
                Vector3 n = Vector3.Cross(where[b] - where[a], where[c] - where[a]);
                facing[a] += n; facing[b] += n; facing[c] += n;
            }
            var cells = new Dictionary<(int, int, int), List<int>>(where.Count);
            (int, int, int) Cell(Vector3 p) => ((int)Math.Floor(p.x / cell), (int)Math.Floor(p.y / cell), (int)Math.Floor(p.z / cell));
            for (int i = 0; i < where.Count; i++)
            {
                facing[i] = Unit(facing[i]);
                var c = Cell(where[i]);
                if (!cells.TryGetValue(c, out var list)) cells[c] = list = new List<int>(2);
                if (list.Count < 24) list.Add(i);
            }
            if (cells.Count == 0) return;
            for (int i = 0; i < where.Count; i++)
            {
                var (x, y, z) = Cell(where[i]);
                int mine = Find(i);
                for (int dx = -1; dx <= 1; dx++) for (int dy = -1; dy <= 1; dy++) for (int dz = -1; dz <= 1; dz++)
                {
                    if (!cells.TryGetValue((x + dx, y + dy, z + dz), out var list)) continue;
                    foreach (int o in list)
                    {
                        if (Vector3.Dot(facing[i], facing[o]) < 0.7f || Find(o) == mine) continue;
                        float gap = Math.Abs(Vector3.Dot(facing[i], where[o] - where[i]));
                        if (gap > 1e-5f && gap * 0.4f < limit[i]) limit[i] = gap * 0.4f;
                    }
                }
            }
        }

        // Unity calls anything shorter than 0.00001 nothing.
        private static Vector3 Unit(Vector3 v) { float m = v.magnitude; return m > 1e-14f ? v / m : Vector3.zero; }

        private static long Key(int a, int b) => a < b ? ((long)a << 32) | (uint)b : ((long)b << 32) | (uint)a;

        public class Job
        {
            public Vector3[] at;
            public int[][] parts;
            /// <summary>One after the other, each from what the one before left: it adds up.</summary>
            public float[] errors;
            public Care care;
        }

        public static int[][][] Steps(Job j)
        {
            var steps = new int[j.errors.Length][][];
            int[][] now = j.parts;
            for (int i = 0; i < steps.Length; i++) steps[i] = now = Run(j.at, now, j.errors[i], j.care);
            return steps;
        }

        /// <summary>Many at once, on every core: for each, what is left after each error. Library/Simplified keeps it for the next time.</summary>
        public static int[][][][] All(Job[] jobs)
        {
            const string folder = "Library/Simplified";
            Directory.CreateDirectory(folder);
            string[] files = Array.ConvertAll(jobs, j => $"{folder}/{Name(j)}");
            int[][][][] all = Array.ConvertAll(files, f => File.Exists(f) ? Read(f) : null);
            // The largest first, or the last core is left alone with it.
            int[] order = Enumerable.Range(0, jobs.Length).Where(i => all[i] == null).OrderByDescending(i => jobs[i].at.Length).ToArray();
            int next = -1;
            System.Threading.Tasks.Parallel.For(0, Math.Max(1, Environment.ProcessorCount - 1), _ =>
            {
                for (int k = System.Threading.Interlocked.Increment(ref next); k < order.Length; k = System.Threading.Interlocked.Increment(ref next))
                {
                    all[order[k]] = Steps(jobs[order[k]]);
                }
            });
            foreach (int i in order) Write(files[i], all[i]);
            return all;
        }

        // By what is in it, so that a model that has changed gets another.
        private static Hash128 Name(Job j)
        {
            var hash = new Hash128();
            hash.Append("9");                           // counts up when Run does something else
            hash.Append(j.errors);
            hash.Append(j.at);
            foreach (int[] part in j.parts) { hash.Append(part.Length); hash.Append(part); }
            hash.Append(j.care == null ? 0 : j.care.longest);
            if (j.care != null) { hash.Append(j.care.turned); hash.Append(j.care.tinted); }
            if (j.care?.far != null) hash.Append(j.care.far);
            if (j.care?.hold != null) hash.Append(Array.ConvertAll(j.care.hold, h => h ? 1 : 0));
            if (j.care?.normals != null) hash.Append(j.care.normals);
            if (j.care?.uv != null) hash.Append(j.care.uv);
            if (j.care?.light != null) hash.Append(j.care.light);
            if (j.care?.colours != null) hash.Append(j.care.colours);
            return hash;
        }

        private static int[][][] Read(string file)
        {
            using (var r = new BinaryReader(File.OpenRead(file)))
            {
                var steps = new int[r.ReadInt32()][][];
                for (int s = 0; s < steps.Length; s++)
                {
                    steps[s] = new int[r.ReadInt32()][];
                    for (int i = 0; i < steps[s].Length; i++)
                    {
                        steps[s][i] = new int[r.ReadInt32()];
                        for (int k = 0; k < steps[s][i].Length; k++) steps[s][i][k] = r.ReadInt32();
                    }
                }
                return steps;
            }
        }

        private static void Write(string file, int[][][] steps)
        {
            using (var w = new BinaryWriter(File.Create(file)))
            {
                w.Write(steps.Length);
                foreach (int[][] parts in steps)
                {
                    w.Write(parts.Length);
                    foreach (int[] part in parts)
                    {
                        w.Write(part.Length);
                        foreach (int i in part) w.Write(i);
                    }
                }
            }
        }

        /// <summary>A copy of a mesh with these triangles, and only the corners they use.</summary>
        /// <param name="at">Where its corners are now, if they moved.</param>
        public static Mesh Take(Mesh from, int[][] parts, Vector3[] at = null)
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
            to.vertices = Some(at ?? from.vertices);
            to.normals = Some(from.normals);
            to.tangents = Some(from.tangents);
            to.uv = Some(from.uv);
            to.uv2 = Some(from.uv2);
            // The same kinds of data as it had, or Unity would not join it with the others.
            if (from.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.Color))
            {
                if (from.GetVertexAttributeFormat(UnityEngine.Rendering.VertexAttribute.Color) == UnityEngine.Rendering.VertexAttributeFormat.UNorm8) to.colors32 = Some(from.colors32);
                else to.colors = Some(from.colors);
            }
            to.subMeshCount = parts.Length;
            for (int i = 0; i < parts.Length; i++) to.SetTriangles(parts[i], i, false);
            to.RecalculateBounds();
            Bounds size = from.bounds;
            size.Encapsulate(to.bounds);
            to.bounds = size;
            return to;
        }
    }
}
