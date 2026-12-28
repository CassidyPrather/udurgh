using System.Collections.Generic;
using System.Linq;
using Unity.Collections;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace Udurgh.Editor
{
    /// <summary>
    /// Leaves out of a build what nothing in it reads. It works on the copy of the scene that is being built or
    /// played: no room, model or baked scene is changed. What there is to see and to bump into stays the same.
    /// A headset or a phone gets the same shapes in fewer triangles and rounder numbers as well: Phones.cs has the switches.
    /// </summary>
    public static class Slim
    {
        // 0.06 mm. It is all that is left of a number 1000 m from the middle anyway, which is where some rooms stand.
        private const float Grain = 1 << 14;
        // An eighth of a pixel of the largest texture.
        private const float UvGrain = 1 << 14;

        // The slimmer copy, and what it is a copy of.
        private static readonly Dictionary<Mesh, Mesh> Copies = new Dictionary<Mesh, Mesh>();

        // The rest is for headsets and phones. The mesh with fewer triangles, and the model's.
        private static readonly Dictionary<Mesh, Mesh> Fewer = new Dictionary<Mesh, Mesh>();
        // What scripts and particles hold stays as it is.
        private static HashSet<Mesh> Alone = new HashSet<Mesh>();
        // How far what is solid may move, in metres: where feet go, and elsewhere.
        private const float Walked = 0.005f, Bumped = 0.01f;
        // Fog is worked out at the corners.
        private const float Longest = 3;
        // A quarter of a millimetre, and never more than a two-thousandth of the thing itself.
        private const float Coarse = 1 << 12, Finest = 1 << 11;

        /// <summary>Before Unity joins the still parts into large meshes.</summary>
        public class Before : IProcessSceneWithReport
        {
            public int callbackOrder => -1000;
            public void OnProcessScene(Scene scene, BuildReport report)
            {
                Copies.Clear();
                Fewer.Clear();
                if (Phones.Here && (Phones.FewerTriangles || Phones.PlainMeshes)) Alone = Needs.Held(scene);
                Colliders(scene);
                if (Phones.Here && Phones.FewerTriangles) Triangles(scene);
                Parts(scene);
            }
        }

        /// <summary>And after.</summary>
        public class After : IProcessSceneWithReport
        {
            public int callbackOrder => 100000;
            public void OnProcessScene(Scene scene, BuildReport report)
            {
                var joined = new HashSet<Mesh>();
                foreach (var filter in All<MeshFilter>(scene))
                {
                    if (filter.sharedMesh == null) continue;
                    var r = filter.GetComponent<MeshRenderer>();
                    if (r != null && r.isPartOfStaticBatch) joined.Add(filter.sharedMesh);
                    // Not joined after all. The model's own is stored smaller than a copy.
                    else if (Copies.TryGetValue(filter.sharedMesh, out Mesh own)) filter.sharedMesh = own;
                }
                int packed = Phones.Here && Phones.PlainJoined ? Joined(scene, joined) : joined.Count(Pack);
                if (Phones.Here) Apart(scene);
                Copies.Clear();
                Fewer.Clear();
                Alone.Clear();
                if (joined.Count > 0) Debug.Log($"[Udurgh] packed {packed} of {joined.Count} joined meshes");
                if (Phones.Here) Phones.End();
            }
        }

        private static IEnumerable<T> All<T>(Scene scene) where T : Component =>
            scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<T>(true));

        /// <summary>What is solid needs corners and triangles, and nothing else.</summary>
        private static void Colliders(Scene scene)
        {
            var bare = new Dictionary<Mesh, Mesh>();
            foreach (var collider in All<MeshCollider>(scene))
            {
                Mesh from = collider.sharedMesh;
                if (from == null || from.GetTopology(0) != MeshTopology.Triangles) continue;
                if (!bare.TryGetValue(from, out Mesh to)) bare[from] = to = Bare(from);
                collider.sharedMesh = to;
            }
            if (Phones.Here && Phones.FewerSolid) Solid(scene);
        }

        /// <summary>Fewer triangles in what is solid. Open edges stay where they are, so that no gap comes between two floors.</summary>
        private static void Solid(Scene scene)
        {
            var users = All<MeshCollider>(scene).Where(c => c.sharedMesh != null && c.sharedMesh.name.EndsWith(" solid")).GroupBy(c => c.sharedMesh)
                // One that is convex is the hull of its corners, and fast as it is.
                .Where(g => g.All(c => !c.convex) && g.Key.triangles.Length > 36).ToArray();
            var jobs = users.Select(g =>
            {
                Mesh mesh = g.Key;
                Vector3[] p = mesh.vertices;
                int[] t = mesh.triangles;
                float scale = g.Max(c => Scale(c.transform));
                bool walked = g.Any(c =>
                {
                    Matrix4x4 to = c.transform.localToWorldMatrix;
                    float up = 0;
                    for (int i = 0; i < t.Length; i += 3)
                    {
                        Vector3 n = Vector3.Cross(to.MultiplyVector(p[t[i + 1]] - p[t[i]]), to.MultiplyVector(p[t[i + 2]] - p[t[i]])) / 2;
                        if (Mathf.Abs(n.y) > 0.6f * n.magnitude) up += Mathf.Abs(n.y);
                    }
                    return up > 0.25f;
                });
                return new Simplify.Job { at = System.Array.ConvertAll(p, v => v * scale), parts = new[] { t }, error = walked ? Walked : Bumped, care = new Simplify.Care() };
            }).ToArray();
            int[][][] less = Simplify.All(jobs);
            long before = 0, after = 0, wasPacked = 0, isPacked = 0;
            int was = 0, now = 0;
            for (int i = 0; i < users.Length; i++)
            {
                Mesh from = users[i].Key;
                var shape = Shape.Read(from);
                was += shape.Triangles;
                var w = shape.Weigh(Shape.As.Plain);
                before += w.memory; wasPacked += w.packed;
                shape.parts = less[i];
                shape.Tidy(Grains(users[i].Max(c => Scale(c.transform)), from.bounds));
                now += shape.Triangles;
                w = shape.Weigh(Shape.As.Plain);
                after += w.memory; isPacked += w.packed;
                var to = new Mesh { name = from.name };
                shape.Write(to);
                foreach (var c in users[i]) c.sharedMesh = to;
                Object.DestroyImmediate(from);
            }
            Phones.Tell("solid", users.Length, before, after, wasPacked, isPacked, $"{was} -> {now} triangles");
        }

        private static float Scale(Transform t) { Vector3 s = t.lossyScale; return Mathf.Max(Mathf.Abs(s.x), Mathf.Abs(s.y), Mathf.Abs(s.z), 1e-4f); }

        // Steps in one unit of the mesh, a power of two so that they are round in memory too.
        private static float Grains(float scale, Bounds size) =>
            Mathf.Pow(2, Mathf.Ceil(Mathf.Log(Mathf.Max(Coarse * scale, Finest / Mathf.Max(size.size.magnitude, 1e-4f)), 2)));

        // Every part that is drawn as a model's mesh, by its mesh.
        private static IEnumerable<IGrouping<Mesh, MeshRenderer>> Drawn(Scene scene) =>
            All<MeshRenderer>(scene).Where(r => !r.isPartOfStaticBatch && r.GetComponent<MeshFilter>() != null && r.GetComponent<MeshFilter>().sharedMesh != null
                    && r.GetComponent<MeshFilter>().sharedMesh.subMeshCount > 0)
                .GroupBy(r => r.GetComponent<MeshFilter>().sharedMesh)
                .Where(g => g.Key.hideFlags == HideFlags.None && !Alone.Contains(g.Key) && !AssetDatabase.GetAssetPath(g.Key).StartsWith("Library/"));

        // For each material of the mesh, what all who draw it need between them.
        private static Reads[] Read(IGrouping<Mesh, MeshRenderer> users)
        {
            var reads = new Reads[users.Key.subMeshCount];
            foreach (var r in users)
            {
                Material[] wears = r.sharedMaterials;
                bool light = Needs.Lightmapped(r);
                // More materials than the mesh has parts draw the last again.
                for (int i = 0; i < wears.Length; i++) reads[Mathf.Min(i, reads.Length - 1)] |= Needs.Of(wears[i], light);
            }
            return reads;
        }

        /// <summary>Fewer triangles for everything that is drawn, before the still parts are joined.</summary>
        private static void Triangles(Scene scene)
        {
            var eyes = new Eyes(scene);
            var from = new List<IGrouping<Mesh, MeshRenderer>>();
            var jobs = new List<Simplify.Job>();
            foreach (var users in Drawn(scene))
            {
                Reads[] reads = Read(users);
                Reads any = reads.Aggregate(Reads.Nothing, (a, b) => a | b);
                if (users.Key.vertexCount < 24 || (any & (Reads.Whole | Reads.Corners)) != 0) continue;
                var shape = Shape.Read(users.Key);
                if (shape == null) continue;
                shape.Keep(reads);
                float scale = users.Max(r => Scale(r.transform));
                var care = new Simplify.Care { normals = shape.normals, uv = shape.uv, light = shape.light, colours = shape.colours, longest = Longest };
                // What is laid by world position takes the side a corner faces, and a triangle between two sides is smeared.
                var laid = users.FirstOrDefault(r => r.sharedMaterials.Any(Needs.WorldUv));
                if (laid != null && shape.normals != null)
                {
                    care.uv = shape.uv ?? new Vector2[shape.at.Length];
                    Material[] wears = laid.sharedMaterials;
                    Matrix4x4 to = laid.transform.localToWorldMatrix, turned = to.inverse.transpose;
                    for (int part = 0; part < shape.parts.Length && part < wears.Length; part++)
                    {
                        if (!Needs.WorldUv(wears[part]) || (reads[part] & Reads.Uv) != 0) continue;
                        foreach (int i in shape.parts[part])
                        {
                            Vector3 w = to.MultiplyVector(shape.at[i]), n = turned.MultiplyVector(shape.normals[i]);
                            float x = Mathf.Abs(n.x), y = Mathf.Abs(n.y), z = Mathf.Abs(n.z);
                            care.uv[i] = y > Mathf.Max(x, z) ? new Vector2(w.x, w.z) : x > z ? new Vector2(w.z, w.y) : new Vector2(w.x, w.y);
                        }
                    }
                }
                from.Add(users);
                jobs.Add(new Simplify.Job { at = System.Array.ConvertAll(shape.at, v => v * scale), parts = shape.parts, error = users.Min(eyes.May), care = care });
            }
            int[][][] less = Simplify.All(jobs.ToArray());
            int was = 0, now = 0, many = 0;
            long before = 0, after = 0;
            for (int i = 0; i < less.Length; i++)
            {
                Mesh own = from[i].Key;
                int had = jobs[i].parts.Sum(p => p.Length), has = less[i].Sum(p => p.Length);
                was += had / 3;
                if (has > had * 0.95f) { now += had / 3; continue; }
                now += has / 3;
                many++;
                before += (long)own.vertexCount * own.GetVertexBufferStride(0) + had * 2;
                Mesh to = Simplify.Take(own, less[i]);
                after += (long)to.vertexCount * own.GetVertexBufferStride(0) + has * 2;
                Fewer[to] = own;
                foreach (var r in from[i]) r.GetComponent<MeshFilter>().sharedMesh = to;
            }
            Phones.Tell("triangles", many, before, after, 0, 0, $"{was} -> {now}; what they save in a download is in the next two");
        }

        /// <summary>What Unity joined, each material's part with only what that reads.</summary>
        private static int Joined(Scene scene, HashSet<Mesh> joined)
        {
            var reads = joined.ToDictionary(m => m, m => new Reads[m.subMeshCount]);
            var owned = new HashSet<(Mesh, int)>();
            foreach (var r in All<MeshRenderer>(scene))
            {
                if (!r.isPartOfStaticBatch) continue;
                var filter = r.GetComponent<MeshFilter>();
                if (filter == null || filter.sharedMesh == null || !reads.TryGetValue(filter.sharedMesh, out Reads[] own)) continue;
                Material[] wears = r.sharedMaterials;
                bool light = Needs.Lightmapped(r);
                for (int i = 0; i < wears.Length; i++)
                {
                    int part = Mathf.Min(r.subMeshStartIndex + i, own.Length - 1);
                    own[part] |= Needs.Of(wears[i], light);
                    owned.Add((filter.sharedMesh, part));
                }
            }
            long before = 0, after = 0, wasPacked = 0, isPacked = 0;
            int packed = 0;
            foreach (Mesh mesh in joined)
            {
                // A part that no renderer owned up to keeps everything.
                for (int i = 0; i < reads[mesh].Length; i++) if (!owned.Contains((mesh, i))) reads[mesh][i] = Reads.All;
                Shape shape = reads[mesh].Any(r => (r & Reads.Whole) != 0) ? null : Shape.Read(mesh);
                if (shape == null) { if (Pack(mesh)) packed++; continue; }
                var w = shape.Weigh(Shape.As.Joined);
                before += w.memory; wasPacked += w.packed;
                shape.Keep(reads[mesh]);
                shape.Tidy(Coarse);
                w = shape.Weigh(Shape.As.Plain);
                after += w.memory; isPacked += w.packed;
                shape.Write(mesh);
                packed++;
            }
            Phones.Tell("meshes Unity joined", packed, before, after, wasPacked, isPacked);
            return packed;
        }

        /// <summary>What was not joined.</summary>
        private static void Apart(Scene scene)
        {
            long before = 0, after = 0, wasPacked = 0, isPacked = 0;
            int many = 0;
            foreach (var users in Drawn(scene).ToArray())
            {
                Mesh now = users.Key;
                bool ours = Fewer.TryGetValue(now, out Mesh own);
                if (!ours) own = now;
                Reads[] reads = Read(users);
                Shape shape = !Phones.PlainMeshes || reads.Any(r => (r & Reads.Whole) != 0) ? null : Shape.Read(now);
                if (shape == null)
                {
                    // Written out in full it would be larger than the model's.
                    if (ours) foreach (var r in users) r.GetComponent<MeshFilter>().sharedMesh = own;
                    continue;
                }
                var w = (ours ? Shape.Read(own) : shape).Weigh(Shape.As.Model);
                before += w.memory; wasPacked += w.packed;
                shape.Keep(reads);
                shape.Tidy(Grains(users.Max(r => Scale(r.transform)), now.bounds));
                w = shape.Weigh(Shape.As.Plain);
                after += w.memory; isPacked += w.packed;
                many++;
                var to = new Mesh { name = own.name };
                shape.Write(to);
                to.bounds = own.bounds;
                if (!own.isReadable) Unreadable(to);
                foreach (var r in users) r.GetComponent<MeshFilter>().sharedMesh = to;
            }
            if (many > 0) Phones.Tell("meshes that stand alone", many, before, after, wasPacked, isPacked);
        }

        // Or the world would keep each of them twice, once for scripts to read.
        private static void Unreadable(Mesh mesh)
        {
            var all = new SerializedObject(mesh);
            all.FindProperty("m_IsReadable").boolValue = false;
            all.ApplyModifiedPropertiesWithoutUndo();
        }

        private static Mesh Bare(Mesh from)
        {
            Vector3[] at = from.vertices;
            var corners = new List<Vector3>();
            var known = new Dictionary<Vector3, int>();
            var now = new int[at.Length];
            for (int i = 0; i < at.Length; i++)
            {
                Vector3 p = Round(at[i]);
                if (!known.TryGetValue(p, out now[i]))
                {
                    known[p] = now[i] = corners.Count;
                    corners.Add(p);
                }
            }
            var triangles = new List<int>();
            int[] old = from.triangles;
            for (int i = 0; i < old.Length; i += 3)
            {
                int a = now[old[i]], b = now[old[i + 1]], c = now[old[i + 2]];
                if (a == b || b == c || c == a) continue;
                triangles.Add(a);
                triangles.Add(b);
                triangles.Add(c);
            }
            if (triangles.Count == 0) return from;
            var to = new Mesh { name = from.name + " solid", indexFormat = corners.Count > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
            to.SetVertices(corners);
            to.SetTriangles(triangles, 0);
            to.RecalculateBounds();
            return to;
        }

        /// <summary>Tangents are for normal maps, and a second set of coordinates for the lightmap. Most parts have neither.</summary>
        private static void Parts(Scene scene)
        {
            var made = new Dictionary<(Mesh, bool, bool), Mesh>();
            foreach (var r in All<MeshRenderer>(scene))
            {
                if (!GameObjectUtility.AreStaticEditorFlagsSet(r.gameObject, StaticEditorFlags.BatchingStatic)) continue;
                var filter = r.GetComponent<MeshFilter>();
                if (filter == null || filter.sharedMesh == null) continue;
                Mesh own = filter.sharedMesh;
                Material[] wears = r.sharedMaterials;
                if (wears.Length == 0 || wears.Any(m => m == null || m.shader.name != "Udurgh/Surface")) continue;
                bool tangents = wears.Any(m => m.IsKeywordEnabled("_RELIEF") && !m.IsKeywordEnabled("_WORLD_UV"));
                bool lightmap = r.lightmapIndex >= 0 && r.lightmapIndex < LightmapSettings.lightmaps.Length;
                bool drops = !tangents && own.HasVertexAttribute(VertexAttribute.Tangent) || !lightmap && own.HasVertexAttribute(VertexAttribute.TexCoord1);
                if (!drops) continue;
                if (!made.TryGetValue((own, tangents, lightmap), out Mesh slim))
                {
                    slim = Object.Instantiate(own);
                    slim.name = own.name;
                    // Blank and not gone: Unity joins only what has the same kinds of data, and blanks take no room in a download.
                    if (!tangents && own.HasVertexAttribute(VertexAttribute.Tangent)) slim.tangents = Enumerable.Repeat(new Vector4(1, 0, 0, 1), own.vertexCount).ToArray();
                    if (!lightmap && own.HasVertexAttribute(VertexAttribute.TexCoord1)) slim.uv2 = new Vector2[own.vertexCount];
                    made[(own, tangents, lightmap)] = slim;
                    Copies[slim] = own;
                }
                filter.sharedMesh = slim;
            }
        }

        private static float Round(float x, float grain) => Mathf.Round(x * grain) / grain;
        private static Vector3 Round(Vector3 p) => new Vector3(Round(p.x, Grain), Round(p.y, Grain), Round(p.z, Grain));
        private static Vector2 Round(Vector2 p) => new Vector2(Round(p.x, UvGrain), Round(p.y, UvGrain));

        private struct Four
        {
            public short x, y, z, w;
            // Twelve bits and a sign: a direction to a sixtieth of a degree. The rest would be noise, and noise does not compress.
            private static short Short(float v) => (short)Mathf.Clamp(Mathf.RoundToInt(v * 4095) * 8, -32767, 32767);
            public Four(Vector3 v, float w) { x = Short(v.x); y = Short(v.y); z = Short(v.z); this.w = (short)(w < 0 ? -32767 : 32767); }
        }

        private struct Two
        {
            public ushort x, y;
            public Two(Vector2 v) { x = (ushort)Mathf.RoundToInt(v.x * 65535); y = (ushort)Mathf.RoundToInt(v.y * 65535); }
        }

        /// <summary>Unity writes the joined meshes out in full. The same in fewer bytes, and with no digits nobody could see.</summary>
        private static bool Pack(Mesh mesh)
        {
            // Only what is understood here: anything else stays as it is.
            foreach (var a in mesh.GetVertexAttributes())
            {
                bool known = a.attribute == VertexAttribute.Position || a.attribute == VertexAttribute.Normal || a.attribute == VertexAttribute.Tangent
                    || a.attribute == VertexAttribute.Color
                    || (a.attribute == VertexAttribute.TexCoord0 || a.attribute == VertexAttribute.TexCoord1) && a.dimension == 2;
                if (!known) return false;
            }
            if (!mesh.HasVertexAttribute(VertexAttribute.Normal) || !mesh.HasVertexAttribute(VertexAttribute.TexCoord0)) return false;
            Vector3[] at = mesh.vertices, normals = mesh.normals;
            Vector4[] tangents = mesh.tangents;
            bool bytes = mesh.HasVertexAttribute(VertexAttribute.Color) && mesh.GetVertexAttributeFormat(VertexAttribute.Color) == VertexAttributeFormat.UNorm8;
            Color32[] colours = mesh.colors32;
            Color[] fine = mesh.colors;
            Vector2[] uv = mesh.uv, light = mesh.uv2;
            int n = at.Length;
            if (n == 0 || normals.Length != n || uv.Length != n) return false;
            bool lit = light.Length == n, inside = lit && light.All(v => v.x >= 0 && v.y >= 0 && v.x <= 1 && v.y <= 1);

            var layout = new List<VertexAttributeDescriptor>
            {
                new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3, 0),
                new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.SNorm16, 4, 1),
            };
            // Unity wants them in this order, and there are four streams.
            if (tangents.Length == n) layout.Add(new VertexAttributeDescriptor(VertexAttribute.Tangent, VertexAttributeFormat.SNorm16, 4, 1));
            if (colours.Length == n) layout.Add(new VertexAttributeDescriptor(VertexAttribute.Color, bytes ? VertexAttributeFormat.UNorm8 : VertexAttributeFormat.Float32, 4, 2));
            int next = colours.Length == n ? 3 : 2;
            layout.Add(new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 2, next));
            if (lit) layout.Add(new VertexAttributeDescriptor(VertexAttribute.TexCoord1, inside ? VertexAttributeFormat.UNorm16 : VertexAttributeFormat.Float32, 2, next));

            Bounds bounds = mesh.bounds;
            // In two steps: it cannot turn the old numbers into the new, and says so, though all of them are written below.
            mesh.SetVertexBufferParams(n, layout[0]);
            mesh.SetVertexBufferParams(n, layout.ToArray());
            Put(mesh, at.Select(Round).ToArray(), 0);
            var ways = normals.Select(v => new Four(v, 1)).ToArray();
            if (tangents.Length == n) Put(mesh, ways.Zip(tangents, (a, t) => (a, new Four(t, t.w))).ToArray(), 1);
            else Put(mesh, ways, 1);
            if (colours.Length == n && bytes) Put(mesh, colours, 2);
            else if (colours.Length == n) Put(mesh, fine, 2);
            if (inside) Put(mesh, uv.Zip(light, (a, b) => (Round(a), new Two(b))).ToArray(), next);
            else if (lit) Put(mesh, uv.Zip(light, (a, b) => (Round(a), b)).ToArray(), next);
            else Put(mesh, uv.Select(Round).ToArray(), next);
            mesh.bounds = bounds;
            return true;
        }

        private static void Put<T>(Mesh mesh, T[] data, int stream) where T : struct
        {
            using (var all = new NativeArray<T>(data, Allocator.Temp)) mesh.SetVertexBufferData(all, 0, 0, data.Length, stream, MeshUpdateFlags.DontRecalculateBounds);
        }
    }
}
