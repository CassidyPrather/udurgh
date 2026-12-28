using System;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Udurgh.Editor
{
    /// <summary>A statue for the midnight drop, where this copy of the project has one. It is made from things that may
    /// not be published, so it lives in a folder git ignores and only the scene, which git ignores too, points at it.
    /// The prefab keeps the placeholder ball, and so does every copy without the statue.</summary>
    public static partial class CommonsNewYear
    {
        private const string StatueFolder = "Assets/_CeriStatue";
        private const string StatueModel = StatueFolder + "/CeriStatue.fbx";
        private const string StatuePrefab = StatueFolder + "/CeriStatue.prefab";
        private const string StatueMenu = "Udurgh/Advanced/Put the statue on the New Year drop";
        /// <summary>The model's own middle is on the pole, at its lowest point: that goes where the ball's underside was.</summary>
        private static readonly Vector3 StatueAt = new Vector3(0, -BallRadius, 0);
        /// <summary>Towards where people arrive.</summary>
        private const float StatueFaces = 270;
        private const float StatueScale = 1.35f;
        /// <summary>How much of the view's height the statue fills when the lighter model takes over: about 12 m away.</summary>
        private const float StatueNear = .13f;
        /// <summary>Thin things that are seen from behind too, unless the manifest says otherwise.</summary>
        private static readonly string[] TwoSided = { "hair", "wing", "suit", "other", "glasses" };

        /// <summary>Makes the materials and the prefab from the model, the pictures and manifest.json in the statue's folder.</summary>
        public static void BuildStatue()
        {
            if (AssetDatabase.LoadAssetAtPath<GameObject>(StatueModel) == null) throw new FileNotFoundException("There is no statue at " + StatueModel);
            var manifest = JObject.Parse(File.ReadAllText(StatueFolder + "/manifest.json"));
            var slots = (manifest["slots"] as JObject ?? manifest).Properties().Where(slot => slot.Value is JObject).ToArray();

            var importer = (ModelImporter)AssetImporter.GetAtPath(StatueModel);
            importer.animationType = ModelImporterAnimationType.None;
            importer.importAnimation = false;
            importer.importBlendShapes = false;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importVisibility = false;
            importer.importNormals = ModelImporterNormals.Import;
            importer.importTangents = ModelImporterTangents.CalculateMikk;
            importer.generateSecondaryUV = false;
            importer.addCollider = false;
            importer.isReadable = false;
            // The slots' names only come through if materials are read. Each is then swapped for ours, so none is made.
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            foreach (JProperty slot in slots)
                importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), slot.Name), StatueMaterial(slot.Name, (JObject)slot.Value));
            importer.SaveAndReimport();

            var root = new GameObject("CeriStatue");
            try
            {
                var model = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(StatueModel), root.transform);
                foreach (Renderer renderer in model.GetComponentsInChildren<Renderer>(true))
                {
                    foreach (Material material in renderer.sharedMaterials)
                        if (material == null || !AssetDatabase.GetAssetPath(material).EndsWith(".mat", StringComparison.Ordinal))
                            throw new InvalidOperationException($"{renderer.name} wears \"{(material == null ? "nothing" : material.name)}\", which manifest.json does not name.");
                    renderer.shadowCastingMode = ShadowCastingMode.Off;
                    renderer.receiveShadows = false;
                    renderer.lightProbeUsage = LightProbeUsage.BlendProbes;
                }
                // Unity makes the group itself from models named _LOD0 and _LOD1. The last one is never dropped.
                var group = model.GetComponentInChildren<LODGroup>(true);
                if (group != null)
                {
                    LOD[] levels = group.GetLODs();
                    for (int i = 0; i < levels.Length; i++) levels[i].screenRelativeTransitionHeight = i == levels.Length - 1 ? 0 : StatueNear / (i + 1);
                    group.SetLODs(levels);
                    group.RecalculateBounds();
                }
                PrefabUtility.SaveAsPrefabAsset(root, StatuePrefab);
                AssetDatabase.SaveAssets();
            }
            finally { Object.DestroyImmediate(root); }
        }

        private static Material StatueMaterial(string name, JObject about)
        {
            string alpha = (string)about["alpha"] ?? "opaque";
            bool blend = alpha == "blend", cutout = alpha == "cutout";
            // Surface dims its glow by the picture under it, and the halo is black under its glow.
            bool glows = !string.IsNullOrEmpty((string)about["glowFile"]), shines = (bool?)about["reflective"] ?? glows, mochie = blend || shines || glows;
            Shader shader = Shader.Find(mochie ? "Mochie/Standard Lite" : "Udurgh/Surface");
            if (shader == null) throw new InvalidOperationException("Missing a shader for the statue's " + name);
            string path = StatueFolder + "/" + name + ".mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(shader) { name = name };
                AssetDatabase.CreateAsset(material, path);
            }
            material.shader = shader;
            material.shaderKeywords = Array.Empty<string>();
            float smooth = (float?)about["smoothness"] ?? .25f, metal = (float?)about["metallic"] ?? 0;
            bool lit = about["emission"] is JArray;
            float glow = (float?)about["glowStrength"] ?? (glows ? 1 : 0);
            material.SetColor("_Color", TintOf(about["tint"]));
            material.SetTexture("_MainTex", StatuePicture((string)about["file"], blend || cutout));
            material.SetTexture("_EmissionMap", StatuePicture((string)about["glowFile"], false));
            material.SetFloat("_Cutoff", (float?)about["cutoff"] ?? .5f);
            float cull = (float)(((bool?)about["doubleSided"] ?? TwoSided.Contains(name)) ? CullMode.Off : CullMode.Back);
            if (mochie)
            {
                material.SetFloat("_BlendMode", blend ? 2 : cutout ? 1 : 0);
                material.SetFloat("_SrcBlend", (float)(blend ? BlendMode.SrcAlpha : BlendMode.One));
                material.SetFloat("_DstBlend", (float)(blend ? BlendMode.OneMinusSrcAlpha : BlendMode.Zero));
                material.SetFloat("_ZWrite", blend ? 0 : 1);
                material.SetFloat("_AlphaToMask", cutout ? 1 : 0);
                material.SetFloat("_Culling", cull);
                material.SetFloat("_MetallicStrength", metal);
                material.SetFloat("_RoughnessStrength", 1 - smooth);
                material.SetFloat("_EmissionStrength", 1);
                material.SetColor("_EmissionColor", lit ? TintOf(about["emission"]) : glows ? new Color(glow, glow, glow, 1) : Color.black);
                if (blend) material.EnableKeyword("_ALPHABLEND_ON");
                if (cutout) material.EnableKeyword("_ALPHATEST_ON");
                if (glows || lit) material.EnableKeyword("_EMISSION_ON");
                if (shines) material.EnableKeyword("_REFLECTIONS_ON");
                material.SetShaderPassEnabled("ForwardAdd", false);
                material.renderQueue = blend ? (int)RenderQueue.Transparent : cutout ? (int)RenderQueue.AlphaTest : -1;
            }
            else
            {
                material.SetFloat("_Glossiness", smooth);
                material.SetFloat("_Metallic", metal);
                material.SetFloat("_Cull", cull);
                material.SetColor("_EmissionColor", new Color(glow, glow, glow, 1));
                material.SetFloat("_UseCutout", cutout ? 1 : 0);
                if (cutout) material.EnableKeyword("_CUTOUT");
                material.renderQueue = cutout ? (int)RenderQueue.AlphaTest : -1;
            }
            EditorUtility.SetDirty(material);
            AssetDatabase.SaveAssetIfDirty(material);
            return material;
        }

        /// <summary>"#RRGGBB", or its parts from 0 to 1.</summary>
        private static Color TintOf(JToken tint)
        {
            if (!(tint is JArray parts)) return ColorOf((string)tint ?? "#FFFFFF");
            return new Color((float)parts[0], (float)parts[1], (float)parts[2], parts.Count > 3 ? (float)parts[3] : 1);
        }

        private static Texture2D StatuePicture(string file, bool alpha)
        {
            if (string.IsNullOrEmpty(file)) return null;
            string path = StatueFolder + "/" + file;
            if (!(AssetImporter.GetAtPath(path) is TextureImporter importer)) throw new FileNotFoundException("The statue's manifest names a picture that is not there: " + path);
            importer.textureType = TextureImporterType.Default;
            importer.sRGBTexture = true;
            importer.alphaIsTransparency = alpha;
            importer.wrapMode = TextureWrapMode.Repeat;
            importer.maxTextureSize = 2048;
            importer.mipmapEnabled = true;
            importer.streamingMipmaps = true;
            importer.isReadable = false;
            importer.textureCompression = TextureImporterCompression.Compressed;
            importer.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        [MenuItem(StatueMenu)]
        private static void PutStatueFromMenu()
        {
            if (!PutStatueOnDrop()) throw new InvalidOperationException($"This needs {StatuePrefab}, and the New Year centerpiece in the open scene.");
            Debug.Log("[Udurgh] The statue is on the New Year drop. Save the scene to keep it.");
        }

        [MenuItem(StatueMenu, true)]
        private static bool CanPutStatue() => !EditorApplication.isPlayingOrWillChangePlaymode;

        /// <summary>Puts the statue where the scene's placeholder ball is. False, and nothing touched, where there is no
        /// statue or no drop. Does not save the scene.</summary>
        public static bool PutStatueOnDrop()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Exit Play Mode before moving the statue in.");
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(StatuePrefab);
            var timer = Object.FindObjectOfType<CommonsNewYearCountdown>(true);
            if (prefab == null || timer == null || timer.ball == null) return false;

            Transform ball = timer.ball;
            Transform[] under = ball.Cast<Transform>().ToArray();
            Transform statue = under.FirstOrDefault(child => PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(child.gameObject) == StatuePrefab);
            if (statue == null)
            {
                statue = ((GameObject)PrefabUtility.InstantiatePrefab(prefab, ball)).transform;
                Undo.RegisterCreatedObjectUndo(statue.gameObject, "Put the statue on the drop");
            }
            Undo.RecordObject(statue, "Put the statue on the drop");
            statue.localPosition = StatueAt;
            statue.localRotation = Quaternion.Euler(0, StatueFaces, 0);
            statue.localScale = Vector3.one * StatueScale;
            PrefabUtility.RecordPrefabInstancePropertyModifications(statue);
            foreach (Renderer renderer in statue.GetComponentsInChildren<Renderer>(true))
            {
                Undo.RecordObject(renderer, "Put the statue on the drop");
                renderer.probeAnchor = ball;
                PrefabUtility.RecordPrefabInstancePropertyModifications(renderer);
            }
            var plain = ball.GetComponent<MeshRenderer>();
            Undo.RecordObject(plain, "Put the statue on the drop");
            plain.enabled = false;
            PrefabUtility.RecordPrefabInstancePropertyModifications(plain);
            EditorSceneManager.MarkSceneDirty(ball.gameObject.scene);
            return true;
        }
    }
}
