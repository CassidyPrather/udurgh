using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace Udurgh.Editor
{
    /// <summary>
    /// A mesh as lists, to be written out again with what is needed and in few bytes. Slim.cs says when.
    /// What Unity compresses itself comes out as bits that nothing can pack any further; plain numbers that are rounded,
    /// each corner once and in the order they are used, take less than half of that in a download, and in memory too.
    /// </summary>
    public class Shape
    {
        public Vector3[] at, normals;
        public Vector4[] tangents;
        public Color32[] colours;
        public Vector2[] uv, light;
        public int[][] parts;               // the corners of the triangles, a list for each material

        /// <summary>A PC gets finer numbers: what is left off is too small to see there either.</summary>
        public static bool Fine => !Phones.Here;

        public int Triangles => parts.Sum(p => p.Length) / 3;

        /// <returns>Null if there is anything in it that would be lost.</returns>
        public static Shape Read(Mesh mesh)
        {
            if (mesh.vertexCount == 0 || mesh.blendShapeCount > 0 || mesh.bindposeCount > 0) return null;
            foreach (var a in mesh.GetVertexAttributes())
            {
                bool known = a.attribute == VertexAttribute.Position || a.attribute == VertexAttribute.Normal || a.attribute == VertexAttribute.Tangent
                    || a.attribute == VertexAttribute.Color && a.dimension == 4
                    || (a.attribute == VertexAttribute.TexCoord0 || a.attribute == VertexAttribute.TexCoord1) && a.dimension == 2;
                if (!known) return null;
            }
            for (int i = 0; i < mesh.subMeshCount; i++) if (mesh.GetTopology(i) != MeshTopology.Triangles) return null;
            var shape = new Shape { at = mesh.vertices, normals = mesh.normals, tangents = mesh.tangents, uv = mesh.uv, light = mesh.uv2 };
            if (mesh.HasVertexAttribute(VertexAttribute.Color))
            {
                if (mesh.GetVertexAttributeFormat(VertexAttribute.Color) != VertexAttributeFormat.UNorm8
                    && mesh.colors.Any(c => !(c.r >= 0 && c.g >= 0 && c.b >= 0 && c.a >= 0 && c.r <= 1 && c.g <= 1 && c.b <= 1 && c.a <= 1))) return null;
                shape.colours = mesh.colors32;
            }
            int n = shape.at.Length;
            if (shape.normals.Length != n) shape.normals = null;
            if (shape.tangents.Length != n) shape.tangents = null;
            if (shape.uv.Length != n) shape.uv = null;
            if (shape.light.Length != n) shape.light = null;
            shape.parts = new int[mesh.subMeshCount][];
            for (int i = 0; i < shape.parts.Length; i++) shape.parts[i] = mesh.GetTriangles(i);
            return shape;
        }

        /// <summary>Blanks what no material reads, and drops it where that is so for the whole mesh.</summary>
        public void Keep(Reads[] reads)
        {
            var need = new Reads[at.Length];
            for (int i = 0; i < parts.Length; i++) foreach (int v in parts[i]) need[v] |= reads[i];
            T[] Only<T>(T[] all, Reads what, T blank)
            {
                if (all == null || !need.Any(r => (r & what) != 0)) return null;
                for (int i = 0; i < all.Length; i++) if ((need[i] & what) == 0) all[i] = blank;
                return all;
            }
            normals = Only(normals, Reads.Normal, Vector3.up);
            tangents = Only(tangents, Reads.Tangent, new Vector4(1, 0, 0, 1));
            colours = Only(colours, Reads.Colour, new Color32(255, 255, 255, 255));
            uv = Only(uv, Reads.Uv, Vector2.zero);
            light = Only(light, Reads.Light, Vector2.zero);
            // A shader that finds no colours takes white.
            if (colours != null && colours.All(c => c.r == 255 && c.g == 255 && c.b == 255 && c.a == 255)) colours = null;
        }

        private struct Corner : IEquatable<Corner>
        {
            public int x, y, z, tangent, colour, u, v, light;
            public long normal;
            public bool Equals(Corner o) => x == o.x && y == o.y && z == o.z && normal == o.normal && tangent == o.tangent && colour == o.colour && u == o.u && v == o.v && light == o.light;
            public override bool Equals(object o) => o is Corner c && Equals(c);
            public override int GetHashCode() { unchecked { return (((((((x * 397 ^ y) * 397 ^ z) * 397 ^ normal.GetHashCode()) * 397 ^ tangent) * 397 ^ colour) * 397 ^ u) * 397 ^ v) * 397 ^ light; } }
        }

        private static int Whole(float x, float grain) => float.IsNaN(x) ? 0 : (int)Math.Round((double)x * grain);
        private static sbyte Small(float x) => (sbyte)Math.Round(Math.Min(1, Math.Max(-1, x)) * 127);
        private static ushort Unit(float x) => (ushort)Math.Round(Math.Min(1, Math.Max(0, x)) * 65535);
        private static int Bytes(int a, int b, int c, int d) => (a & 255) | (b & 255) << 8 | (c & 255) << 16 | (d & 255) << 24;

        // A thousandth each way: a direction to a twentieth of a degree.
        private static int Fair(float x) => (int)Math.Round(Math.Min(1, Math.Max(-1, x)) * 1023);
        private static long Way(Vector3 v) => Fine ? (Fair(v.x) + 2048L) << 24 | (Fair(v.y) + 2048L) << 12 | (Fair(v.z) + 2048L) : (uint)Bytes(Small(v.x), Small(v.y), Small(v.z), 0);

        // An eighth of a texel of the largest textures, which are 2048 wide on a PC and 512 on a headset.
        public static float UvGrain => Fine ? 16384 : 4096;

        /// <summary>Rounds, makes one corner of those that are then the same, and puts triangles beside their neighbours.</summary>
        /// <param name="grain">How many steps there are in one unit of the mesh.</param>
        public void Tidy(float grain)
        {
            bool inside = light == null || light.All(l => l.x >= 0 && l.y >= 0 && l.x <= 1 && l.y <= 1);
            float turn = Fine ? 64 : 32;
            var known = new Dictionary<Corner, int>(at.Length);
            var now = new int[at.Length];
            var first = new List<int>(at.Length);
            for (int i = 0; i < at.Length; i++)
            {
                var c = new Corner { x = Whole(at[i].x, grain), y = Whole(at[i].y, grain), z = Whole(at[i].z, grain) };
                if (normals != null) c.normal = Way(normals[i]);
                // Which way the bumps lie needs less.
                if (tangents != null) c.tangent = Bytes((int)Math.Round(tangents[i].x * turn), (int)Math.Round(tangents[i].y * turn), (int)Math.Round(tangents[i].z * turn), tangents[i].w < 0 ? -1 : 1);
                if (colours != null) c.colour = Bytes(colours[i].r, colours[i].g, colours[i].b, colours[i].a);
                if (uv != null) { c.u = Whole(uv[i].x, UvGrain); c.v = Whole(uv[i].y, UvGrain); }
                if (light != null) c.light = inside ? Unit(light[i].x) | Unit(light[i].y) << 16 : Whole(light[i].x, 16384) * 397 ^ Whole(light[i].y, 16384);
                if (!known.TryGetValue(c, out now[i])) { known[c] = now[i] = first.Count; first.Add(i); }
            }
            // By where a corner is first used.
            var place = new int[first.Count];
            var order = new List<int>(first.Count);
            for (int m = 0; m < parts.Length; m++)
            {
                parts[m] = Strips(parts[m], now);
                for (int i = 0; i < parts[m].Length; i++)
                {
                    int v = parts[m][i];
                    if (place[v] == 0) { order.Add(first[v]); place[v] = order.Count; }
                    parts[m][i] = place[v] - 1;
                }
            }
            T[] Some<T>(T[] all) { if (all == null) return null; var s = new T[order.Count]; for (int i = 0; i < s.Length; i++) s[i] = all[order[i]]; return s; }
            at = Some(at); normals = Some(normals); tangents = Some(tangents); colours = Some(colours); uv = Some(uv); light = Some(light);
            for (int i = 0; i < at.Length; i++)
            {
                at[i] = new Vector3((float)(Whole(at[i].x, grain) / (double)grain), (float)(Whole(at[i].y, grain) / (double)grain), (float)(Whole(at[i].z, grain) / (double)grain));
                if (uv != null) uv[i] = new Vector2(Whole(uv[i].x, UvGrain) / UvGrain, Whole(uv[i].y, UvGrain) / UvGrain);
            }
        }

        // From each triangle to one beside it, for as long as there is one: the numbers then repeat, and a graphics
        // processor still has the corners at hand.
        private static int[] Strips(int[] old, int[] now)
        {
            var t = new List<int>(old.Length);
            for (int i = 0; i < old.Length; i += 3)
            {
                int a = now[old[i]], b = now[old[i + 1]], c = now[old[i + 2]];
                if (a != b && b != c && c != a) { t.Add(a); t.Add(b); t.Add(c); }
            }
            int count = t.Count / 3, seed = 0;
            var beside = new Dictionary<long, int>(t.Count, Mix.It);
            long Edge(int a, int b) => (long)a << 32 | (uint)b;
            for (int i = 0; i < t.Count; i++) beside[Edge(t[i], t[i % 3 == 2 ? i - 2 : i + 1])] = i;
            var done = new bool[count];
            var result = new int[t.Count];
            var back = new Stack<int>();
            int n = 0;
            void Put(int corner)
            {
                int f = corner / 3, k = corner % 3;
                done[f] = true;
                back.Push(n);
                for (int i = 0; i < 3; i++) result[n++] = t[f * 3 + (k + i) % 3];
            }
            bool Next(int from)
            {
                int a = result[from], b = result[from + 1], c = result[from + 2];
                if (beside.TryGetValue(Edge(c, b), out int s) && !done[s / 3] || beside.TryGetValue(Edge(a, c), out s) && !done[s / 3] || beside.TryGetValue(Edge(b, a), out s) && !done[s / 3]) { Put(s); return true; }
                return false;
            }
            while (n < result.Length)
            {
                while (back.Count > 0 && !Next(back.Peek())) back.Pop();
                if (back.Count > 0) continue;
                while (done[seed]) seed++;
                Put(seed * 3);
            }
            return result;
        }

        private static bool Inside(Vector2[] all) => all.All(v => v.x >= 0 && v.y >= 0 && v.x <= 1 && v.y <= 1);

        // What is written, stream by stream. Unity wants the kinds in this order, and there are four streams at most.
        private List<byte[]> Streams(out VertexAttributeDescriptor[] layout)
        {
            var all = new List<byte[]>();
            var kinds = new List<VertexAttributeDescriptor>();
            void Kind(VertexAttribute what, VertexAttributeFormat format, int many) => kinds.Add(new VertexAttributeDescriptor(what, format, many, all.Count));
            void Stream(Action<System.IO.BinaryWriter, int> corner)
            {
                var to = new System.IO.MemoryStream();
                using (var w = new System.IO.BinaryWriter(to)) for (int i = 0; i < at.Length; i++) corner(w, i);
                all.Add(to.ToArray());
            }
            Kind(VertexAttribute.Position, VertexAttributeFormat.Float32, 3);
            Stream((w, i) => { w.Write(at[i].x); w.Write(at[i].y); w.Write(at[i].z); });
            if (normals != null || tangents != null)
            {
                if (normals != null) Kind(VertexAttribute.Normal, Fine ? VertexAttributeFormat.SNorm16 : VertexAttributeFormat.SNorm8, 4);
                if (tangents != null) Kind(VertexAttribute.Tangent, VertexAttributeFormat.SNorm8, 4);
                Stream((w, i) =>
                {
                    if (normals != null && Fine) { w.Write((short)(Fair(normals[i].x) * 32)); w.Write((short)(Fair(normals[i].y) * 32)); w.Write((short)(Fair(normals[i].z) * 32)); w.Write((short)32767); }
                    else if (normals != null) { w.Write(Small(normals[i].x)); w.Write(Small(normals[i].y)); w.Write(Small(normals[i].z)); w.Write((sbyte)127); }
                    if (tangents != null) { w.Write(Small(tangents[i].x)); w.Write(Small(tangents[i].y)); w.Write(Small(tangents[i].z)); w.Write((sbyte)(tangents[i].w < 0 ? -127 : 127)); }
                });
            }
            if (colours != null)
            {
                Kind(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4);
                Stream((w, i) => { w.Write(colours[i].r); w.Write(colours[i].g); w.Write(colours[i].b); w.Write(colours[i].a); });
            }
            if (uv != null || light != null)
            {
                // Halves get coarse towards 1 and beyond. Sixteen whole bits from 0 to 1 are finer than a texel everywhere.
                VertexAttributeFormat laid = !Fine ? VertexAttributeFormat.Float16 : uv != null && Inside(uv) ? VertexAttributeFormat.UNorm16 : VertexAttributeFormat.Float32;
                VertexAttributeFormat lit = light != null && Inside(light) ? VertexAttributeFormat.UNorm16 : Fine ? VertexAttributeFormat.Float32 : VertexAttributeFormat.Float16;
                if (uv != null) Kind(VertexAttribute.TexCoord0, laid, 2);
                if (light != null) Kind(VertexAttribute.TexCoord1, lit, 2);
                void One(System.IO.BinaryWriter w, VertexAttributeFormat as_, float x)
                {
                    if (as_ == VertexAttributeFormat.Float32) w.Write(x); else w.Write(as_ == VertexAttributeFormat.UNorm16 ? Unit(x) : Mathf.FloatToHalf(x));
                }
                Stream((w, i) =>
                {
                    if (uv != null) { One(w, laid, uv[i].x); One(w, laid, uv[i].y); }
                    if (light != null) { One(w, lit, light[i].x); One(w, lit, light[i].y); }
                });
            }
            layout = kinds.ToArray();
            return all;
        }

        /// <summary>What it takes in memory and, about, in a download. As it is written here, or as a model or a joined mesh was before.</summary>
        public enum As { Plain, Joined, Model }
        public (long memory, long packed) Weigh(As how)
        {
            int n = at.Length, corners = parts.Sum(p => p.Length), wide = n > 65535 ? 4 : 2;
            if (how == As.Model)
            {
                // Unity unpacks it to whole numbers. In the file it is bits: 20 for each number of a place, 10 for one of a direction.
                int bits = 60 + (normals != null ? 21 : 0) + (tangents != null ? 22 : 0) + (colours != null ? 32 : 0) + (uv != null ? 38 : 0) + (light != null ? 38 : 0);
                int each = 12 + (normals != null ? 12 : 0) + (tangents != null ? 16 : 0) + (colours != null ? 4 : 0) + (uv != null ? 8 : 0) + (light != null ? 8 : 0);
                return ((long)n * each + (long)corners * wide, ((long)n * bits + (long)corners * (int)Math.Ceiling(Math.Log(Math.Max(2, n), 2))) / 8);
            }
            var all = new System.IO.MemoryStream();
            void Add(int number, int size) { for (int i = 0; i < size; i++) all.WriteByte((byte)(number >> (8 * i))); }
            foreach (int[] part in parts) foreach (int i in part) Add(i, wide);
            if (how == As.Plain)
            {
                foreach (byte[] stream in Streams(out _)) all.Write(stream, 0, stream.Length);
                return (all.Length, Phones.Packed(all.ToArray()));
            }
            void Direction(Vector3 v, float w)
            {
                foreach (float f in new[] { v.x, v.y, v.z, w }) Add((int)Math.Round(f * 4095) * 8, 2);
            }
            foreach (Vector3 p in at)
                foreach (float f in new[] { p.x, p.y, p.z }) all.Write(BitConverter.GetBytes((float)Math.Round(f * 16384) / 16384), 0, 4);
            for (int i = 0; i < n; i++) { if (normals != null) Direction(normals[i], 1); if (tangents != null) Direction(tangents[i], tangents[i].w); }
            if (colours != null) foreach (Color32 c in colours) Add(Bytes(c.r, c.g, c.b, c.a), 4);
            for (int i = 0; i < n; i++)
            {
                if (uv != null) { all.Write(BitConverter.GetBytes((float)Math.Round(uv[i].x * 16384) / 16384), 0, 4); all.Write(BitConverter.GetBytes((float)Math.Round(uv[i].y * 16384) / 16384), 0, 4); }
                if (light != null) { Add(Unit(light[i].x), 2); Add(Unit(light[i].y), 2); }
            }
            return (all.Length, Phones.Packed(all.ToArray()));
        }

        /// <summary>Puts this in the place of whatever was in a mesh.</summary>
        public void Write(Mesh mesh)
        {
            // All around the old: a headset culls by it, and a tree in the wind keeps its room.
            Bounds bounds = mesh.vertexCount > 0 ? mesh.bounds : new Bounds();
            int n = at.Length;
            List<byte[]> streams = Streams(out VertexAttributeDescriptor[] layout);
            mesh.Clear(false);
            mesh.SetVertexBufferParams(n, layout);
            for (int i = 0; i < streams.Count; i++) mesh.SetVertexBufferData(streams[i], 0, 0, streams[i].Length, i, MeshUpdateFlags.DontRecalculateBounds);
            mesh.indexFormat = n > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16;
            mesh.subMeshCount = parts.Length;
            for (int i = 0; i < parts.Length; i++) mesh.SetTriangles(parts[i], i, true);
            if (bounds.size != Vector3.zero) mesh.bounds = bounds;
            // One whose numbers Unity has thrown away takes none, and is then empty.
            if (mesh.vertexCount != n || mesh.subMeshCount != parts.Length || parts.Where((p, i) => mesh.GetIndexCount(i) != p.Length).Any()) throw new InvalidOperationException($"{mesh.name} does not have what was written to it");
        }
    }
}
