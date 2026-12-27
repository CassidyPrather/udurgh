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
    /// behind a closed door, a twentieth of the triangles, one mesh for each corner of each room, and one
    /// sheet of pictures where there were a hundred materials. Only needed when the apartment has changed.
    /// Copy Models, Prefabs, Materials and Scenes out of its Assets/Apartment to Assets/_ApartmentSource (which git
    /// ignores), and Textures to Assets/_ApartmentSource/Textures~, run this, then delete the copy.
    /// </summary>
    public static class ApartmentImport
    {
        private const string From = "Assets/_ApartmentSource/";
        private const string Source = From + "Scenes/apartment.unity";
        private const string Folder = "Assets/Udurgh/Rooms/Apartment/Building";
        // The way in is over the apartment's own entry door; +z of the room is the apartment's -x.
        private static readonly Vector3 Threshold = new Vector3(-0.06f, 0, -4.93f);
        // Behind closed doors, or something of ours is there instead.
        private static readonly string[] Unseen =
        {
            "door_entry", "linen_", "_fit", "washer_dryer", "tv_video_player", "bath_mirror", "lighting/", "audio/", "ltcgi", "lights_and_night", "yard", "floor_lamp_bowl",
        };

        // How far a surface may move, in metres, where it is not the usual. Soft and busy things can take more.
        private const float Usual = 0.007f, Coarser = 1.4f, Careless = 1.6f;
        private static readonly (string, float)[] Moves =
        {
            ("apartment_shell", 0), ("door_", 0.0015f), ("dining_jackets", 0.0025f), ("bean", 0.0035f), ("whale", 0.003f), ("plush", 0.004f), ("kitchen_cabinets", 0.002f), ("dining_table", 0.002f), ("bed_blanket", 0.012f), ("shower_curtain", 0.012f), ("bath_poufs", 0.03f), ("tracking_stand", 0.01f), ("wall_plates", 0.006f), ("cable_box", 0.012f),
            ("hanging_bags", 0.01f), ("suitcase", 0.012f), ("dresser", 0.009f), ("hutch_items", 0.008f), ("room_bits", 0.01f), ("bath_towels", 0.012f), ("ficus", 0.004f),
        };

        // These repeat across what they are on, so they cannot go on the sheet.
        private static readonly Dictionary<string, (int size, float gloss)> Tiled = new Dictionary<string, (int, float)>
        {
            ["shell_wall"] = (512, 0.1f), ["shell_ceiling"] = (512, 0.05f), ["shell_trim"] = (256, 0.35f), ["shell_carpet"] = (1024, 0.03f), ["shell_vinyl"] = (1024, 0.55f),
            ["kitchen_oak"] = (1024, 0.4f), ["kitchen_cabinets_counter"] = (512, 0.6f), ["dresser_oak"] = (1024, 0.35f), ["flame_oak"] = (1024, 0.35f), ["hutch_wood"] = (512, 0.4f),
            ["mahogany"] = (512, 0.45f), ["dining_wood"] = (512, 0.4f), ["couch_green"] = (512, 0.05f), ["seat_linen"] = (512, 0.05f), ["bath_curtain"] = (1024, 0.2f), ["bath_counter"] = (512, 0.6f), ["fleece_bunny"] = (512, 0.05f), ["fleece_swirl"] = (512, 0.05f),
        };

        // A colour is all there is to see of these from where anybody stands.
        private static readonly HashSet<string> Plain = new HashSet<string>
        {
            "lining_black", "black_nylon", "black_canvas", "sateen_grey", "fridge_white", "enamel_white", "enamel_cream", "terry_white", "fleece_blue", "fleece_maroon", "sheet_cream", "office_navy", "twill_tan",
            "suede_brown", "leather_cognac", "cushion_brown", "cloth_canvas_rust", "paper_quilt", "dark_steel_can", "down_nylon", "suit_lining", "bean_tan", "bread_crust", "bamboo", "modem_mesh", "chair_mat", "kraft_paper",
        };
        private static readonly string[] Film = { "clear_film", "bag_film", "vinyl_clear", "visor_shell", "frosted", "vinyl_frost", "onion_net" };
        private static readonly string[] Lamps = { "ceiling_dome_light_diffuser", "ceiling_light_bar_lens", "bath_glass", "lamp_glass" };
        private static readonly string[] Metal = { "sink_steel", "dark_steel_can" };

        // Their pictures come from photographs of real things and stay out of public view, there and here.
        // Each blank gets one of ours instead: Shared/Textures/prints_x.jpg, sixteen to a sheet.
        private static readonly string[] Blank = { "bedroom_art", "hall_canvas", "pictures", "mouse_pad", "keepsakes" };
        private static int _print;

        // The sheet: where on it each picture went, and white for whatever is only a colour.
        private const string White = "white";
        private static Dictionary<string, Rect> _sheet;
        private static readonly Dictionary<string, Texture2D> Raw = new Dictionary<string, Texture2D>();

        private class Part { public readonly List<Vector3> P = new List<Vector3>(), N = new List<Vector3>(); public readonly List<Vector2> U = new List<Vector2>(); public readonly List<Color32> C = new List<Color32>(); public readonly Dictionary<Material, List<int>> T = new Dictionary<Material, List<int>>(); }

        [MenuItem("Udurgh/Advanced/Bring in the apartment")]
        public static void Convert()
        {
            var scene = EditorSceneManager.OpenScene(Source, OpenSceneMode.Additive);
            Matrix4x4 into = Matrix4x4.TRS(Threshold, Quaternion.LookRotation(Vector3.left), Vector3.one).inverse;
            var parts = new SortedDictionary<string, Part>();
            var made = new Dictionary<string, Material>();
            Directory.CreateDirectory(Folder);
            _print = 0;
            var prefab = new GameObject("Building");
            try
            {
                var root = scene.GetRootGameObjects().First(g => g.name == "apartment").transform;
                var filters = root.GetComponentsInChildren<MeshFilter>(true).Where(f => f.sharedMesh != null && f.GetComponent<MeshRenderer>() is MeshRenderer r && r.enabled && f.gameObject.activeInHierarchy)
                    .Select(f => (filter: f, path: AnimationUtility.CalculateTransformPath(f.transform, root))).Where(f => !Unseen.Any(f.path.Contains)).ToArray();
                Sheet(filters.Select(f => f.filter));
                Mesh[] meshes = filters.Select(f => f.filter.sharedMesh).Distinct().ToArray();
                string Path(Mesh m) => filters.First(f => f.filter.sharedMesh.name == m.name).path;
                float Move(Mesh m) { foreach (var (name, by) in Moves) if (Path(m).Contains(name)) return by; return Usual; }
                Mesh[] light = Simplify.Copy(meshes, Move);
                var to = new Dictionary<Mesh, Mesh>();
                long Count(Mesh m) => Enumerable.Range(0, m.subMeshCount).Sum(s => (long)m.GetIndexCount(s)) / 3;
                foreach (Mesh m in light) if (m.name == "ficus") Simplify.Thin(m, 14, 0.14f, 2.8f);
                // Crumbs, and then a coarser pass over what the first one left.
                foreach (Mesh m in light) Simplify.Sweep(m, 0.025f);
                light = System.Array.ConvertAll(light, m =>
                {
                    Material[] skins = filters.First(f => f.filter.sharedMesh.name == m.name).filter.GetComponent<MeshRenderer>().sharedMaterials;
                    return Simplify.Weld(m, (s, at) => skins[Mathf.Min(s, skins.Length - 1)]?.name == "props" ? Swatch(at) : at);
                });
                light = System.Array.ConvertAll(Simplify.Copy(light, m => Move(m) * Coarser, Careless), m => Simplify.Normals(m, Path(m).Contains("door") || Path(m).Contains("cabinet") || Path(m).Contains("closet") ? 28 : 55));
                for (int i = 0; i < meshes.Length; i++) to[meshes[i]] = light[i];
                Debug.Log("[Udurgh] heaviest: " + string.Join(", ", light.OrderByDescending(Count).Take(40).Select(m => $"{m.name} {Count(m)}")));
                foreach (var (filter, path) in filters) Take(filter, to[filter.sharedMesh], path, into, parts, made);
                foreach (var part in parts) Make(part.Key, part.Value, prefab.transform);
                // The view from the windows is the older one's: it is a painting, and costs next to nothing.
                Outside(prefab.transform);
                PrefabUtility.SaveAsPrefabAsset(prefab, Folder + "/Building.prefab");
                Debug.Log($"[Udurgh] the apartment is {parts.Values.Sum(p => p.T.Values.Sum(t => t.Count)) / 3} triangles in {parts.Count} meshes and {made.Values.Distinct().Count()} materials");
            }
            finally
            {
                Object.DestroyImmediate(prefab);
                EditorSceneManager.CloseScene(scene, true);
            }
        }

        private static void Outside(Transform parent)
        {
            var before = AssetDatabase.LoadAssetAtPath<GameObject>(Folder + "/Building.prefab");
            Transform old = before == null ? null : before.transform.Find("outside");
            if (old == null) return;
            var go = Object.Instantiate(old.gameObject, parent);
            go.name = "outside";
        }

        private static string Family(string material)
        {
            if (material == "ceiling_dome_light_diffuser") return "ceiling_dome_light";
            if (material == "ceiling_light_bar_lens") return "ceiling_light_bar";
            if (material == "shell_wall_bath") return "shell_wall";
            return material;
        }

        private static Texture2D Picture(string family, string kind)
        {
            string file = $"{From}Textures~/{family}_{kind}.png";
            if (Raw.TryGetValue(file, out Texture2D raw)) return raw;
            if (!File.Exists(file)) return Raw[file] = null;
            raw = new Texture2D(2, 2, TextureFormat.RGBA32, true);
            raw.LoadImage(File.ReadAllBytes(file));
            return Raw[file] = raw;
        }

        private static Color Tint(Material m)
        {
            var colours = new SerializedObject(m).FindProperty("m_SavedProperties.m_Colors");
            for (int i = 0; i < colours.arraySize; i++)
                if (colours.GetArrayElementAtIndex(i).FindPropertyRelative("first").stringValue == "_Color") return colours.GetArrayElementAtIndex(i).FindPropertyRelative("second").colorValue;
            return Color.white;
        }

        private static Color32[] _colours, _says;
        private static readonly Dictionary<(int, int), Vector2> Swatches = new Dictionary<(int, int), Vector2>();

        /// <summary>One place on the sheet of colours for all of it that is the same colour.</summary>
        private static Vector2 Swatch(Vector2 at)
        {
            const int cells = 64;
            int x = Mathf.Clamp((int)(Mathf.Repeat(at.x, 1) * cells), 0, cells - 1), y = Mathf.Clamp((int)(Mathf.Repeat(at.y, 1) * cells), 0, cells - 1);
            if (_colours == null)
            {
                Texture2D colours = Picture("props", "albedo"), says = Picture("props", "mask");
                int small = 0;
                while (colours.width >> small > cells) small++;
                _colours = colours.GetPixels32(small);
                _says = says.GetPixels32(small);
            }
            Color32 c = _colours[y * cells + x], how = _says[y * cells + x];
            var who = ((c.r >> 3) << 10 | (c.g >> 3) << 5 | c.b >> 3, (how.r >> 6) << 2 | how.a >> 6);
            return Swatches.TryGetValue(who, out Vector2 first) ? first : Swatches[who] = new Vector2((x + 0.5f) / cells, (y + 0.5f) / cells);
        }

        private static Color Average(Texture2D t)
        {
            Color[] last = t.GetPixels(Mathf.Max(0, t.mipmapCount - 3));
            return last.Aggregate(Color.clear, (a, c) => a + c) / last.Length;
        }

        private static bool OnSheet(string name) => name != "props" && !Tiled.ContainsKey(Family(name)) && !Plain.Contains(name) && !Film.Contains(name) && !Lamps.Contains(name) && !Blank.Contains(name) && Picture(Family(name), "albedo") != null;

        /// <summary>One sheet for every picture that does not repeat, each as large as what it is on asks for.</summary>
        private static void Sheet(IEnumerable<MeshFilter> filters)
        {
            const float each = 900;          // pixels to a metre
            var used = new Dictionary<string, (Vector2 low, Vector2 high, double on, double of)>();
            foreach (MeshFilter filter in filters)
            {
                Mesh m = filter.sharedMesh;
                var r = filter.GetComponent<MeshRenderer>();
                Vector3[] p = m.vertices;
                Vector2[] uv = m.uv;
                if (uv.Length == 0) continue;
                for (int s = 0; s < m.subMeshCount; s++)
                {
                    Material from = r.sharedMaterials[Mathf.Min(s, r.sharedMaterials.Length - 1)];
                    if (from == null || !OnSheet(from.name)) continue;
                    if (!used.TryGetValue(Family(from.name), out var u)) u = (Vector2.one * 99, Vector2.one * -99, 0, 0);
                    int[] t = m.GetTriangles(s);
                    for (int i = 0; i < t.Length; i += 3)
                    {
                        Vector2 a = uv[t[i + 1]] - uv[t[i]], b = uv[t[i + 2]] - uv[t[i]];
                        u.of += System.Math.Abs(a.x * b.y - a.y * b.x);
                        u.on += Vector3.Cross(p[t[i + 1]] - p[t[i]], p[t[i + 2]] - p[t[i]]).magnitude;
                        for (int k = 0; k < 3; k++) { u.low = Vector2.Min(u.low, uv[t[i + k]]); u.high = Vector2.Max(u.high, uv[t[i + k]]); }
                    }
                    used[Family(from.name)] = u;
                }
            }
            var names = used.Keys.OrderBy(n => n, System.StringComparer.Ordinal).ToList();
            var crops = new List<Rect>();
            var pictures = new List<Texture2D>();
            foreach (string name in names)
            {
                var u = used[name];
                Vector2 low = Vector2.Max(u.low, Vector2.zero), high = Vector2.Min(u.high, Vector2.one);
                if (u.high.x > 1.3f || u.high.y > 1.3f || u.low.x < -0.3f || u.low.y < -0.3f) Debug.LogWarning($"[Udurgh] {name} repeats ({u.low} to {u.high}) but goes on the sheet once");
                var crop = Rect.MinMaxRect(low.x, low.y, high.x, high.y);
                float k = u.of > 1e-9 ? (float)(each * System.Math.Sqrt(u.on / u.of)) : 64;
                int most = name == "ac_decal" || name == "kitchen_cabinets" || name == "faux_blind" ? 512 : 1200;
                Texture2D raw = Picture(name, "albedo");
                int w = Mathf.Clamp(Mathf.RoundToInt(crop.width * k), 16, Mathf.Min(most, raw.width)), h = Mathf.Clamp(Mathf.RoundToInt(crop.height * k), 16, Mathf.Min(most, raw.height));
                crops.Add(crop);
                pictures.Add(Shrink(raw, crop, w, h));
            }
            var white = new Texture2D(32, 32, TextureFormat.RGBA32, false);
            white.SetPixels32(Enumerable.Repeat(new Color32(255, 255, 255, 255), 1024).ToArray());
            white.Apply();
            pictures.Add(white);
            var sheet = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            Rect[] at = sheet.PackTextures(pictures.ToArray(), 8, 4096);
            _sheet = new Dictionary<string, Rect> { [White] = at[names.Count] };
            // Where 0 to 1 of the whole picture would be, so that a corner's own coordinates carry over.
            for (int i = 0; i < names.Count; i++)
                _sheet[names[i]] = new Rect(at[i].x - crops[i].x / crops[i].width * at[i].width, at[i].y - crops[i].y / crops[i].height * at[i].height, at[i].width / crops[i].width, at[i].height / crops[i].height);
            Debug.Log($"[Udurgh] a sheet of {names.Count} pictures, {sheet.width} by {sheet.height}: " + string.Join(", ", names.Select((n, i) => $"{n} {pictures[i].width}x{pictures[i].height}")));
            var flat = new Texture2D(sheet.width, sheet.height, TextureFormat.RGB24, false);
            Color32[] all = sheet.GetPixels32();
            Bleed(all, sheet.width, sheet.height);
            flat.SetPixels32(all);
            Keep(flat, "sheet", 4096, 2048);
        }

        /// <summary>Lets the edges of each picture run out into the gaps, or black creeps in from far away.</summary>
        private static void Bleed(Color32[] p, int w, int h)
        {
            for (int n = 0; n < 5; n++)
            {
                var was = (Color32[])p.Clone();
                for (int y = 0; y < h; y++)
                    for (int x = 0; x < w; x++)
                    {
                        if (was[y * w + x].a > 0) continue;
                        for (int k = 0; k < 4; k++)
                        {
                            int xx = x + (k == 0 ? 1 : k == 1 ? -1 : 0), yy = y + (k == 2 ? 1 : k == 3 ? -1 : 0);
                            if (xx < 0 || yy < 0 || xx >= w || yy >= h || was[yy * w + xx].a == 0) continue;
                            p[y * w + x] = was[yy * w + xx];
                            break;
                        }
                    }
            }
        }

        private static Texture2D Shrink(Texture2D raw, Rect crop, int w, int h)
        {
            var small = RenderTexture.GetTemporary(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            raw.filterMode = FilterMode.Trilinear;
            Graphics.Blit(raw, small, crop.size, crop.position);
            RenderTexture.active = small;
            var read = new Texture2D(w, h, TextureFormat.RGBA32, false);
            read.ReadPixels(new Rect(0, 0, w, h), 0, 0);
            Color32[] solid = read.GetPixels32();
            for (int i = 0; i < solid.Length; i++) solid[i].a = 255;
            read.SetPixels32(solid);
            read.Apply();
            RenderTexture.active = null;
            RenderTexture.ReleaseTemporary(small);
            return read;
        }

        private static Texture2D Keep(Texture2D picture, string name, int size, int phone)
        {
            string path = $"{Folder}/{name}.jpg";
            File.WriteAllBytes(path, picture.EncodeToJPG(90));
            AssetDatabase.ImportAsset(path);
            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            importer.maxTextureSize = size;
            importer.streamingMipmaps = true;
            importer.anisoLevel = 4;
            importer.SetPlatformTextureSettings(new TextureImporterPlatformSettings { name = "Android", overridden = true, maxTextureSize = phone, format = TextureImporterFormat.ASTC_6x6 });
            importer.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        private static void Take(MeshFilter filter, Mesh m, string path, Matrix4x4 into, SortedDictionary<string, Part> parts, Dictionary<string, Material> made)
        {
            var r = filter.GetComponent<MeshRenderer>();
            Matrix4x4 at = into * filter.transform.localToWorldMatrix, turn = at.inverse.transpose;
            Vector3[] p = m.vertices, n = m.normals;
            Vector2[] uv = m.uv;
            if (uv.Length == 0) uv = new Vector2[p.Length];
            Vector3 centre = into.MultiplyPoint3x4(r.bounds.center);
            bool shell = path.StartsWith("apartment_shell"), mirrored = at.determinant < 0;
            for (int s = 0; s < m.subMeshCount; s++)
            {
                Material from = r.sharedMaterials[Mathf.Min(s, r.sharedMaterials.Length - 1)];
                if (from == null || Film.Contains(from.name)) continue;
                int[] t = m.GetTriangles(s);
                if (t.Length == 0) continue;
                bool clear = from.name == "clear_glass";
                // A door panel is a hand wide: with the light as coarse as elsewhere it has none of its own.
                string key = (shell ? "shell" : path.Contains("door_") ? "doors" : $"things {Mathf.FloorToInt(centre.x / 3.2f + 10)}{Mathf.FloorToInt(centre.z / 3.2f + 0.2f)}") + (clear ? " clear" : "");
                if (!parts.TryGetValue(key, out Part part)) parts[key] = part = new Part();
                bool blank = Blank.Contains(from.name), sheet = OnSheet(from.name), palette = from.name == "props";
                Vector2[] pictures = blank ? Hang(t, p, uv) : null;
                Texture2D colours = palette ? Picture("props", "albedo") : null, says = palette ? Picture("props", "mask") : null;
                Rect on = sheet ? _sheet[Family(from.name)] : _sheet[White];
                Color tint = Tint(from), plain = Plain.Contains(from.name) || (!sheet && !palette && !blank && !Tiled.ContainsKey(Family(from.name)) && Picture(Family(from.name), "albedo") != null) ? tint.linear * Average(Picture(Family(from.name), "albedo")).linear : tint.linear;
                var seen = new Dictionary<(int, string), int>();
                for (int f = 0; f < t.Length; f += 3)
                {
                    string skin = from.name;
                    Color colour = plain;
                    if (palette)
                    {
                        // Red of the mask is metal, alpha is gloss.
                        Vector2 mid = (uv[t[f]] + uv[t[f + 1]] + uv[t[f + 2]]) / 3;
                        colour = tint.linear * colours.GetPixelBilinear(mid.x, mid.y, 2).linear;
                        Color how = says.GetPixelBilinear(mid.x, mid.y, 2);
                        skin = how.r > 0.5f ? "metal" : how.a > 0.62f ? "glossy" : "matt";
                    }
                    else if (sheet || Plain.Contains(from.name)) skin = Metal.Contains(from.name) ? "metal" : from.name.Contains("enamel") || from.name.Contains("fridge") || from.name == "cooktop" || from.name.Contains("sink") ? "glossy" : "matt";
                    if (!made.TryGetValue(skin, out Material to)) made[skin] = to = Skin(skin, from);
                    if (!part.T.TryGetValue(to, out var list)) part.T[to] = list = new List<int>();
                    Color32 c = colour.gamma;
                    c.a = 255;
                    for (int k = 0; k < 3; k++)
                    {
                        int v = t[mirrored ? f + 2 - k : f + k];
                        var who = (v, palette ? $"{c.r} {c.g} {c.b} {skin}" : skin);
                        if (!seen.TryGetValue(who, out int i))
                        {
                            seen[who] = i = part.P.Count;
                            part.P.Add(at.MultiplyPoint3x4(p[v]));
                            part.N.Add(turn.MultiplyVector(n[v]).normalized);
                            part.C.Add(c);
                            part.U.Add(blank ? pictures[v] : sheet ? on.position + Vector2.Scale(uv[v], on.size) : Tiled.ContainsKey(Family(from.name)) ? uv[v] : on.center);
                        }
                        list.Add(i);
                    }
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

        private static Material Skin(string name, Material from)
        {
            if (name == "clear_glass") return AssetDatabase.LoadAssetAtPath<Material>("Assets/Udurgh/Shared/Materials/glass_clear.mat");
            string family = Family(name);
            if (Blank.Contains(name)) name = "prints";
            else if (Lamps.Contains(name)) name = "lamps";
            else if (Tiled.ContainsKey(family)) name = family;
            var to = new Material(Shader.Find("Udurgh/Surface")) { name = name };
            to.SetFloat("_Glossiness", 0.12f);
            if (name == "prints") to.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Udurgh/Shared/Textures/prints_x.jpg"));
            else if (Tiled.TryGetValue(name, out var tile))
            {
                Texture2D raw = Picture(name, "albedo");
                float k = Mathf.Min(1, (float)tile.size / Mathf.Max(raw.width, raw.height));
                to.SetTexture("_MainTex", Keep(Shrink(raw, new Rect(0, 0, 1, 1), Mathf.RoundToInt(raw.width * k), Mathf.RoundToInt(raw.height * k)), name, tile.size, Mathf.Max(256, tile.size / 2)));
                to.SetFloat("_Glossiness", tile.gloss);
            }
            else to.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture2D>(Folder + "/sheet.jpg"));
            if (name == "glossy") to.SetFloat("_Glossiness", 0.68f);
            if (name == "metal")
            {
                to.SetFloat("_Glossiness", 0.66f);
                to.SetFloat("_Metallic", 0.85f);
            }
            if (name == "lamps") to.SetColor("_EmissionColor", new Color(1, 0.9f, 0.75f) * 0.9f);
            to.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
            to.doubleSidedGI = true;
            string path = Folder + "/" + name + ".mat";
            var old = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (old != null) { EditorUtility.CopySerialized(to, old); EditorUtility.SetDirty(old); return old; }
            AssetDatabase.CreateAsset(to, path);
            return to;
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
            Keep(part.C, kept);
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
            mesh.SetColors(part.C);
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
            mesh = Pieces.Save(mesh, $"{Folder}/{name}.asset");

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
                gi.FindProperty("m_ScaleInLightmap").floatValue = name == "shell" ? 1 : name == "doors" ? 2 : 0.7f;
                gi.ApplyModifiedPropertiesWithoutUndo();
                go.AddComponent<MeshCollider>().sharedMesh = mesh;
            }
            GameObjectUtility.SetStaticEditorFlags(go, flags);
        }
    }
}
