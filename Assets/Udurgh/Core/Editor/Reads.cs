using System;
using System.Collections.Generic;
using UdonSharp;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;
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
            ["Udurgh/Water"] = m => Reads.Normal | (m.GetFloat("_Thin") > 0 ? Reads.Colour : 0),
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
            ["Udurgh/Wormhole"] = m => Reads.All | Reads.Whole,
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

        /// <summary>Meshes and materials that something besides a renderer or a collider holds: a copy would be in the download
        /// twice, and a script would change the one that nobody sees.</summary>
        public static HashSet<UnityEngine.Object> Held(Scene scene)
        {
            var held = new HashSet<UnityEngine.Object>();
            void Take(UnityEngine.Object o)
            {
                if (o is Mesh || o is Material) held.Add(o);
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
}
