using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using VRC.Core;
using VRC.SDK3.Editor;
using VRC.SDKBase.Editor.Api;

namespace Udurgh.Editor
{
    /// <summary>
    /// Sends the baked world to VRChat the way the SDK's own panel does, with the name, description
    /// and AI disclosure out of world.json instead of typed in. The world stays private.
    /// </summary>
    public static class WorldSend
    {
        public const string Picture = "docs/pictures/thumbnail.png";

        [MenuItem("Udurgh/Send it to VRChat", priority = 40)]
        public static async void Send()
        {
            try
            {
                string what = await Upload();
                Debug.Log("[Udurgh] " + what);
                EditorUtility.DisplayDialog("los petit usagi", what, "Lovely");
            }
            catch (Exception e)
            {
                Debug.LogException(e);
                EditorUtility.DisplayDialog("los petit usagi", e.Message, "Oh");
            }
        }

        /// <summary>
        /// Builds what would be sent, for whichever platform the editor is on, and says how big it is.
        /// Needs no account, so anybody can find out whether their change still builds.
        /// </summary>
        [MenuItem("Udurgh/Check that it builds", priority = 39)]
        public static void Check() => Debug.Log("[Udurgh] " + TryBuild());

        // What VRCSdkControlPanelWorldBuilder.Build does, less the panel; after wirenook-world's WorldChecks.
        public static string TryBuild()
        {
            if (EditorSceneManager.GetActiveScene().path != WorldTools.Scene) EditorSceneManager.OpenScene(WorldTools.Scene);
            const System.Reflection.BindingFlags inside = System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public;
            System.Reflection.MethodInfo Sdk(string name) => typeof(VRC.SDKBase.Editor.VRC_SdkBuilder).GetMethods(inside).First(m => m.Name == name);
            string bundle = null, wrong = null;
            Fogged();
            Must.Begin();
            if (!VRC.SDKBase.Editor.BuildPipeline.VRCBuildPipelineCallbacks.OnVRCSDKBuildRequested(VRC.SDKBase.Editor.BuildPipeline.VRCSDKRequestedBuildType.Scene))
                throw new InvalidOperationException("The SDK refused to build; the console says why.");
            var kind = AppDomain.CurrentDomain.GetAssemblies().Where(a => a.GetName().Name.StartsWith("VRC")).SelectMany(a => a.GetTypes()).First(t => t.Name == "ISDKWorldBuilder");
            Sdk("SetCurrentBuilder").MakeGenericMethod(kind).Invoke(null, null);
            Sdk("ClearCallbacks").Invoke(null, null);
            Sdk("RegisterBuildSuccessCallback").Invoke(null, new object[] { new EventHandler<(string, string)>((_, made) => bundle = made.Item1) });
            Sdk("RegisterBuildErrorCallback").Invoke(null, new object[] { new EventHandler<string>((_, error) => wrong = error) });
            VRC.SDKBase.Editor.VRC_SdkBuilder.shouldBuildUnityPackage = false;
            bool done = VRC.SDKBase.Editor.VRC_SdkBuilder.RunExportSceneResource();
            Sdk("ClearCallbacks").Invoke(null, null);
            if (!done || bundle == null) throw new InvalidOperationException("It does not build: " + (wrong ?? "the console says why."));
            Must.End();
            return $"It builds: {new FileInfo(bundle).Length / 1048576f:0.0} MB to download on {EditorUserBuildSettings.activeBuildTarget}. {bundle}";
        }

        // The scene's fog is what tells Unity to keep fog in the shaders. Without it no room has any, except in the
        // doors' pictures, which are drawn here.
        private static void Fogged()
        {
            if (RenderSettings.fog && RenderSettings.fogMode == FogMode.ExponentialSquared) return;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene());
        }

        /// <summary>The same without a dialog at the end. The SDK still asks whoever sends it about their rights to it.</summary>
        public static async Task<string> Upload()
        {
            if (!File.Exists(WorldTools.Scene) || !Directory.Exists(WorldTools.Scene.Replace(".unity", "")))
                throw new InvalidOperationException("There is no baked world yet. docs/BAKING.md says how to get one.");
            if (EditorSceneManager.GetActiveScene().path != WorldTools.Scene)
            {
                if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return "Not sent.";
                EditorSceneManager.OpenScene(WorldTools.Scene);
            }
            Fogged();
            var settings = JObject.Parse(File.ReadAllText(WorldTools.Settings));
            string id = (string)settings["world"];
            var pipeline = UnityEngine.Object.FindObjectOfType<PipelineManager>();
            if (string.IsNullOrEmpty(id) || pipeline == null || (!string.IsNullOrEmpty(pipeline.blueprintId) && pipeline.blueprintId != id))
                throw new InvalidOperationException("The scene and world.json disagree about the world's id. Put the world together again.");

            EditorApplication.ExecuteMenuItem("VRChat SDK/Show Control Panel");
            IVRCSdkWorldBuilderApi builder = null;
            for (int i = 0; i < 60 && !(APIUser.IsLoggedIn && VRCSdkControlPanel.TryGetBuilder(out builder)); i++) await Task.Delay(500);
            if (!APIUser.IsLoggedIn) throw new InvalidOperationException("Sign in to VRChat in the SDK's panel, which is open now, and send it again.");
            if (builder == null) throw new InvalidOperationException("Open the Builder tab of the SDK's panel and send it again.");

            // The panel blanks an id it does not find among the account's worlds, and again when one appears that it
            // has not looked up. So put ours back and tell the panel it knows.
            if (pipeline.blueprintId != id)
            {
                pipeline.blueprintId = id;
                EditorUtility.SetDirty(pipeline);
                builder.GetType().GetField("_lastBlueprintId", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance)?.SetValue(builder, id);
            }

            var world = new VRCWorld();
            bool there = false;
            try
            {
                world = await VRCApi.GetWorld(id, true);
                there = !string.IsNullOrEmpty(world.ID);
            }
            catch (ApiErrorException e) when (e.StatusCode == System.Net.HttpStatusCode.NotFound) { }
            if (there && world.AuthorId != APIUser.CurrentUser.id)
                throw new InvalidOperationException("That world belongs to another account. Only its owner can send it.");

            world.Name = (string)settings["name"];
            world.Description = (string)settings["description"];
            world.Tags = (world.Tags ?? new List<string>()).Where(t => !t.StartsWith("ai_") && !t.StartsWith("author_tag_"))
                .Concat(settings["ai"].Select(t => (string)t)).Concat(settings["tags"].Select(t => "author_tag_" + (string)t)).ToList();
            world.AiDisclosure = (string)settings["ai_says"];
            world.Capacity = (int)settings["capacity"];
            world.RecommendedCapacity = (int)settings["recommended"];
            world.UdonProducts = world.UdonProducts ?? new List<string>();
            world.PreviewYoutubeId = world.PreviewYoutubeId ?? "";
            // What the page says goes first: a new build does not carry it.
            if (there) await VRCApi.UpdateWorldInfo(id, world);
            else world.ID = null;
            using (var halt = new System.Threading.CancellationTokenSource())
            {
                Must.Begin(halt.Cancel);
                try { await builder.BuildAndUpload(world, null, there ? null : Path.GetFullPath(Picture), halt.Token); }
                // What failed says more than that it was stopped.
                catch when (halt.IsCancellationRequested) { }
                Must.End();
            }
            world = await VRCApi.GetWorld(id, true);
            return $"{(there ? "Updated" : "Made")} {world.Name}, version {world.Version}, {world.ReleaseStatus}: https://vrchat.com/home/world/{id}";
        }
    }
}
