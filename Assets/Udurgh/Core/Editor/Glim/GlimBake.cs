using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using Glim;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace Udurgh.Editor
{
    /// <summary>
    /// The open scene's light from Glim (https://github.com/z3y/glim), which works on the graphics card, instead of from
    /// Unity's lightmapper. This folder is only compiled where Glim is installed. See docs/BAKING.md.
    /// </summary>
    public static class GlimBake
    {
        private class Lent
        {
            public MeshRenderer Part;
            public GlimLightmapGroupSelector Mark;
        }

        public static string Report { get; private set; } = "";

        /// <summary>Starts it, and calls back when it is over.</summary>
        /// <param name="wide">Of the one lightmap, in texels.</param>
        public static void Start(bool final, int wide, Action<bool> then)
        {
            Scene scene = SceneManager.GetActiveScene();
            string folder = Path.GetDirectoryName(scene.path).Replace('\\', '/') + "/" + scene.name;
            if (!AssetDatabase.IsValidFolder(folder)) AssetDatabase.CreateFolder(Path.GetDirectoryName(scene.path), scene.name);
            GlimLightmapGroup Group(string name, int size, bool discard)
            {
                string path = $"{folder}/{name}.asset";
                var group = AssetDatabase.LoadAssetAtPath<GlimLightmapGroup>(path);
                if (group == null) AssetDatabase.CreateAsset(group = ScriptableObject.CreateInstance<GlimLightmapGroup>(), path);
                group.resolution = (Glim.Resolution)size;
                group.packingType = discard ? UVPackingType.ScaleOffset : UVPackingType.SplitCharts;
                group.scaleExponent = 1; // as many texels to a metre everywhere, but for what a room asks
                group.packingIterations = 20;
                group.denoise = true;
                group.discard = discard;
                EditorUtility.SetDirty(group);
                return group;
            }

            // What the last bake left, which nothing points at once this one is over.
            foreach (string old in Directory.GetFiles(folder).Where(f => Path.GetExtension(f) != ".meta" && (Path.GetFileName(f).StartsWith("LV_") || Path.GetFileName(f).StartsWith("Lightmap-"))).ToArray())
                AssetDatabase.DeleteAsset(old.Replace('\\', '/'));

            var baker = new GameObject("Glim Lightmapper") { tag = "EditorOnly" }.AddComponent<GlimLightmapper>();
            baker.group = Group("glim", wide, false);
            baker.lightmapMode = LightmapMode.DominantDirection;
            baker.directLightSamples = final ? 64u : 24u;
            baker.directEmissionSamples = final ? 512u : 128u;
            baker.indirectSamples = final ? 512u : 128u;
            baker.bounces = 3;
            baker.lightProbeSamples = final ? 1024u : 256u;
            baker.ambientOcclusion = 1;
            baker.ambientOcclusionRange = 0.6f;
            baker.bakeReflectionProbes = true;

            // Unity's lights each say how much of theirs bounces. Here all have to agree, so the most common one it is.
            Light[] lights = Object.FindObjectsOfType<Light>().Where(l => l.lightmapBakeType != LightmapBakeType.Realtime).ToArray();
            baker.indirectMultiplier = lights.Length == 0 ? 1 : lights.GroupBy(l => l.bounceIntensity).OrderByDescending(g => g.Count()).First().Key;

            // What takes its light from the air shades nothing in Glim. So it is lent a lightmap, which is thrown away.
            var lent = new List<Lent>();
            GlimLightmapGroup shade = Group("glim shade", 1024, true);
            foreach (var part in Object.FindObjectsOfType<MeshRenderer>())
            {
                if (part.receiveGI != ReceiveGI.LightProbes || part.shadowCastingMode == UnityEngine.Rendering.ShadowCastingMode.Off) continue;
                if (!GameObjectUtility.AreStaticEditorFlagsSet(part.gameObject, StaticEditorFlags.ContributeGI) || part.scaleInLightmap <= 0) continue;
                // The mark goes for everything below it too.
                if (part.GetComponentsInChildren<MeshRenderer>().Any(r => r != part && r.receiveGI == ReceiveGI.Lightmaps)) continue;
                part.receiveGI = ReceiveGI.Lightmaps;
                var mark = part.gameObject.AddComponent<GlimLightmapGroupSelector>();
                mark.group = shade;
                lent.Add(new Lent { Part = part, Mark = mark });
            }

            // Our shader says that it is opaque, and only a keyword of the material's says that it has holes in it.
            Material[] leaves = Object.FindObjectsOfType<MeshRenderer>().SelectMany(r => r.sharedMaterials).Where(m => m != null && m.IsKeywordEnabled("_CUTOUT")).Distinct().ToArray();
            foreach (Material leaf in leaves) leaf.SetOverrideTag("RenderType", "TransparentCutout");

            void Back()
            {
                foreach (Material leaf in leaves) leaf.SetOverrideTag("RenderType", "");
                foreach (Lent one in lent)
                {
                    if (one.Part != null) one.Part.receiveGI = ReceiveGI.LightProbes;
                    if (one.Mark != null) Object.DestroyImmediate(one.Mark);
                }
                if (baker != null) Object.DestroyImmediate(baker.gameObject);
            }

            // Or it asks whether to, and waits for somebody to answer.
            EditorSceneManager.SaveScene(scene);
            double began = EditorApplication.timeSinceStartup;
            Debug.Log($"[Udurgh] Glim: {lights.Length} lights bounce {baker.indirectMultiplier}, {lent.Count} parts only shade, {leaves.Length} materials with holes");
            try
            {
                Bake.Start(baker, Config(baker));
            }
            catch
            {
                Back();
                throw;
            }
            void Wait()
            {
                Report = $"{Bake.BakeProgress:0.00} {Bake.BakeMessage}";
                if (Bake.IsBaking) return;
                EditorApplication.update -= Wait;
                Back();
                FillEmpty();
                bool done = LightmapSettings.lightmaps.Length > 0 && LightmapSettings.lightmaps.Any(m => m.lightmapColor != null && AssetDatabase.GetAssetPath(m.lightmapColor).EndsWith("_Diffuse.exr"));
                Report = $"over {done} {EditorApplication.timeSinceStartup - began:0} s";
                Debug.Log("[Udurgh] Glim: " + Report);
                EditorSceneManager.MarkSceneDirty(scene);
                then?.Invoke(done);
            }
            EditorApplication.update += Wait;
        }

        /// <summary>
        /// The lightmap that was thrown away leaves an empty place, and it is the first. Unity asks the first how bright its lightmaps
        /// are meant, for all of them. To a phone that matters: it gets them at a fifth, and without an answer leaves them so.
        /// Nothing is drawn with that place, so it can point at the real one.
        /// </summary>
        public static string FillEmpty()
        {
            LightingDataAsset kept = Lightmapping.lightingDataAsset;
            if (kept == null) return "no light";
            using (var data = new SerializedObject(kept))
            {
                // Its fields only show the way the debug inspector looks at it.
                typeof(SerializedObject).GetProperty("inspectorMode", BindingFlags.NonPublic | BindingFlags.Instance).SetValue(data, InspectorMode.DebugInternal);
                SerializedProperty maps = data.FindProperty("m_Lightmaps");
                if (maps == null) throw new Exception("the baked light has no list of lightmaps");
                int from = -1, filled = 0;
                for (int i = 0; i < maps.arraySize && from < 0; i++)
                    if (maps.GetArrayElementAtIndex(i).FindPropertyRelative("m_Lightmap").objectReferenceValue != null) from = i;
                for (int i = 0; i < maps.arraySize && from >= 0; i++)
                    foreach (string field in new[] { "m_Lightmap", "m_DirLightmap" })
                    {
                        SerializedProperty to = maps.GetArrayElementAtIndex(i).FindPropertyRelative(field);
                        if (to.objectReferenceValue != null) continue;
                        to.objectReferenceValue = maps.GetArrayElementAtIndex(from).FindPropertyRelative(field).objectReferenceValue;
                        filled++;
                    }
                if (filled == 0) return "nothing empty";
                data.ApplyModifiedPropertiesWithoutUndo();
                EditorUtility.SetDirty(kept);
            }
            AssetDatabase.SaveAssetIfDirty(kept);
            LightmapData[] now = LightmapSettings.lightmaps;
            LightmapData full = now.FirstOrDefault(m => m.lightmapColor != null);
            LightmapSettings.lightmaps = now.Select(m => m.lightmapColor != null ? m : full).ToArray();
            return "filled";
        }

        // What its Bake button does.
        private static Bindings.GlimConfig Config(GlimLightmapper b)
        {
            return new Bindings.GlimConfig(Bindings.CoordinateSystem.Unity, b.directLightSamples, b.directEmissionSamples, b.indirectSamples, b.bounces,
                false, b.hardwareRayTracing, 0, default, Vector3.zero, Vector3.zero, b.lightProbeSamples, b.lightFalloff, b.lightTree, b.lightmapMode, b.monoSHDecode,
                SkyboxCapture.AmbientIntensity, b.indirectMultiplier, 0, b.emissiveMultiplier, b.ambientOcclusion, b.ambientOcclusionRange,
                b.coverageMaxSamples, b.coverageMinThreshold, b.antiAliasing, b.leakDetection, false, b.coherentRays);
        }
    }
}
