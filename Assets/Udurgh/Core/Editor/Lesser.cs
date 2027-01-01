using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Udurgh.Editor
{
    /// <summary>
    /// What headsets and phones go without, so that nobody on a PC has to: the rooms that world.json lists under
    /// "away_on_quest". Every object stays, since both builds have to agree about what is synced, but there is nothing on
    /// them to download. Locks.cs keeps those doors shut. Like Slim.cs it works on the copy that is being built.
    /// And, rooms away or not, rounder numbers in the light of whatever moves.
    /// </summary>
    public class Lesser : IProcessSceneWithReport
    {
        // Before Slim, which joins what is left.
        public int callbackOrder => -2000;

        public static HashSet<string> Rooms() =>
            new HashSet<string>(JObject.Parse(File.ReadAllText(WorldTools.Settings))["away_on_quest"]?.Select(a => (string)a) ?? Enumerable.Empty<string>());

        /// <summary>Bytes of light volumes that are in the scene and in no file.</summary>
        public static long Air { get; private set; }

        // The light volumes cannot be compressed as pictures are, and the last digits of them are noise, which does not pack.
        // Without half of each number's digits, 3% at most, they take half the room. A PC keeps them to within half a hundredth.
        private static void Round(Scene scene)
        {
            var manager = scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<VRCLightVolumes.LightVolumeManager>(true)).FirstOrDefault();
            if (manager == null || !(manager.LightVolumeAtlas is Texture3D fine) || fine.format != TextureFormat.RGBAHalf) return;
            var round = Object.Instantiate(fine);
            round.name = fine.name + " rounded";
            var numbers = round.GetPixelData<ushort>(0);
            long before = Phones.Packed(numbers), size = numbers.Length * 2L;
            // And no steps finer than a thousandth: in the dark those digits are noise too.
            var steps = new ushort[65536];
            int digits = Phones.Here ? 5 : 3;
            for (int i = 0; i < steps.Length; i++)
            {
                int was = i;
                float light = Mathf.HalfToFloat((ushort)i);
                if (Phones.RoundLight && Mathf.Abs(light) < 1) was = Mathf.FloatToHalf(Mathf.Round(light * Steps) / Steps);
                if (was == 0x8000) was = 0;
                int n = (was + (1 << (digits - 1))) >> digits << digits;
                steps[i] = (ushort)((n & 0x7fff) < 0x7c00 ? n : i); // not past the greatest there is
            }
            for (int i = 0; i < numbers.Length; i++) numbers[i] = steps[numbers[i]];
            Phones.Tell("light volumes", 1, size, size, before, Phones.Packed(numbers));
            Air = size;
            round.Apply(false, true);
            manager.LightVolumeAtlasBase = round;
            manager.LightVolumeAtlas = round;
            Udon.Apply(manager);
        }

        private static float Steps => Phones.Here ? 1024 : 4096;

        // The light probes, in the same steps.
        private static void Probes()
        {
            LightProbes fine = LightmapSettings.lightProbes;
            if (fine == null || fine.count == 0) return;
            var round = Object.Instantiate(fine);
            round.name = fine.name;
            var all = round.bakedProbes;
            float[] Numbers() => all.SelectMany(p => Enumerable.Range(0, 27).Select(i => p[i / 9, i % 9])).ToArray();
            long before = Phones.Packed(Phones.Bytes(Numbers()));
            for (int i = 0; i < all.Length; i++)
                for (int colour = 0; colour < 3; colour++)
                    for (int k = 0; k < 9; k++) all[i][colour, k] = Mathf.Round(all[i][colour, k] * Steps) / Steps;
            round.bakedProbes = all;
            LightmapSettings.lightProbes = round;
            Phones.Tell("light probes", all.Length, all.Length * 108L, all.Length * 108L, before, Phones.Packed(Phones.Bytes(Numbers())));
        }

        // Whoever looks through a doorway looks into the room, and what the picture has behind the threshold is never seen.
        // One colour there takes no room. What the shader does is written in Doorway.shader: here it is the other way round.
        private static System.Func<int, float, float, bool> Looks(Material door)
        {
            Vector3 low = door.GetVector("_BoxMin"), high = door.GetVector("_BoxMax"), eye = door.GetVector("_Eye");
            bool Seen(int face, float u, float v)
            {
                Vector3 d = Way(face, 2 * u - 1, 2 * v - 1);
                if (d.z >= 0) return true;
                float x = d.x > 0 ? (high.x - eye.x) / d.x : d.x < 0 ? (low.x - eye.x) / d.x : float.MaxValue;
                float y = d.y > 0 ? (high.y - eye.y) / d.y : d.y < 0 ? (low.y - eye.y) / d.y : float.MaxValue;
                float z = (low.z - eye.z) / d.z;
                // From outside the box it cannot be told.
                return x <= 0 || y <= 0 || z <= 0 || Mathf.Min(x, y) < z;
            }
            return Seen;
        }

        private static float Blank(Material door, Color[][] faces, int size)
        {
            var Seen = Looks(door);
            // The smaller copies of the picture mix neighbours, so the edge is this many points further out.
            const int margin = 6;
            var seen = new bool[6][];
            var sum = Color.clear;
            int many = 0;
            for (int face = 0; face < 6; face++)
            {
                seen[face] = new bool[size * size];
                for (int y = 0; y < size; y++)
                    for (int x = 0; x < size; x++)
                    {
                        bool any = false;
                        for (int j = -1; j <= 1 && !any; j++)
                            for (int i = -1; i <= 1 && !any; i++) any = Seen(face, (x + 0.5f + i * margin) / size, (y + 0.5f + j * margin) / size);
                        seen[face][y * size + x] = any;
                        if (any) { sum += faces[face][y * size + x]; many++; }
                    }
            }
            if (many == 0) return 0;
            for (int face = 0; face < 6; face++)
                for (int i = 0; i < size * size; i++) if (!seen[face][i]) faces[face][i] = sum / many;
            return 1 - many / (6f * size * size);
        }

        // The way a point of a cube's face lies. Rows count from the top, as Unity reads and writes them.
        private static Vector3 Way(int face, float u, float v)
        {
            switch ((CubemapFace)face)
            {
                case CubemapFace.PositiveX: return new Vector3(1, -v, -u);
                case CubemapFace.NegativeX: return new Vector3(-1, -v, u);
                case CubemapFace.PositiveY: return new Vector3(u, 1, v);
                case CubemapFace.NegativeY: return new Vector3(u, -1, -v);
                case CubemapFace.PositiveZ: return new Vector3(u, -v, 1);
                default: return new Vector3(-u, -v, -1);
            }
        }

        // The same for a PC, which reads the picture as it is: every block that anybody sees keeps its bytes.
        private static void Hide(Scene scene)
        {
            var done = new Dictionary<Material, Material>();
            long size = 0, before = 0, after = 0, blocks = 0, hidden = 0;
            foreach (var pane in scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<MeshRenderer>(true)))
            {
                Material was = pane.sharedMaterial;
                if (was == null || was.shader.name == "Udurgh/Wormhole" || !was.HasProperty("_Window") || !(was.GetTexture("_Window") is Cubemap far) || far.format != TextureFormat.BC6H || !far.isReadable) continue;
                if (!done.TryGetValue(was, out Material now))
                {
                    var seen = Looks(was);
                    var cube = Object.Instantiate(far);
                    cube.name = far.name;
                    for (int mip = 0; mip < cube.mipmapCount; mip++)
                        for (int face = 0; face < 6; face++)
                        {
                            var all = cube.GetPixelData<Unity.Mathematics.uint4>(mip, (CubemapFace)face);
                            int wide = Mathf.Max(1, far.width >> mip), many = Mathf.Max(1, wide / 4);
                            before += Phones.Packed(all);
                            size += all.Length * 16;
                            blocks += all.Length;
                            // Two points of this copy beyond the block, since copies and neighbours are mixed.
                            float margin = Mathf.Max(6f / far.width, 2f / wide), step = 4f / wide;
                            int last = -1;
                            for (int i = 0; i < all.Length && wide >= 8; i++)
                            {
                                float u = i % many * step, v = i / many * step;
                                bool any = false;
                                for (int k = 0; k < 49 && !any; k++) any = seen(face, u - margin + k % 7 * (step + 2 * margin) / 6, v - margin + k / 7 * (step + 2 * margin) / 6);
                                if (any) { last = i; continue; }
                                // As the one beside it, which takes no room.
                                if (last >= 0) all[i] = all[last];
                                hidden++;
                            }
                            after += Phones.Packed(all);
                        }
                    var own = new SerializedObject(cube);
                    own.FindProperty("m_IsReadable").boolValue = false;
                    own.ApplyModifiedPropertiesWithoutUndo();
                    now = new Material(was) { name = was.name };
                    now.SetTexture("_Window", cube);
                    done[was] = now;
                }
                pane.sharedMaterial = now;
            }
            Swap(scene, new Renderer[0], done);
            if (done.Count > 0) Phones.Tell("views through doorways", done.Count, size, size, before, after, $"{hidden * 100 / blocks}% is behind the threshold");
        }

        // What is seen through the doorways is kept as a PC reads it. These cannot, and would unpack it to four times the size.
        private static void Repack(Scene scene)
        {
            var done = new Dictionary<Material, Material>();
            long after = 0, isPacked = 0;
            float blank = 0;
            foreach (var pane in scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<MeshRenderer>(true)))
            {
                Material was = pane.sharedMaterial;
                if (was == null || !was.HasProperty("_Window") || !(was.GetTexture("_Window") is Cubemap far) || far.format != TextureFormat.BC6H) continue;
                if (!done.TryGetValue(was, out Material now))
                {
                    // A wormhole's is large, for eyes that end up inside it. Half of it will do here.
                    bool ball = was.shader.name == "Udurgh/Wormhole";
                    var cube = new Cubemap(ball ? far.width / 2 : far.width, TextureFormat.RGBAHalf, true) { name = far.name, filterMode = far.filterMode, wrapMode = far.wrapMode };
                    var faces = Enumerable.Range(0, 6).Select(face => far.GetPixels((CubemapFace)face, ball ? 1 : 0)).ToArray();
                    if (Phones.BlankDoorways && !ball) blank += Blank(was, faces, far.width);
                    for (int face = 0; face < 6; face++) cube.SetPixels(faces[face], (CubemapFace)face);
                    cube.Apply(true);
                    EditorUtility.CompressCubemapTexture(cube, TextureFormat.ASTC_HDR_6x6, UnityEditor.TextureCompressionQuality.Normal);
                    for (int face = 0; face < 6; face++)
                        for (int mip = 0; mip < cube.mipmapCount; mip++)
                        {
                            var bytes = cube.GetPixelData<byte>(mip, (CubemapFace)face);
                            after += bytes.Length;
                            isPacked += Phones.Packed(bytes);
                        }
                    // Or it would be in memory twice, once for scripts to read.
                    var own = new SerializedObject(cube);
                    own.FindProperty("m_IsReadable").boolValue = false;
                    own.ApplyModifiedPropertiesWithoutUndo();
                    now = new Material(was) { name = was.name };
                    now.SetTexture("_Window", cube);
                    done[was] = now;
                }
                pane.sharedMaterial = now;
            }
            Swap(scene, new Renderer[0], done);
            if (done.Count > 0) Phones.Tell("views through doorways", done.Count, after, after, after, isPacked, $"{blank / done.Count:P0} is behind the threshold");
            Debug.Log($"[Udurgh] {done.Count} views through doorways packed for this platform");
        }

        // How steep the bumps are, as a share, below which they go: on the whole, and all but the steepest hundredth.
        private const float Slight = 0.04f, Steepest = 0.15f;

        // Bumps that nobody sees still cost a texture, and a tangent at every corner of whatever wears them.
        private static void Reliefs(Scene scene)
        {
            string Kind(Material m, bool flat) => m.shader.name + " " + string.Join(" ", m.shaderKeywords.Where(k => !flat || k != "_RELIEF").OrderBy(k => k));
            var held = Needs.Held(scene);
            var wearing = scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<Renderer>(true)).ToArray();
            var all = wearing.SelectMany(r => r.sharedMaterials).Where(m => m != null && m.shader != null).Distinct().ToArray();
            // Only what the shader is built for anyway.
            var kinds = new HashSet<string>(all.Where(m => !m.IsKeywordEnabled("_RELIEF")).Select(m => Kind(m, false)));
            var slopes = new Dictionary<string, (float whole, float most)>();
            var flat = new Dictionary<Material, Material>();
            foreach (Material was in all)
            {
                if (!was.IsKeywordEnabled("_RELIEF") || held.Contains(was) || was.shader.name != "Udurgh/Surface" || !kinds.Contains(Kind(was, true))) continue;
                Texture bumps = was.GetTexture("_BumpMap");
                string path = AssetDatabase.GetAssetPath(bumps);
                if (bumps == null || !RoomImport.Sized(path)) continue;
                if (!slopes.TryGetValue(path, out var slope)) slopes[path] = slope = Slope(path);
                float scale = was.GetFloat("_BumpScale");
                if (slope.whole * scale > Slight || slope.most * scale > Steepest) continue;
                var now = new Material(was) { name = was.name };
                now.DisableKeyword("_RELIEF");
                now.SetFloat("_Relief", 0);
                now.SetTexture("_BumpMap", null);
                flat[was] = now;
            }
            if (flat.Count == 0) return;
            long Size(IEnumerable<Material> of) => of.Where(m => m.IsKeywordEnabled("_RELIEF")).Select(m => m.GetTexture("_BumpMap")).OfType<Texture2D>().Distinct().Sum(t => UnityEngine.Profiling.Profiler.GetRuntimeMemorySizeLong(t));
            long before = Size(all), after = Size(all.Where(m => !flat.ContainsKey(m)));
            Swap(scene, wearing, flat);
            Phones.Tell("slight relief", flat.Count, before, after, before, after, $"of {all.Count(m => m.IsKeywordEnabled("_RELIEF"))} materials with bumps, and their tangents");
        }

        private static void Swap(Scene scene, IEnumerable<Renderer> wearing, Dictionary<Material, Material> now)
        {
            foreach (var r in wearing)
            {
                Material[] wears = r.sharedMaterials;
                bool any = false;
                for (int i = 0; i < wears.Length; i++) if (wears[i] != null && now.TryGetValue(wears[i], out Material m)) { wears[i] = m; any = true; }
                if (any) r.sharedMaterials = wears;
            }
            // The SDK keeps a list of every material, and would take the old ones along.
            foreach (var world in scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<VRC.SDKBase.VRC_SceneDescriptor>(true)))
                for (int i = 0; i < world.DynamicMaterials.Count; i++)
                    if (world.DynamicMaterials[i] != null && now.TryGetValue(world.DynamicMaterials[i], out Material m)) world.DynamicMaterials[i] = m;
        }

        // From the file itself, at about the size a headset has it.
        private static (float, float) Slope(string path)
        {
            var steep = (1f, 1f);
            if (!path.EndsWith(".png") && !path.EndsWith(".jpg")) return steep;
            var picture = new Texture2D(2, 2, TextureFormat.RGBA32, false, true);
            if (picture.LoadImage(File.ReadAllBytes(path)))
            {
                Color32[] all = picture.GetPixels32();
                int w = picture.width, h = picture.height, step = Mathf.Max(1, Mathf.Max(w, h) / 256);
                var slopes = new List<float>();
                for (int y = 0; y + step <= h; y += step)
                    for (int x = 0; x + step <= w; x += step)
                    {
                        float r = 0, g = 0;
                        for (int j = 0; j < step; j++)
                            for (int i = 0; i < step; i++) { Color32 c = all[(y + j) * w + x + i]; r += c.r; g += c.g; }
                        slopes.Add(new Vector2(r / (step * step) / 127.5f - 1, g / (step * step) / 127.5f - 1).magnitude);
                    }
                slopes.Sort();
                if (slopes.Count > 0) steep = (Mathf.Sqrt(slopes.Sum(s => s * s) / slopes.Count), slopes[(int)(slopes.Count * 0.99f)]);
            }
            Object.DestroyImmediate(picture);
            return steep;
        }

        // Those were made smaller when they were imported. Here it is only said what that gave, and whether it was done.
        private static void Pictures(Scene scene)
        {
            void Say(string what, IEnumerable<Texture> pictures, int block, int halvings)
            {
                var all = pictures.OfType<Texture2D>().Distinct().ToArray();
                double before = 0, after = 0;
                int old = 0;
                foreach (var t in all)
                {
                    int now = t.format == TextureFormat.ASTC_8x8 ? 8 : t.format == TextureFormat.ASTC_6x6 ? 6 : t.format == TextureFormat.ASTC_10x10 ? 10 : 0;
                    if (now == 0) continue;
                    if (now == 6 || halvings == 0 && now != 8) old++;
                    after += Size(t.width, t.height, now);
                    int w = t.width, h = t.height;
                    if (now >= 8 && halvings > 0 && AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(t)) is TextureImporter own)
                    {
                        // A small one was not halved.
                        own.GetSourceTextureWidthAndHeight(out int fullW, out int fullH);
                        if (Mathf.Max(fullW, fullH) > Mathf.Max(w, h)) { w <<= halvings; h <<= halvings; }
                    }
                    before += Size(w, h, block);
                }
                Phones.Tell(what, all.Length, before, after, before, after, old > 0 ? $"{old} are as they were: Udurgh > Advanced > Import again what phones read" : "");
            }
            double Size(int w, int h, int block) => System.Math.Ceiling(w / (double)block) * System.Math.Ceiling(h / (double)block) * 16 * 4 / 3;
            Say("lightmaps", LightmapSettings.lightmaps.SelectMany(l => new Texture[] { l.lightmapColor, l.lightmapDir }).Where(t => t != null && t != Texture2D.blackTexture), 6, 0);
            Say("normal maps", scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<Renderer>(true)).SelectMany(r => r.sharedMaterials).Distinct()
                .Where(m => m != null && m.HasProperty("_BumpMap")).Select(m => m.GetTexture("_BumpMap")).Where(t => t != null && RoomImport.Sized(AssetDatabase.GetAssetPath(t))), 10, 1);
        }

        public void OnProcessScene(Scene scene, BuildReport report) => Must.Do("what is rounded and left out", () =>
        {
            Phones.Begin();
            Air = 0;
            // Not for playing in the editor.
            if (!Phones.Here && report == null) return;
            Round(scene);
            if (Phones.RoundProbes) Probes();
            if (!Phones.Here)
            {
                if (Phones.BlankDoorways) Hide(scene);
                return;
            }
            Repack(scene);
            if (Phones.FlatRelief) Reliefs(scene);
            Pictures(scene);
            var missing = Rooms();
            var all = scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<Room>(true)).ToArray();
            var gone = all.Where(r => missing.Contains(r.id)).ToArray();
            if (gone.Length == 0) return;
            foreach (Room room in gone)
            {
                foreach (var r in room.GetComponentsInChildren<Renderer>(true))
                {
                    r.lightmapIndex = -1;
                    r.sharedMaterials = new Material[0];
                    GameObjectUtility.SetStaticEditorFlags(r.gameObject, 0);
                }
                foreach (var f in room.GetComponentsInChildren<MeshFilter>(true)) f.sharedMesh = null;
                foreach (var c in room.GetComponentsInChildren<MeshCollider>(true)) c.sharedMesh = null;
                foreach (var a in room.GetComponentsInChildren<AudioSource>(true)) a.clip = null;
            }
            // Its light goes with it, wherever no other room has a share in the same sheet.
            var read = new HashSet<int>(scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<Renderer>(true)).Select(r => r.lightmapIndex));
            var sheets = LightmapSettings.lightmaps;
            int dark = 0;
            for (int i = 0; i < sheets.Length; i++)
            {
                if (read.Contains(i)) continue;
                sheets[i] = new LightmapData { lightmapColor = Texture2D.blackTexture };
                dark++;
            }
            LightmapSettings.lightmaps = sheets;
            Debug.Log($"[Udurgh] this build goes without {string.Join(", ", gone.Select(r => r.id))}, and {dark} of {sheets.Length} lightmaps");
        });
    }
}
