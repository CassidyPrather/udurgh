using System.IO;
using System.Reflection;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using VRCLightVolumes;

namespace Udurgh.Editor
{
    /// <summary>One room by itself in an unsaved scene, with a quick bake: to look at, not to ship.</summary>
    public static class RoomPreview
    {
        [MenuItem("Udurgh/Preview the selected room", priority = 3)]
        public static void Selected()
        {
            string path = AssetDatabase.GetAssetPath(Selection.activeObject);
            if (!path.StartsWith(RoomTools.Rooms)) throw new System.Exception("Select a room's folder, or anything in it.");
            Open(path.Substring(RoomTools.Rooms.Length).Split('/')[0], true, 8);
        }

        public static void Open(string id, bool bake, float texels)
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{RoomTools.Rooms}{id}/{id}.prefab");
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            var room = go.GetComponent<Room>();
            Dark();
            room.Air();
            AddVolume(room, 1.5f);
            if (!bake) return;
            Directory.CreateDirectory("Assets/Udurgh/World");
            EditorSceneManager.SaveScene(scene, "Assets/Udurgh/World/_Preview.unity");
            Lightmapping.lightingSettings = Settings(texels, false);
            Lightmapping.BakeAsync();
        }

        public static void Dark()
        {
            RenderSettings.skybox = null;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = Color.black;
            RenderSettings.fog = true; // see Room.Air
            RenderSettings.fogDensity = 0;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.defaultReflectionMode = UnityEngine.Rendering.DefaultReflectionMode.Custom;
            RenderSettings.customReflectionTexture = null;
        }

        private const float Hard = 0.01f; // metres; a room's walls are often no further than this inside its box

        public static LightVolumeInstance AddVolume(Room room, float perMetre)
        {
            // Under the sky the box ends in the middle of the sea or a field, and its light would end there in a line.
            string rig = RoomTools.Rooms + room.id + "/Generated/" + room.id + ".rig.json";
            float edge = File.Exists(rig) ? (float?)JObject.Parse(File.ReadAllText(rig))["air"]?["edge"] ?? Hard : Hard;
            var go = new GameObject("Light volume " + room.id);
            go.transform.SetPositionAndRotation(room.transform.TransformPoint(room.boundsCenter), room.transform.rotation);
            go.transform.localScale = room.boundsSize;
            var volume = Udon.Add<LightVolumeInstance>(go, v =>
            {
                v.Bake = true;
                v.AdaptiveResolution = true;
                v.VoxelsPerUnit = perMetre;
                v.SmoothBlending = edge;
            });
            LightVolumeTools.Recalculate(volume);
            LightVolumeTools.ApplyRuntimeState(volume, false);
            Onboard(go);
            Udon.Apply(volume);
            return volume;
        }

        /// <summary>Packs the baked volumes for the shaders. Light Volumes does this from its inspector, not after a scripted bake.</summary>
        /// <remarks>It works a little each editor update and saves later still, so what needs the atlas goes in `then`.</remarks>
        public static void Atlas(System.Action<bool> then)
        {
            var manager = Object.FindObjectOfType<LightVolumeManager>();
            if (manager == null)
            {
                then(false);
                return;
            }
            manager.LightVolumeAtlasBase = null; // or the last bake's would pass for this one's
            manager.LightVolumeAtlas = null;
            manager.GenerateAtlas();
            double late = EditorApplication.timeSinceStartup + 600;
            void Wait()
            {
                bool packed = manager != null && manager.LightVolumeAtlasBase != null && AssetDatabase.Contains(manager.LightVolumeAtlasBase);
                if (!packed && manager != null && EditorApplication.timeSinceStartup < late) return;
                EditorApplication.update -= Wait;
                if (packed) Udon.Apply(manager);
                then(packed);
            }
            EditorApplication.update += Wait;
        }

        /// <summary>Has Light Volumes find everything of its own under an object, as its menu does.</summary>
        public static LightVolumeManager Onboard(GameObject go)
        {
            var setup = typeof(LightVolumeTools).Assembly.GetType("VRCLightVolumes.LightVolumeSceneSetup");
            var args = new object[] { go, null, false };
            setup.GetMethod("OnboardHierarchy", BindingFlags.Static | BindingFlags.NonPublic).Invoke(null, args);
            var manager = (LightVolumeManager)args[1];
            if (manager != null) manager.SharpBounds = false; // or no edge of AddVolume's is a soft one
            return manager;
        }

        public static LightingSettings Settings(float texels, bool final)
        {
            return new LightingSettings
            {
                name = final ? "final" : "preview",
                bakedGI = true,
                realtimeGI = false,
                lightmapper = LightingSettings.Lightmapper.ProgressiveGPU,
                lightmapResolution = texels,
                lightmapPadding = 3,
                lightmapMaxSize = final ? 2048 : 1024,
                lightmapCompression = LightmapCompression.NormalQuality,
                directionalityMode = final ? LightmapsMode.CombinedDirectional : LightmapsMode.NonDirectional,
                mixedBakeMode = MixedLightingMode.IndirectOnly,
                directSampleCount = final ? 48 : 24,
                indirectSampleCount = final ? 320 : 128,
                environmentSampleCount = final ? 64 : 16,
                maxBounces = final ? 3 : 2,
                filteringMode = LightingSettings.FilterMode.Auto,
                ao = true,
                aoMaxDistance = 0.6f,
                aoExponentIndirect = 1.2f,
                aoExponentDirect = 0.2f,
                lightProbeSampleCountMultiplier = 4,
            };
        }
    }
}
