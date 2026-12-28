using System;
using System.Collections.Generic;
using System.Linq;
using UdonSharp;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;
using VRC.SDKBase;
using VRC.Udon;

namespace Udurgh.Editor
{
    /// <summary>What of a mesh, besides where its corners are, somebody reads.</summary>
    [Flags]
    public enum Reads
    {
        Nothing = 0, Normal = 1, Tangent = 2, Colour = 4, Uv = 8, Light = 16,
        All = Normal | Tangent | Colour | Uv | Light,
        /// <summary>The mesh stays exactly as it is.</summary>
        Whole = 32,
        /// <summary>Corners may not go: nobody here knows what the shader does with them.</summary>
        Corners = 64,
    }

    /// <summary>
    /// The one place that says what a build may leave out of a mesh. A shader that starts to read something more has to
    /// say so here; one that is not in the list keeps everything it has.
    /// </summary>
    public static class Needs
    {
        private static readonly Dictionary<string, Func<Material, Reads>> Shaders = new Dictionary<string, Func<Material, Reads>>
        {
            ["Udurgh/Surface"] = m => Reads.Normal | Reads.Colour | Reads.Light
                | (m.IsKeywordEnabled("_RELIEF") && !WorldUv(m) ? Reads.Tangent : 0)
                // Laid by world position it reads none, but its shadow is cut out by them.
                | (m.IsKeywordEnabled("_CUTOUT") || !WorldUv(m) && (Has(m, "_MainTex") || Has(m, "_EmissionMap") || m.IsKeywordEnabled("_RELIEF") && Has(m, "_BumpMap")) ? Reads.Uv : 0),
            ["Udurgh/Painting"] = m => Reads.Normal | Reads.Uv | Reads.Light,
            ["Udurgh/Glass"] = m => Reads.Normal | Reads.Uv,
            ["Udurgh/Beam"] = m => Reads.Normal | Reads.Uv,
            ["Udurgh/RainGlass"] = m => Reads.Normal | Reads.Tangent,
            ["Udurgh/Water"] = m => Reads.Normal,
            ["Udurgh/Sky"] = m => Reads.Nothing,
            ["Udurgh/Screen"] = m => Reads.Uv,
            ["Udurgh/Arcade"] = m => Reads.Uv,
            ["Udurgh/Static"] = m => Reads.Uv,
            ["Udurgh/Fogged"] = m => Reads.Uv,
            // The second place on the texture is half of a complex number.
            ["Udurgh/Cabbage"] = m => Reads.All | Reads.Whole,
            // Twenty corners each, and people walk through them.
            ["Udurgh/Doorway"] = m => Reads.All | Reads.Whole,
            ["Udurgh/Portal"] = m => Reads.All | Reads.Whole,
            ["Udurgh/Shroud"] = m => Reads.All | Reads.Whole,
            ["Udurgh/Flame"] = m => Reads.All | Reads.Whole,
            ["Udurgh/Bits"] = m => Reads.All | Reads.Whole,
        };

        private static bool Has(Material m, string texture) => m.HasProperty(texture) && m.GetTexture(texture) != null;

        public static bool WorldUv(Material m) => m != null && m.shader.name == "Udurgh/Surface" && m.IsKeywordEnabled("_WORLD_UV");

        public static Reads Of(Material m, bool lightmap)
        {
            if (m == null || m.shader == null) return Reads.All | Reads.Corners;
            if (!Shaders.TryGetValue(m.shader.name, out var ask)) return Reads.All | Reads.Corners;
            Reads all = ask(m);
            return lightmap || (all & Reads.Whole) != 0 ? all : all & ~Reads.Light;
        }

        public static bool Lightmapped(Renderer r) => r.lightmapIndex >= 0 && r.lightmapIndex < LightmapSettings.lightmaps.Length;

        /// <summary>Meshes that something besides a renderer or a collider holds: they would be in the download twice.</summary>
        public static HashSet<Mesh> Held(Scene scene)
        {
            var held = new HashSet<Mesh>();
            void Take(UnityEngine.Object o)
            {
                if (o is Mesh mesh) held.Add(mesh);
                else if (o is MeshFilter filter && filter != null && filter.sharedMesh != null) held.Add(filter.sharedMesh);
            }
            foreach (GameObject root in scene.GetRootGameObjects())
            {
                // Scripts, as they are written and as the world runs them.
                foreach (var script in root.GetComponentsInChildren<MonoBehaviour>(true))
                {
                    if (!(script is UdonSharpBehaviour) && !(script is UdonBehaviour)) continue;
                    var p = new SerializedObject(script).GetIterator();
                    for (bool into = true; p.Next(into); into = false)
                    {
                        if (p.propertyType == SerializedPropertyType.ObjectReference) Take(p.objectReferenceValue);
                        else if (p.isArray && p.arrayElementType.StartsWith("PPtr"))
                            for (int i = 0; i < p.arraySize; i++) Take(p.GetArrayElementAtIndex(i).objectReferenceValue);
                    }
                }
                foreach (var particles in root.GetComponentsInChildren<ParticleSystem>(true))
                {
                    Take(particles.shape.mesh);
                    if (particles.shape.meshRenderer != null) Take(particles.shape.meshRenderer.GetComponent<MeshFilter>());
                    if (particles.shape.skinnedMeshRenderer != null) Take(particles.shape.skinnedMeshRenderer.sharedMesh);
                    var r = particles.GetComponent<ParticleSystemRenderer>();
                    if (r == null) continue;
                    var drawn = new Mesh[r.meshCount];
                    r.GetMeshes(drawn);
                    foreach (Mesh mesh in drawn) Take(mesh);
                }
                foreach (var skin in root.GetComponentsInChildren<SkinnedMeshRenderer>(true)) Take(skin.sharedMesh);
            }
            return held;
        }
    }

    /// <summary>How far from a thing the nearest eyes can be, so that what is far off may lose more of its shape.</summary>
    public class Eyes
    {
        // How far a surface may move, in metres. In the hand, near, and at most. A thousandth of the distance is what a
        // headset shows as one point; this is two thirds of that.
        private const float InHand = 0.0005f, Near = 0.001f, Far = 0.005f, PerMetre = 1 / 1500f;

        private readonly Vector3[] _feet;

        /// <summary>Feet can be on anything solid that faces up, reachable or not.</summary>
        public Eyes(Scene scene)
        {
            var feet = new HashSet<Vector3Int>();
            void Stand(Vector3 p) => feet.Add(Vector3Int.RoundToInt(p));
            void Ground(Vector3 a, Vector3 b, Vector3 c)
            {
                Vector3 n = Vector3.Cross(b - a, c - a);
                if (n.y <= 0.6f * n.magnitude) return;
                int steps = Mathf.Clamp(Mathf.CeilToInt(Mathf.Max((b - a).magnitude, (c - a).magnitude, (c - b).magnitude)), 1, 200);
                for (int i = 0; i <= steps; i++)
                    for (int j = 0; i + j <= steps; j++) Stand(a + (b - a) * i / steps + (c - a) * j / steps);
            }
            foreach (var collider in scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<Collider>(true)))
            {
                if (collider.isTrigger) continue;
                Matrix4x4 to = collider.transform.localToWorldMatrix;
                if (collider is MeshCollider solid && solid.sharedMesh != null)
                {
                    Vector3[] p = solid.sharedMesh.vertices.Select(v => to.MultiplyPoint3x4(v)).ToArray();
                    int[] t = solid.sharedMesh.triangles;
                    bool mirrored = to.determinant < 0;
                    for (int i = 0; i < t.Length; i += 3) Ground(p[t[i]], p[t[i + (mirrored ? 2 : 1)]], p[t[i + (mirrored ? 1 : 2)]]);
                }
                else if (collider is BoxCollider box)
                {
                    // Whichever side is up.
                    for (int side = 0; side < 6; side++)
                    {
                        int x = side / 2, y = (x + 1) % 3, z = (x + 2) % 3;
                        Vector3 At(float u, float v) { var e = Vector3.zero; e[x] = side % 2 * 2 - 1; e[y] = u; e[z] = v; return to.MultiplyPoint3x4(box.center + Vector3.Scale(box.size, e) / 2); }
                        Vector3 a = At(-1, -1), b = At(1, -1), c = At(1, 1), d = At(-1, 1);
                        if (Vector3.Dot(Vector3.Cross(b - a, c - a), a - to.MultiplyPoint3x4(box.center)) < 0) (b, d) = (d, b);
                        Ground(a, b, c);
                        Ground(a, c, d);
                    }
                }
            }
            _feet = feet.Select(f => (Vector3)f).ToArray();
        }

        public float May(Renderer r)
        {
            if (r.GetComponentInParent<VRC_Pickup>(true) != null) return InHand;
            Bounds b = r.bounds;
            // Heads are up to 2 m over feet.
            Vector3 low = b.min - new Vector3(0, 2, 0), high = b.max;
            const float near = Near / PerMetre;
            float least = float.MaxValue;
            foreach (Vector3 f in _feet)
            {
                float x = f.x < low.x ? low.x - f.x : f.x > high.x ? f.x - high.x : 0;
                float y = f.y < low.y ? low.y - f.y : f.y > high.y ? f.y - high.y : 0;
                float z = f.z < low.z ? low.z - f.z : f.z > high.z ? f.z - high.z : 0;
                float d = x * x + y * y + z * z;
                if (d >= least) continue;
                least = d;
                if (least <= near * near) return Near;
            }
            return Mathf.Clamp(Mathf.Sqrt(least) * PerMetre, Near, Far);
        }
    }
}
