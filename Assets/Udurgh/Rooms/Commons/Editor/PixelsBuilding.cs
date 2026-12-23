using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// Brings Pixel's building (Assets/Scenes/Carre_Commons.unity) into the world: the shared materials on
    /// it, one mesh for each storey of each quarter, and somewhere for the lightmap to go. The scene is
    /// the original and stays Pixel's to change; run this again afterwards and the world follows.
    /// </summary>
    public static class PixelsBuilding
    {
        private const string Original = "Assets/Scenes/Carre_Commons.unity";
        private const string Folder = "Assets/Udurgh/Rooms/Commons/Building";
        private static readonly string[] Roots = { "ARC_Carre_Studio", "Carré Graybox", "Carré Social", "Gallery end returns", "ARC Lift" };

        // What each colour in the furnishings is made of. Anything not here is gloss paint of that colour.
        private static readonly Dictionary<string, string> Painted = new Dictionary<string, string>
        {
            { "eabc68", "=brass" }, { "182533", "=ink" }, { "db9759", "=oak" }, { "995637", "=walnut" },
            { "309488", "soft" }, { "c96a44", "soft" }, { "226958", "soft" }, { "29786e", "paint" }, { "514092", "paint" },
            { "ac4834", "paint" }, { "285479", "paint" }, { "dd8651", "soft" }, { "d98259", "=oak" },
        };

        private class Zone { public readonly Dictionary<string, List<CombineVertex>> Parts = new Dictionary<string, List<CombineVertex>>(); }
        private struct CombineVertex { public Vector3 P, N; public Color C; }

        [MenuItem("Udurgh/Bring in Pixel's building")]
        public static void Convert()
        {
            var tiles = JObject.Parse(File.ReadAllText("Assets/Udurgh/Shared/palette.json"));
            var scene = UnityEngine.SceneManagement.SceneManager.GetSceneByPath(Original);
            bool opened = !scene.isLoaded;
            if (opened) scene = EditorSceneManager.OpenScene(Original, OpenSceneMode.Additive);
            var zones = new SortedDictionary<string, Zone>();
            var prefab = new GameObject("Building");
            var solids = new GameObject("solids").transform;
            solids.SetParent(prefab.transform, false);
            Directory.CreateDirectory(Folder);
            try
            {
                foreach (var root in scene.GetRootGameObjects().Where(r => Roots.Contains(r.name)))
                {
                    bool social = root.name == "Carré Social";
                    foreach (var filter in root.GetComponentsInChildren<MeshFilter>())
                    {
                        var r = filter.GetComponent<MeshRenderer>();
                        if (r == null || !r.enabled || filter.sharedMesh == null || filter.name.StartsWith("Planter") || filter.name.StartsWith("Level ")) continue;
                        if (filter.name.StartsWith("Glazing_")) { Keep(filter, r, prefab.transform); continue; }
                        Take(filter, r, social, zones);
                    }
                    if (social) Seats(root, prefab.transform);
                    foreach (var box in root.GetComponentsInChildren<BoxCollider>())
                    {
                        if (box.name.StartsWith("Level ")) continue;
                        var go = new GameObject(box.name);
                        go.transform.SetParent(solids, false);
                        go.transform.SetPositionAndRotation(box.transform.position, box.transform.rotation);
                        go.transform.localScale = box.transform.lossyScale;
                        var copy = go.AddComponent<BoxCollider>();
                        copy.center = box.center;
                        copy.size = box.size;
                    }
                }
                Lift(scene.GetRootGameObjects().First(r => r.name == "ARC Lift").transform, prefab.transform);
                foreach (var zone in zones) Make(zone.Key, zone.Value, prefab.transform, tiles);
                PrefabUtility.SaveAsPrefabAsset(prefab, Folder + "/Building.prefab");
            }
            finally
            {
                Object.DestroyImmediate(prefab);
                if (opened) EditorSceneManager.CloseScene(scene, true);
            }
        }

        /// <summary>Every stool and sofa Pixel put out can be sat on, facing whatever it stands at.</summary>
        private static void Seats(GameObject social, Transform parent)
        {
            var seats = new GameObject("seats").transform;
            seats.SetParent(parent, false);
            var rig = new RoomRig { Root = parent.gameObject, Visual = seats, Logic = seats };
            foreach (Transform bay in social.transform)
            {
                var boxes = bay.GetComponentsInChildren<BoxCollider>();
                foreach (var box in boxes)
                {
                    Vector3 size = Vector3.Scale(box.size, box.transform.lossyScale), at = box.bounds.center;
                    bool stool = Mathf.Abs(size.y - 0.12f) < 0.02f, sofa = size.x > 3.4f && Mathf.Abs(size.y - 0.41f) < 0.02f;
                    if (!stool && !sofa) continue;
                    Vector3 facing = Vector3.zero;
                    foreach (var other in boxes)
                    {
                        Vector3 to = other.bounds.center - at;
                        to.y = 0;
                        if (other == box || Mathf.Abs(Vector3.Scale(other.size, other.transform.lossyScale).y - 0.12f) < 0.02f) continue;
                        if (facing == Vector3.zero || to.sqrMagnitude < facing.sqrMagnitude) facing = to;
                    }
                    if (sofa)
                    {
                        // A sofa looks away from the wall, whatever its little table is doing.
                        Vector3 out_ = box.transform.forward;
                        facing = Vector3.Dot(out_, facing) < 0 ? -out_ : out_;
                    }
                    for (int i = sofa ? -1 : 0; i <= (sofa ? 1 : 0); i++)
                    {
                        var go = new GameObject(sofa ? "sofa" : "stool");
                        go.transform.SetParent(seats, false);
                        go.transform.position = new Vector3(at.x, at.y + size.y * 0.5f + (sofa ? 0.02f : 0), at.z) + box.transform.right * i * 1.1f + (sofa ? facing.normalized * 0.12f : Vector3.zero);
                        go.transform.rotation = Quaternion.LookRotation(facing);
                        rig.Spot(go, JObject.Parse("{\"kind\":\"seat\"}"));
                    }
                }
            }
        }

        /// <summary>
        /// Three buttons at each stop, lowest floor lowest. Where Pixel wrote a floor's name a button
        /// carries that many studs, and the one for the floor you are on is lit and does nothing.
        /// </summary>
        private static void Lift(Transform original, Transform parent)
        {
            var lift = new GameObject("lift").transform;
            lift.SetParent(parent, false);
            var arrivals = new Transform[3];
            for (int i = 0; i < 3; i++)
            {
                var from = original.Find("Stop " + i + "/Arrival " + i);
                arrivals[i] = new GameObject("arrival " + i).transform;
                arrivals[i].SetParent(lift, false);
                arrivals[i].SetPositionAndRotation(new Vector3(20.6f, from.position.y, 0), Quaternion.Euler(0, -90, 0));
            }
            var bell = new GameObject("bell");
            bell.transform.SetParent(lift, false);
            var voice = Udurgh.Editor.RoomRig.Voice(bell, 0.6f, 12);
            Material Shared(string name) => AssetDatabase.LoadAssetAtPath<Material>("Assets/Udurgh/Shared/Materials/" + name + ".mat");
            var round = Resources.GetBuiltinResource<Mesh>("Cylinder.fbx");
            for (int stop = 0; stop < 3; stop++)
                for (int to = 0; to < 3; to++)
                {
                    var button = new GameObject("stop " + stop + " to " + to, typeof(MeshFilter), typeof(MeshRenderer));
                    button.transform.SetParent(lift, false);
                    button.transform.SetPositionAndRotation(new Vector3(22.19f, arrivals[stop].position.y + 0.9f + to * 0.34f, 0), Quaternion.Euler(0, 0, 90));
                    button.transform.localScale = new Vector3(0.24f, 0.025f, 0.24f);
                    button.GetComponent<MeshFilter>().sharedMesh = round;
                    button.GetComponent<MeshRenderer>().sharedMaterial = Shared(stop == to ? "bulb_warm" : "brass");
                    for (int k = 0; k <= to; k++)
                    {
                        var stud = new GameObject("stud", typeof(MeshFilter), typeof(MeshRenderer));
                        stud.transform.SetParent(lift, false);
                        stud.transform.position = button.transform.position + new Vector3(-0.03f, 0, (k - to * 0.5f) * 0.062f);
                        stud.transform.rotation = button.transform.rotation;
                        stud.transform.localScale = new Vector3(0.04f, 0.012f, 0.04f);
                        stud.GetComponent<MeshFilter>().sharedMesh = round;
                        stud.GetComponent<MeshRenderer>().sharedMaterial = Shared("ink");
                    }
                    if (stop == to) continue;
                    button.AddComponent<BoxCollider>().isTrigger = true;
                    Transform landing = arrivals[to];
                    Udon.Add<global::Lift>(button, l =>
                    {
                        l.landing = landing;
                        l.voice = voice;
                        l.ding = RoomRig.Clip("ding");
                    }, new[] { "Down to the commons", "First gallery", "Second gallery" }[to], 3);
                }
        }

        private static void Keep(MeshFilter filter, MeshRenderer r, Transform parent)
        {
            var go = new GameObject(filter.name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(parent, false);
            go.transform.SetPositionAndRotation(filter.transform.position, filter.transform.rotation);
            go.transform.localScale = filter.transform.lossyScale;
            go.GetComponent<MeshFilter>().sharedMesh = filter.sharedMesh;
            var copy = go.GetComponent<MeshRenderer>();
            copy.sharedMaterials = r.sharedMaterials;
            copy.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            copy.receiveShadows = false;
        }

        private static void Take(MeshFilter filter, MeshRenderer r, bool social, SortedDictionary<string, Zone> zones)
        {
            Mesh m = filter.sharedMesh;
            Vector3[] p = m.vertices, n = m.normals;
            Color32[] c = m.colors32;
            Matrix4x4 at = filter.transform.localToWorldMatrix, turn = at.inverse.transpose;
            bool mirrored = at.determinant < 0;
            Vector3 centre = r.bounds.center;
            // Behind a front door is a room of its own, somewhere else entirely; the cell in the plan is never seen.
            Vector3 door = Vector3.zero, inward = Vector3.zero;
            bool home = filter.name.Contains("_Residence_") && Doors.Find(filter.name.Substring(0, 2) + "-" + filter.name.Substring(filter.name.Length - 2), out door, out inward);
            for (int s = 0; s < m.subMeshCount; s++)
            {
                string wears = r.sharedMaterials[Mathf.Min(s, r.sharedMaterials.Length - 1)].name;
                int[] t = m.GetTriangles(s);
                for (int i = 0; i < t.Length; i += 3)
                {
                    int i0 = t[i], i1 = t[i + 1], i2 = t[i + 2];
                    if (mirrored) (i1, i2) = (i2, i1);
                    Vector3 a = at.MultiplyPoint3x4(p[i0]), b = at.MultiplyPoint3x4(p[i1]), d = at.MultiplyPoint3x4(p[i2]);
                    Vector3 face = Vector3.Cross(b - a, d - a);
                    float area = face.magnitude * 0.5f;
                    if (area < 1e-7f) continue;
                    // The letters on the compass. Nobody here likes to be told which way +Z is.
                    if (filter.name == "Axis compass" && Mathf.Max(new Vector2(a.x, a.z).magnitude, new Vector2(b.x, b.z).magnitude, new Vector2(d.x, d.z).magnitude) > 6.0f) continue;
                    face.Normalize();
                    if (home && Mathf.Min(Vector3.Dot(a - door, inward), Vector3.Dot(b - door, inward), Vector3.Dot(d - door, inward)) > 0.2f) continue;
                    Color tint = Color.white;
                    string material = social ? Furnishing(filter.name, c[i0], area, a.y, face, ref tint) : Fabric(filter.name, wears, face, centre.y, area);
                    string key = Storey(centre.y) + (Mathf.Abs(centre.x) < 1 && Mathf.Abs(centre.z) < 1 ? "middle" : (centre.z < 0 ? "south" : "north") + (centre.x < 0 ? "west" : "east"));
                    if (social) key += " furnishings";
                    if (material == "glass_gallery") key += " glass";
                    if (!zones.TryGetValue(key, out Zone zone)) zones[key] = zone = new Zone();
                    if (!zone.Parts.TryGetValue(material, out var list)) zone.Parts[material] = list = new List<CombineVertex>();
                    foreach (var (q, k) in new[] { (a, i0), (b, i1), (d, i2) })
                        list.Add(new CombineVertex { P = q, N = turn.MultiplyVector(n[k]).normalized, C = tint });
                }
            }
        }

        private static string Storey(float y) => y < 4.7f ? "ground " : y < 9.3f ? "first " : y < 13.5f ? "second " : "roof ";

        private static string Fabric(string name, string wears, Vector3 face, float y, float area)
        {
            switch (wears)
            {
                case "Paving":
                    if (face.y < -0.5f) return "ivory";
                    return name.Contains("Stair") || name.Contains("Crosswalk") || y < 4.7f ? "terrazzo" : "parquet";
                case "DecoBlue": return name.Contains("ScreenedGallery") && Mathf.Abs(face.y) < 0.3f ? "glass_gallery" : "deco_blue";
                case "Limestone": return name.Contains("L0_Common") && face.y > 0.5f && y < 4.7f ? "parquet" : "limestone";
                case "Ivory": return "ivory";
                case "Verdigris": return name.Contains("Crosswalk") && Mathf.Abs(face.y) < 0.3f && area > 0.4f ? "sage" : "verdigris";
                case "Brass": return "brass";
                case "Cedar": return "walnut";
                case "Leaf": return "leaf";
                default:
                    if (face.y < -0.9f && area > 0.15f) return "ivory";
                    return name.Contains("Stair_") && name.EndsWith("Shell") ? "deco_blue" : "ink";
            }
        }

        private static string Furnishing(string name, Color32 c, float area, float y, Vector3 face, ref Color tint)
        {
            string hex = c.r.ToString("x2") + c.g.ToString("x2") + c.b.ToString("x2");
            if (hex == "fff0d0" && y > 3.1f) return "bulb_warm";
            // The pictures on the arcade machines are made of squares too small to be anything else.
            bool bright = hex != "182533" && hex != "10162e" && hex != "30374a" && hex != "514092";
            if (name.StartsWith("Neon Arcade") && bright && y > 1.2f && y < 2.5f && area < 0.0016f) { tint = ((Color)c).linear; return "neon"; }
            if (Painted.TryGetValue(hex, out string named))
            {
                if (named[0] == '=') return named.Substring(1);
                tint = ((Color)c).linear;
                return named;
            }
            tint = ((Color)c).linear;
            return "paint_gloss";
        }

        /// <summary>
        /// Furniture the room's script makes in better detail stands where Pixel's did. ours.json has a box
        /// around each such place: any loose piece wholly inside one goes.
        /// </summary>
        private static void Clear(string name, Zone zone)
        {
            var boxes = JObject.Parse(File.ReadAllText(Folder + "/ours.json"))[name]?.Select(b => b.Select(v => (float)v).ToArray()).ToArray();
            if (boxes == null) return;
            var leader = new Dictionary<Vector3Int, Vector3Int>();
            Vector3Int Find(Vector3Int a)
            {
                if (!leader.TryGetValue(a, out Vector3Int b)) return leader[a] = a;
                while (b != leader[b]) b = leader[b] = leader[leader[b]];
                return leader[a] = b;
            }
            Vector3Int Key(CombineVertex v) => Vector3Int.RoundToInt(v.P * 1000);
            foreach (var part in zone.Parts.Values)
                for (int i = 0; i < part.Count; i += 3)
                {
                    leader[Find(Key(part[i + 1]))] = Find(Key(part[i]));
                    leader[Find(Key(part[i + 2]))] = Find(Key(part[i]));
                }
            var sizes = new Dictionary<Vector3Int, Bounds>();
            foreach (CombineVertex v in zone.Parts.Values.SelectMany(p => p))
            {
                Vector3Int piece = Find(Key(v));
                if (!sizes.TryGetValue(piece, out Bounds size)) size = new Bounds(v.P, Vector3.zero);
                size.Encapsulate(v.P);
                sizes[piece] = size;
            }
            var gone = new HashSet<Vector3Int>(sizes.Where(s => boxes.Any(b =>
                s.Value.min.x >= b[0] && s.Value.min.y >= b[1] && s.Value.min.z >= b[2] && s.Value.max.x <= b[3] && s.Value.max.y <= b[4] && s.Value.max.z <= b[5])).Select(s => s.Key));
            foreach (string material in zone.Parts.Keys.ToArray())
            {
                var part = zone.Parts[material];
                zone.Parts[material] = Enumerable.Range(0, part.Count / 3).Where(i => !gone.Contains(Find(Key(part[i * 3])))).SelectMany(i => part.GetRange(i * 3, 3)).ToList();
                if (zone.Parts[material].Count == 0) zone.Parts.Remove(material);
            }
            Debug.Log($"[Udurgh] {name}: {gone.Count} of {sizes.Count} pieces replaced with our own");
        }

        private static void Make(string name, Zone zone, Transform parent, JObject tiles)
        {
            Clear(name, zone);
            var points = new List<Vector3>();
            var normals = new List<Vector3>();
            var uvs = new List<Vector2>();
            var colours = new List<Color>();
            var index = new List<int[]>();
            var materials = new List<Material>();
            foreach (var part in zone.Parts.OrderBy(x => x.Key, System.StringComparer.Ordinal))
            {
                float tile = (float?)tiles[part.Key]?["tile"] ?? 1;
                var found = new Dictionary<(Vector3Int, Vector3Int, Color32, Vector2Int), int>();
                var triangles = new List<int>();
                for (int i = 0; i < part.Value.Count; i += 3)
                {
                    Vector3 face = Vector3.Cross(part.Value[i + 1].P - part.Value[i].P, part.Value[i + 2].P - part.Value[i].P);
                    Vector3 f = new Vector3(Mathf.Abs(face.x), Mathf.Abs(face.y), Mathf.Abs(face.z));
                    for (int k = 0; k < 3; k++)
                    {
                        var v = part.Value[i + k];
                        Vector2 uv = f.y >= f.x && f.y >= f.z ? new Vector2(v.P.x, v.P.z) : f.x >= f.z ? new Vector2(v.P.z, v.P.y) : new Vector2(v.P.x, v.P.y);
                        // Walls that run diagonally would otherwise have their texture stretched.
                        if (f.y < f.x || f.y < f.z)
                        {
                            Vector3 along = new Vector3(-face.z, 0, face.x).normalized;
                            if (along.x + along.z < 0) along = -along;
                            uv.x = Vector3.Dot(v.P, along);
                        }
                        uv /= tile;
                        var id = (Vector3Int.RoundToInt(v.P * 2000), Vector3Int.RoundToInt(v.N * 100), (Color32)v.C, Vector2Int.RoundToInt(uv * 500));
                        if (!found.TryGetValue(id, out int at))
                        {
                            found[id] = at = points.Count;
                            points.Add(v.P);
                            normals.Add(v.N);
                            uvs.Add(uv);
                            colours.Add(v.C);
                        }
                        triangles.Add(at);
                    }
                }
                index.Add(triangles.ToArray());
                materials.Add(AssetDatabase.LoadAssetAtPath<Material>("Assets/Udurgh/Shared/Materials/" + part.Key + ".mat") ?? throw new System.Exception("no shared material " + part.Key));
            }
            var mesh = new Mesh { name = name, indexFormat = points.Count > 65000 ? UnityEngine.Rendering.IndexFormat.UInt32 : UnityEngine.Rendering.IndexFormat.UInt16 };
            mesh.SetVertices(points);
            mesh.SetNormals(normals);
            mesh.SetUVs(0, uvs);
            if (colours.Any(c => c != Color.white)) mesh.SetColors(colours);
            mesh.subMeshCount = index.Count;
            for (int i = 0; i < index.Count; i++) mesh.SetTriangles(index[i], i);
            bool glass = name.EndsWith("glass");
            if (!glass)
            {
                UnwrapParam.SetDefaults(out UnwrapParam unwrap);
                unwrap.packMargin = 0.006f;
                unwrap.hardAngle = 60;
                Unwrapping.GenerateSecondaryUVSet(mesh, unwrap);
            }
            mesh.RecalculateTangents();
            mesh.RecalculateBounds();
            MeshUtility.Optimize(mesh);
            string path = Folder + "/" + name + ".asset";
            var old = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (old != null) { EditorUtility.CopySerialized(mesh, old); mesh = old; EditorUtility.SetDirty(mesh); }
            else AssetDatabase.CreateAsset(mesh, path);
            AssetDatabase.SaveAssetIfDirty(mesh);

            var go = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(parent, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterials = materials.ToArray();
            var flags = StaticEditorFlags.BatchingStatic | StaticEditorFlags.ReflectionProbeStatic;
            if (glass) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            else
            {
                flags |= StaticEditorFlags.ContributeGI | StaticEditorFlags.OccludeeStatic;
                if (!name.Contains("furnishings")) flags |= StaticEditorFlags.OccluderStatic;
                r.receiveGI = ReceiveGI.Lightmaps;
            }
            GameObjectUtility.SetStaticEditorFlags(go, flags);
            if (!name.Contains("furnishings")) go.AddComponent<MeshCollider>().sharedMesh = mesh;
        }
    }
}
