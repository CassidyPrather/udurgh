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

        // The light volumes cannot be compressed as pictures are, and the last digits of them are noise, which does not pack.
        // Without half of each number's digits, 3% at most, they take half the room.
        private static void Round(Scene scene)
        {
            var manager = scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<VRCLightVolumes.LightVolumeManager>(true)).FirstOrDefault();
            if (manager == null || !(manager.LightVolumeAtlas is Texture3D fine) || fine.format != TextureFormat.RGBAHalf) return;
            var round = Object.Instantiate(fine);
            round.name = fine.name + " rounded";
            var numbers = round.GetPixelData<ushort>(0);
            const int digits = 5;
            for (int i = 0; i < numbers.Length; i++)
            {
                int n = (numbers[i] + (1 << (digits - 1))) >> digits << digits;
                if ((n & 0x7fff) < 0x7c00) numbers[i] = (ushort)n; // not past the greatest there is
            }
            round.Apply(false, true);
            manager.LightVolumeAtlasBase = round;
            manager.LightVolumeAtlas = round;
            Udon.Apply(manager);
        }

        // What is seen through the doorways is kept as a PC reads it. These cannot, and would unpack it to four times the size.
        private static void Repack(Scene scene)
        {
            var done = new Dictionary<Material, Material>();
            foreach (var pane in scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<MeshRenderer>(true)))
            {
                Material was = pane.sharedMaterial;
                if (was == null || !was.HasProperty("_Window") || !(was.GetTexture("_Window") is Cubemap far) || far.format != TextureFormat.BC6H) continue;
                if (!done.TryGetValue(was, out Material now))
                {
                    var cube = new Cubemap(far.width, TextureFormat.RGBAHalf, true) { name = far.name, filterMode = far.filterMode, wrapMode = far.wrapMode };
                    for (int face = 0; face < 6; face++) cube.SetPixels(far.GetPixels((CubemapFace)face), (CubemapFace)face);
                    cube.Apply(true);
                    EditorUtility.CompressCubemapTexture(cube, TextureFormat.ASTC_HDR_6x6, UnityEditor.TextureCompressionQuality.Normal);
                    now = new Material(was) { name = was.name };
                    now.SetTexture("_Window", cube);
                    done[was] = now;
                }
                pane.sharedMaterial = now;
            }
            // The SDK keeps a list of every material, and would take the old ones along.
            foreach (var world in scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<VRC.SDKBase.VRC_SceneDescriptor>(true)))
                for (int i = 0; i < world.DynamicMaterials.Count; i++)
                    if (world.DynamicMaterials[i] != null && done.TryGetValue(world.DynamicMaterials[i], out Material now)) world.DynamicMaterials[i] = now;
            Debug.Log($"[Udurgh] {done.Count} views through doorways packed for this platform");
        }

        public void OnProcessScene(Scene scene, BuildReport report)
        {
            if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android && EditorUserBuildSettings.activeBuildTarget != BuildTarget.iOS) return;
            Round(scene);
            Repack(scene);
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
        }
    }
}
