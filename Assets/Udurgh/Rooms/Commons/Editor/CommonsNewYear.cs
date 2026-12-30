using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Udurgh.Editor
{
    public static partial class CommonsNewYear
    {
        private const string Id = "NewYear2027";
        private const string Folder = "Assets/Udurgh/Rooms/" + Id;
        private const string Prefab = Folder + "/" + Id + ".prefab";
        private const string WinterPrefab = "Assets/Udurgh/Rooms/Winter/Winter.prefab";

        [MenuItem("Udurgh/Advanced/Install Commons New Year centerpiece")]
        public static void Install()
        {
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.path != WorldTools.Scene)
            {
                if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
                scene = EditorSceneManager.OpenScene(WorldTools.Scene);
            }
            if (scene.isDirty) throw new InvalidOperationException("Save the world scene before installing the centerpiece.");
            if (EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Exit Play Mode before installing the centerpiece.");

            var director = Object.FindObjectOfType<RoomDirector>(true);
            Room commons = director.rooms.Single(room => room.id == "Commons");
            Room old = Object.FindObjectsOfType<Room>(true).Single(room =>
            {
                string source = PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(room.gameObject);
                return source == WinterPrefab || source == Prefab;
            });
            if (!commons.also.Contains(old.visual)) throw new InvalidOperationException("The old centerpiece is not owned by Commons.");

            Udon.MakePrograms();
            if (!Application.isBatchMode)
            {
                UdonSharpEditor.UdonSharpEditorUtility.ResetAssemblyCaches();
                UdonSharp.Compiler.UdonSharpCompilerV1.CompileSync(new UdonSharp.Compiler.UdonSharpCompileOptions { IsEditorBuild = true });
            }
            // Or the prefab's new shape would be put on the old piece, and what points at its parts would point at nothing.
            PrefabUtility.UnpackPrefabInstance(PrefabUtility.GetOutermostPrefabInstanceRoot(old.gameObject), PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            BuildPrefab();
            // Saving a prefab can reload instance objects. Resolve the current instance before changing its wiring.
            commons = director.rooms.Single(room => room.id == "Commons");
            var replacement = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Prefab), scene);
            replacement.transform.SetPositionAndRotation(old.transform.position, old.transform.rotation);
            int benches = replacement.GetComponentsInChildren<Seat>(true).Length;
            if (benches != 12) throw new InvalidOperationException($"Expected 12 bench seats, got {benches}.");
            ReplaceReferences(director, commons, old, replacement.GetComponent<Room>());
            Object.DestroyImmediate(old.gameObject);

            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene)) throw new IOException("Could not save the updated Commons scene.");
            string settings = File.ReadAllText(WorldTools.Settings);
            const string winter = "\"centre\": \"Winter\"";
            if (settings.Contains(winter)) File.WriteAllText(WorldTools.Settings, settings.Replace(winter, "\"centre\": \"" + Id + "\""));
            Debug.Log($"[Udurgh] Commons installed {Id}: three clocks with a ball to drop each, rotating sculpture, {benches} seats, fairy lights and fireworks.");
        }

        private static T[] Keep<T>(IEnumerable<T> values, Transform old) where T : Component =>
            values.Where(value => value == null || !value.transform.IsChildOf(old)).ToArray();

        private static void ReplaceReferences(RoomDirector director, Room commons, Room old, Room replacement)
        {
            Transform retired = old.transform;
            commons.also = commons.also.Select(item => item == old.visual ? replacement.visual : item).ToArray();
            commons.ears = Keep(commons.ears, retired);
            commons.mouths = Keep(commons.mouths, retired);
            commons.props = Keep(commons.props, retired);
            Udon.Apply(commons);

            var things = Keep(director.things, retired);
            if (things.Length != director.things.Length)
            {
                director.things = things;
                Udon.Apply(director);
            }

            var comfort = Object.FindObjectOfType<Comforts>(true);
            if (comfort != null)
            {
                comfort.furniture = comfort.furniture.Where(item => item == null || !item.transform.IsChildOf(retired))
                    .Concat(replacement.GetComponentsInChildren<MeshCollider>(true).Select(collider => collider.gameObject)).ToArray();
                comfort.seats = Keep(comfort.seats, retired)
                    .Concat(replacement.GetComponentsInChildren<Seat>(true).Select(seat => (Collider)seat.GetComponent<BoxCollider>())).ToArray();
                comfort.loops = Keep(comfort.loops, retired);
                Udon.Apply(comfort);
            }

            var ears = Object.FindObjectOfType<Earshot>(true);
            if (ears == null) return;
            var keep = new List<int>();
            for (int i = 0; i < ears.loops.Length; i++)
            {
                if (ears.loops[i] == null || !ears.loops[i].transform.IsChildOf(retired)) keep.Add(i);
                else if (ears.doubles[i] != null) Object.DestroyImmediate(ears.doubles[i].gameObject);
            }
            ears.loops = keep.Select(i => ears.loops[i]).ToArray();
            ears.doubles = keep.Select(i => ears.doubles[i]).ToArray();
            ears.rooms = keep.Select(i => ears.rooms[i]).ToArray();
            Udon.Apply(ears);
        }

        /// <summary>Art/rooms/NewYear2027.py makes all that keeps still. This is that, dressed: its reflections, the clocks,
        /// the drop and the fireworks.</summary>
        private static void BuildPrefab()
        {
            RoomTools.Build(Id);
            var made = AssetDatabase.LoadAssetAtPath<GameObject>(Folder + "/Generated/" + Id + ".prefab");
            var root = (GameObject)PrefabUtility.InstantiatePrefab(made);
            try
            {
                Transform visual = root.transform.Find("Visual");
                Transform rotor = visual.Find("year");
                if (rotor == null || Zones.Any(zone => visual.Find(zone.ball) == null)) throw new InvalidOperationException(Id + " was built without its year or one of its balls.");
                Wear(visual);

                var middle = Child(root.transform, "box", new Vector3(0, .81f, 0)).gameObject.AddComponent<CapsuleCollider>();
                middle.radius = 1.06f;
                middle.height = 1.8f;
                // As the world has it before anybody touches the comfort switches.
                foreach (MeshCollider solid in root.GetComponentsInChildren<MeshCollider>(true)) solid.gameObject.layer = LayerMask.NameToLayer("Walkthrough");
                foreach (Seat seat in root.GetComponentsInChildren<Seat>(true)) seat.GetComponent<BoxCollider>().enabled = false;

                ParticleSystem[] fireworks = Fireworks(visual);
                var score = Bangs(visual);
                for (int i = 0; i < Zones.Length; i++)
                {
                    var zone = Zones[i];
                    Quaternion around = Quaternion.Euler(0, 120 * i, 0);
                    Transform dial = Child(visual, "Dial " + (i + 1), around * new Vector3(0, 1.61f, .982f));
                    dial.localRotation = around * Quaternion.Euler(0, 180, 0);
                    Label(dial, zone.name, .242f, .13f, zone.color);
                    TextMeshPro face = Label(dial, PreviewTime(zone.after), -.02f, .235f, "#F7E1BC");
                    Label(dial, zone.word, -.295f, .086f, "#C0B092");
                    Udon.Add<CommonsNewYearCountdown>(dial.gameObject, timer =>
                    {
                        timer.hoursAfterUtc = zone.after;
                        timer.displays = new[] { face };
                        timer.rotor = i == 0 ? rotor : null; // one of them is enough to turn the year
                        timer.degreesPerSecond = 7.5f;
                        timer.fireworks = fireworks;
                        timer.voice = score.voice;
                        timer.bangs = score.clips;
                        timer.bangAt = score.at;
                        timer.bangLoud = score.loud;
                        timer.ball = visual.Find(zone.ball);
                        timer.ballTop = BallTop;
                        timer.ballBottom = BallBottom;
                    });
                }
                PrefabUtility.SaveAsPrefabAsset(root, Prefab);
                AssetDatabase.SaveAssets();
            }
            finally { Object.DestroyImmediate(root); }
        }

        /// <summary>Swaps the room's plain materials for ones that reflect the room they are in.</summary>
        private static void Wear(Transform visual)
        {
            Material stone = Finish("Dark limestone", "Udurgh/Surface", "#C4AD8B", .28f, 0, "#6D5C43");
            stone.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture>("Assets/Udurgh/Shared/Textures/terrazzo_c.jpg"));
            stone.SetFloat("_TileMetres", 1.1f);
            stone.SetFloat("_WorldUV", 1);
            stone.EnableKeyword("_WORLD_UV");
            EditorUtility.SetDirty(stone);
            var finishes = new Dictionary<string, Material>
            {
                ["ny_stone"] = stone,
                ["ny_brass"] = Finish("Satin brass", "Mochie/Standard Lite", "#E6BD72", .66f, .95f),
                ["ny_enamel"] = Finish("Petrol enamel", "Udurgh/Surface", "#1B303D", .35f, .05f, "#0A1820"),
                ["ny_inlay"] = Finish("Champagne inlay", "Udurgh/Surface", "#E5BF80", .25f, 0, "#B8884E"),
                ["ny_jade"] = Finish("Jade glass bulbs", "Udurgh/Surface", "#66C9AE", .67f, 0, "#48A496"),
                ["ny_glass"] = PetrolGlass(),
                ["ny_gold"] = Mochie("Drop gold", "#C9AB50", .7f, .68f, "#3B290A"),
                ["ny_wire"] = Mochie("Fairy wire", "#2A2119", .45f, .6f),
                ["ny_fairy_warm"] = Mochie("Fairy champagne", "#FFE2AE", .2f, 0, "#FFDCA0"),
                ["ny_fairy_jade"] = Mochie("Fairy jade", "#9BE8D0", .2f, 0, "#8FE6CB"),
                ["ny_ball"] = Mochie("Placeholder ball", "#E9D3A6", .8f, .85f, "#5E4C30"),
                ["ny_rose"] = Finish("Coral glass", "Udurgh/Surface", "#E0705F", .67f, 0, "#B04A3C"),
            };
            foreach (MeshRenderer renderer in visual.GetComponentsInChildren<MeshRenderer>(true))
            {
                renderer.sharedMaterials = renderer.sharedMaterials
                    .Select(plain => plain != null && finishes.TryGetValue(plain.name, out Material finish) ? finish : plain).ToArray();
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                renderer.receiveGI = ReceiveGI.LightProbes;
                renderer.lightProbeUsage = LightProbeUsage.BlendProbes;
                renderer.probeAnchor = visual;
                GameObjectUtility.SetStaticEditorFlags(renderer.gameObject, 0);
            }
        }

        private static Transform Child(Transform parent, string name, Vector3 position)
        {
            var child = new GameObject(name).transform;
            child.SetParent(parent, false);
            child.localPosition = position;
            return child;
        }

        private static string PreviewTime(int hoursAfterUtc)
        {
            var left = new DateTime(2027, 1, 1, hoursAfterUtc, 0, 0, DateTimeKind.Utc) - DateTime.UtcNow;
            if (left.TotalSeconds <= 0) return "HAPPY 2027";
            string time = left.ToString(@"hh\:mm\:ss");
            return left.Days > 0 ? $"{left.Days}d {time}" : time;
        }

        private static TextMeshPro Label(Transform parent, string value, float y, float size, string color)
        {
            Transform item = Child(parent, value, new Vector3(0, y, 0));
            item.localScale = Vector3.one * .1f;
            var label = item.gameObject.AddComponent<TextMeshPro>();
            label.font = TMP_Settings.defaultFontAsset;
            label.rectTransform.sizeDelta = new Vector2(15, 4);
            label.fontSize = size * 100;
            label.alignment = TextAlignmentOptions.Center;
            label.enableWordWrapping = false;
            label.overflowMode = TextOverflowModes.Overflow;
            label.color = ColorOf(color);
            label.text = value;
            label.renderer.shadowCastingMode = ShadowCastingMode.Off;
            label.renderer.receiveShadows = false;
            return label;
        }

        private static Color ColorOf(string value) => ColorUtility.TryParseHtmlString(value, out Color color) ? color : Color.white;

        private static Material Finish(string name, string shaderName, string color, float smooth, float metal, string emission = null)
        {
            string path = Folder + "/" + name + ".mat";
            Shader shader = Shader.Find(shaderName);
            if (shader == null) throw new InvalidOperationException("Missing shader " + shaderName);
            Material material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(shader) { name = name };
                AssetDatabase.CreateAsset(material, path);
            }
            material.SetColor("_Color", ColorOf(color));
            if (shaderName.StartsWith("Mochie/", StringComparison.Ordinal))
            {
                material.SetFloat("_MetallicStrength", metal);
                material.SetFloat("_RoughnessStrength", 1 - smooth);
                material.EnableKeyword("_REFLECTIONS_ON");
                // It moves, so its light is the volumes': without this a metal has no highlight and looks like brown paint.
                material.SetFloat("_LightVolumeSpecularity", metal > .5f ? 1 : 0);
                material.SetShaderPassEnabled("ForwardAdd", false);
            }
            else
            {
                if (material.HasProperty("_Glossiness")) material.SetFloat("_Glossiness", smooth);
                if (material.HasProperty("_Metallic")) material.SetFloat("_Metallic", metal);
                if (emission != null) material.SetColor("_EmissionColor", ColorOf(emission) * .82f);
            }
            EditorUtility.SetDirty(material);
            return material;
        }
    }
}
