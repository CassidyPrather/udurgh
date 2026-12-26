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
    /// </summary>
    public static class Slim
    {
        // 0.06 mm. It is all that is left of a number 1000 m from the middle anyway, which is where some rooms stand.
        private const float Grain = 1 << 14;
        // An eighth of a pixel of the largest texture.
        private const float UvGrain = 1 << 14;

        // The slimmer copy, and what it is a copy of.
        private static readonly Dictionary<Mesh, Mesh> Copies = new Dictionary<Mesh, Mesh>();

        /// <summary>Before Unity joins the still parts into large meshes.</summary>
        public class Before : IProcessSceneWithReport
        {
            public int callbackOrder => -1000;
            public void OnProcessScene(Scene scene, BuildReport report)
            {
                Copies.Clear();
                Colliders(scene);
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
                int packed = joined.Count(Pack);
                Copies.Clear();
                if (joined.Count > 0) Debug.Log($"[Udurgh] packed {packed} of {joined.Count} joined meshes");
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
