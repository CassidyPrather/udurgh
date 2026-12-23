using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// Brings in the apartment world (github.com/CassidyPrather/apartment), lighter: nothing that is
    /// behind a closed cupboard door, one mesh for each corner of each room, and three textures where
    /// there were forty. Only needed when the apartment has changed. Put a copy of its Assets/Apartment
    /// at Assets/_ApartmentSource (which git ignores), run this, then delete the copy.
    /// </summary>
    public static class ApartmentImport
    {
        private const string Source = "Assets/_ApartmentSource/Scenes/apartment.unity";
        private const string Folder = "Assets/Udurgh/Rooms/Apartment/Building";
        // The way in is over the apartment's own entry door; +z of the room is the apartment's -x.
        private static readonly Vector3 Threshold = new Vector3(-0.06f, 0, -4.93f);
        private static readonly string[] Unseen =
        {
            "_contents", "tub_niche", "niche_", "bath_clutter", "exterior_ground", "trash_can", "door_entry", "garments", "shelf_items", "floor_items", "cable_stubs", "bath_mirror", "futon_rolled", "floor_lamp", "bedroom_lamp_switch",
        };

        // Their pictures come from photographs of real things and stay out of public view, there and here.
        // Each blank gets one of ours instead: Shared/Textures/prints_x.jpg, sixteen to a sheet.
        private static readonly string[] Blank = { "own_art", "living_wall_art", "media_hutch_art", "bedroom_fixtures", "cassette_player_art" };
        private static int _print;

        private class Part { public readonly List<Vector3> P = new List<Vector3>(), N = new List<Vector3>(); public readonly List<Vector2> U = new List<Vector2>(); public readonly Dictionary<Material, List<int>> T = new Dictionary<Material, List<int>>(); }

        [MenuItem("Udurgh/Advanced/Bring in the apartment")]
        public static void Convert()
        {
            var scene = EditorSceneManager.OpenScene(Source, OpenSceneMode.Additive);
            Matrix4x4 into = Matrix4x4.TRS(Threshold, Quaternion.LookRotation(Vector3.left), Vector3.one).inverse;
            var parts = new SortedDictionary<string, Part>();
            var made = new Dictionary<Material, Material>();
            Directory.CreateDirectory(Folder);
            _print = 0;
            var prefab = new GameObject("Building");
            try
            {
                var root = scene.GetRootGameObjects().First(g => g.name == "apartment").transform;
                foreach (var filter in root.GetComponentsInChildren<MeshFilter>())
                {
                    var r = filter.GetComponent<MeshRenderer>();
                    if (r == null || !r.enabled || filter.sharedMesh == null) continue;
                    string path = AnimationUtility.CalculateTransformPath(filter.transform, root);
                    if (Unseen.Any(path.Contains)) continue;
                    Take(filter, r, path, into, parts, made);
                }
                foreach (var part in parts) Make(part.Key, part.Value, prefab.transform);
                PrefabUtility.SaveAsPrefabAsset(prefab, Folder + "/Building.prefab");
                Debug.Log($"[Udurgh] the apartment is {parts.Values.Sum(p => p.T.Values.Sum(t => t.Count)) / 3} triangles in {parts.Count} meshes and {made.Values.Distinct().Count()} materials");
            }
            finally
            {
                Object.DestroyImmediate(prefab);
                EditorSceneManager.CloseScene(scene, true);
            }
        }

        private static void Take(MeshFilter filter, MeshRenderer r, string path, Matrix4x4 into, SortedDictionary<string, Part> parts, Dictionary<Material, Material> made)
        {
            Mesh m = filter.sharedMesh;
            Matrix4x4 at = into * filter.transform.localToWorldMatrix, turn = at.inverse.transpose;
            Vector3[] p = m.vertices, n = m.normals;
            Vector2[] uv = m.uv;
            Vector3 centre = into.MultiplyPoint3x4(r.bounds.center);
            bool shell = path.StartsWith("apartment_shell"), outside = path.StartsWith("exterior");
            for (int s = 0; s < m.subMeshCount; s++)
            {
                Material from = r.sharedMaterials[Mathf.Min(s, r.sharedMaterials.Length - 1)];
                if (from == null) continue;
                if (!made.TryGetValue(from, out Material to)) made[from] = to = Skin(from);
                bool clear = to.shader.name.EndsWith("Glass");
                string key = outside ? "outside" : (shell ? "shell" : $"things {Mathf.FloorToInt(centre.x / 3.2f + 10)}{Mathf.FloorToInt(centre.z / 3.2f + 0.2f)}") + (clear ? " clear" : "");
                if (!parts.TryGetValue(key, out Part part)) parts[key] = part = new Part();
                if (!part.T.TryGetValue(to, out var list)) part.T[to] = list = new List<int>();
                var seen = new Dictionary<int, int>();
                int[] t = m.GetTriangles(s);
                Vector2[] pictures = Blank.Contains(from.name) ? Hang(t, p, uv) : null;
                bool mirrored = at.determinant < 0;
                for (int i = 0; i < t.Length; i++)
                {
                    int v = t[mirrored ? i - i % 3 + 2 - i % 3 : i];
                    if (!seen.TryGetValue(v, out int k))
                    {
                        seen[v] = k = part.P.Count;
                        part.P.Add(at.MultiplyPoint3x4(p[v]));
                        part.N.Add(turn.MultiplyVector(n[v]).normalized);
                        part.U.Add(pictures != null ? pictures[v] : uv.Length > v ? Vector2.Scale(uv[v], from.HasProperty("_MainTex") ? from.GetTextureScale("_MainTex") : Vector2.one) : Vector2.zero);
                    }
                    list.Add(k);
                }
            }
        }

        /// <summary>Gives every separate flat piece a print of its own, the way up its old picture was.</summary>
        private static Vector2[] Hang(int[] t, Vector3[] p, Vector2[] uv)
        {
            var root = Enumerable.Range(0, p.Length).ToArray();
            int Find(int i) { while (root[i] != i) i = root[i] = root[root[i]]; return i; }
            for (int i = 0; i < t.Length; i += 3) { root[Find(t[i])] = Find(t[i + 1]); root[Find(t[i + 1])] = Find(t[i + 2]); }
            var to = new Vector2[p.Length];
            foreach (var piece in t.Distinct().GroupBy(Find).OrderBy(g => g.Min()))
            {
                Vector2 low = piece.Aggregate(Vector2.one * 9, (a, i) => Vector2.Min(a, uv[i])), high = piece.Aggregate(Vector2.one * -9, (a, i) => Vector2.Max(a, uv[i]));
                Bounds b = new Bounds(p[piece.First()], Vector3.zero);
                foreach (int i in piece) b.Encapsulate(p[i]);
                Vector2 size = Vector2.Max(high - low, Vector2.one * 1e-5f);
                bool picture = b.size.magnitude > 0.12f && b.size.magnitude < 1.5f && size.x > 0.004f && size.y > 0.004f;
                int n = picture ? _print++ * 7 % 16 : 13;
                foreach (int i in piece)
                {
                    Vector2 at = picture ? Vector2.Scale(uv[i] - low, new Vector2(1 / size.x, 1 / size.y)) * 0.97f + Vector2.one * 0.015f : new Vector2(0.03f, 0.03f);
                    to[i] = (at + new Vector2(n % 4, 3 - n / 4)) / 4;
                }
            }
            return to;
        }

        private static Material Skin(Material from)
        {
            string name = Blank.Contains(from.name) ? "prints" : from.name;
            if (name.EndsWith("_clear") || name.EndsWith("glass"))
            {
                // The mirror over the basin is glass by name only.
                string clear = name == "vanity_mirror_glass" ? "steel" : "glass_clear";
                return AssetDatabase.LoadAssetAtPath<Material>("Assets/Udurgh/Shared/Materials/" + clear + ".mat");
            }
            var to = new Material(Shader.Find("Udurgh/Surface")) { name = name };
            // The computer's picture has somebody's drawing on it, which is not ours to give away.
            var picture = name == "prints" || name == "desk_computer" ? null : from.GetTexture("_MainTex") as Texture2D;
            int size = name == "atlas_1" || name == "atlas_2" ? 4096 : name == "atlas_0" ? 2048 : name.StartsWith("exterior_view") ? 1024 : 512;
            bool leaves = name.EndsWith("_leaves") || name.EndsWith("foliage");
            if (picture != null) to.SetTexture("_MainTex", Copy(picture, size, leaves));
            if (name == "prints") to.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Udurgh/Shared/Textures/prints_x.jpg"));
            to.SetColor("_Color", name == "desk_computer" ? new Color(0.12f, 0.13f, 0.15f) : name == "office_chair_mat" ? new Color(0.55f, 0.56f, 0.56f) : from.HasProperty("_Color") ? from.GetColor("_Color") : Color.white);
            to.SetFloat("_Glossiness", name.Contains("counter") || name.Contains("vinyl") ? 0.6f : 0.28f);
            bool outside = name.StartsWith("exterior_view");
            if (outside)
            {
                to.SetColor("_Color", Color.black);
                to.SetFloat("_Glossiness", 0);
            }
            var glow = from.HasProperty("_EmissionMap") ? from.GetTexture("_EmissionMap") as Texture2D : null;
            if (outside)
            {
                // Lit once, by whoever painted it.
                to.SetColor("_Color", Color.white);
                to.SetColor("_EmissionColor", Color.white * 0.85f);
            }
            else if (glow != null && (name == "atlas_0" || name.Contains("computer")))
            {
                to.SetTexture("_EmissionMap", Copy(glow, 1024, false));
                to.SetColor("_EmissionColor", Color.white * 0.8f);
            }
            else if (name.Contains("glow") || name.Contains("diffuser") || name.Contains("lens"))
                to.SetColor("_EmissionColor", new Color(1, 0.9f, 0.75f) * 0.9f);
            to.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
            if (leaves)
            {
                to.SetFloat("_UseCutout", 1);
                to.EnableKeyword("_CUTOUT");
                to.SetFloat("_Cutoff", 0.45f);
                to.SetFloat("_Cull", 0);
                to.SetFloat("_Wrap", 0.6f);
                to.renderQueue = 2450;
            }
            to.doubleSidedGI = true;
            string path = Folder + "/" + name + ".mat";
            var old = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (old != null) { EditorUtility.CopySerialized(to, old); EditorUtility.SetDirty(old); return old; }
            AssetDatabase.CreateAsset(to, path);
            return to;
        }

        private static Texture2D Copy(Texture2D from, int size, bool alpha)
        {
            string path = $"{Folder}/{from.name}{(alpha ? ".png" : ".jpg")}";
            var raw = new Texture2D(2, 2);
            raw.LoadImage(File.ReadAllBytes(AssetDatabase.GetAssetPath(from)));
            float k = Mathf.Min(1, (float)size / Mathf.Max(raw.width, raw.height));
            int w = Mathf.RoundToInt(raw.width * k), h = Mathf.RoundToInt(raw.height * k);
            var small = RenderTexture.GetTemporary(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Default);
            raw.filterMode = FilterMode.Bilinear;
            Graphics.Blit(raw, small);
            RenderTexture.active = small;
            var read = new Texture2D(w, h, TextureFormat.RGBA32, false);
            read.ReadPixels(new Rect(0, 0, w, h), 0, 0);
            read.Apply();
            RenderTexture.active = null;
            RenderTexture.ReleaseTemporary(small);
            File.WriteAllBytes(path, alpha ? read.EncodeToPNG() : read.EncodeToJPG(88));
            Object.DestroyImmediate(raw);
            Object.DestroyImmediate(read);
            AssetDatabase.ImportAsset(path);
            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            importer.maxTextureSize = Mathf.Max(256, size);
            importer.alphaIsTransparency = alpha;
            importer.mipMapsPreserveCoverage = alpha;
            importer.streamingMipmaps = true;
            importer.SetPlatformTextureSettings(new TextureImporterPlatformSettings { name = "Android", overridden = true, maxTextureSize = Mathf.Max(256, size / 2), format = TextureImporterFormat.ASTC_6x6 });
            importer.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        private static void Clear(string name, Part part)
        {
            Material[] materials = part.T.Keys.ToArray();
            bool[] gone = Pieces.Replaced(Folder, name, materials.SelectMany(m => part.T[m]).Select(i => part.P[i]).ToList());
            if (!gone.Any(g => g)) return;
            int first = 0;
            foreach (Material material in materials)
            {
                var list = part.T[material];
                int at = first, count = list.Count / 3;
                first += count;
                part.T[material] = Enumerable.Range(0, count).Where(i => !gone[at + i]).SelectMany(i => list.GetRange(i * 3, 3)).ToList();
                if (part.T[material].Count == 0) part.T.Remove(material);
            }
            // Corners nobody uses any more.
            var kept = part.T.Values.SelectMany(t => t).Distinct().OrderBy(i => i).ToList();
            var now = new Dictionary<int, int>();
            for (int i = 0; i < kept.Count; i++) now[kept[i]] = i;
            foreach (var list in part.T.Values) for (int i = 0; i < list.Count; i++) list[i] = now[list[i]];
            Keep(part.P, kept);
            Keep(part.N, kept);
            Keep(part.U, kept);
        }

        private static void Keep<T>(List<T> all, List<int> kept)
        {
            var some = kept.Select(i => all[i]).ToList();
            all.Clear();
            all.AddRange(some);
        }

        private static void Make(string name, Part part, Transform parent)
        {
            Clear(name, part);
            var mesh = new Mesh { name = name, indexFormat = part.P.Count > 65000 ? UnityEngine.Rendering.IndexFormat.UInt32 : UnityEngine.Rendering.IndexFormat.UInt16 };
            mesh.SetVertices(part.P);
            mesh.SetNormals(part.N);
            mesh.SetUVs(0, part.U);
            var materials = part.T.Keys.OrderBy(m => m.name, System.StringComparer.Ordinal).ToArray();
            mesh.subMeshCount = materials.Length;
            for (int i = 0; i < materials.Length; i++) mesh.SetTriangles(part.T[materials[i]], i);
            bool clear = name.EndsWith("clear"), outside = name == "outside";
            if (!clear && !outside)
            {
                UnwrapParam.SetDefaults(out UnwrapParam unwrap);
                unwrap.packMargin = 0.004f;
                unwrap.hardAngle = 70;
                Unwrapping.GenerateSecondaryUVSet(mesh, unwrap);
            }
            mesh.RecalculateTangents();
            mesh.RecalculateBounds();
            MeshUtility.Optimize(mesh);
            // More than this smears the small print: everything shares three large pictures.
            MeshUtility.SetMeshCompression(mesh, ModelImporterMeshCompression.Low);
            string path = $"{Folder}/{name}.asset";
            var old = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (old != null) { EditorUtility.CopySerialized(mesh, old); mesh = old; EditorUtility.SetDirty(mesh); }
            else AssetDatabase.CreateAsset(mesh, path);
            AssetDatabase.SaveAssetIfDirty(mesh);

            var go = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(parent, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterials = materials;
            var flags = StaticEditorFlags.BatchingStatic | StaticEditorFlags.ReflectionProbeStatic;
            if (clear || outside) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            else
            {
                flags |= StaticEditorFlags.ContributeGI | StaticEditorFlags.OccludeeStatic;
                if (name == "shell") flags |= StaticEditorFlags.OccluderStatic;
                r.receiveGI = ReceiveGI.Lightmaps;
                var gi = new SerializedObject(r);
                gi.FindProperty("m_ScaleInLightmap").floatValue = name == "shell" ? 1 : 0.7f;
                gi.ApplyModifiedPropertiesWithoutUndo();
                go.AddComponent<MeshCollider>().sharedMesh = mesh;
            }
            GameObjectUtility.SetStaticEditorFlags(go, flags);
        }
    }
}
