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
            BuildPrefab();
            // Saving a prefab can reload instance objects. Resolve the current instance before changing its wiring.
            commons = director.rooms.Single(room => room.id == "Commons");
            var replacement = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Prefab), scene);
            replacement.transform.SetPositionAndRotation(old.transform.position, old.transform.rotation);
            int benches = replacement.GetComponentsInChildren<Seat>(true).Length;
            if (benches != 12) throw new InvalidOperationException($"Expected 12 bench seats, got {benches}.");
            ReplaceReferences(director, commons, old, replacement.GetComponent<Room>());
            Object.DestroyImmediate(old.gameObject);
            PutStatueOnDrop();

            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene)) throw new IOException("Could not save the updated Commons scene.");
            string settings = File.ReadAllText(WorldTools.Settings);
            const string winter = "\"centre\": \"Winter\"";
            if (settings.Contains(winter)) File.WriteAllText(WorldTools.Settings, settings.Replace(winter, "\"centre\": \"" + Id + "\""));
            Debug.Log($"[Udurgh] Commons installed {Id}: three countdown faces, rotating sculpture, {benches} seats, fairy lights, a ball to drop and fireworks.");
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

        private static void BuildPrefab()
        {
            var root = new GameObject(Id);
            try
            {
                Transform visual = Child(root.transform, "Visual", Vector3.zero);
                Transform rotor = Child(visual, "2027 sculpture", new Vector3(0, 3.03f, 0));
                Udon.Add<Room>(root, value =>
                {
                    value.id = Id;
                    value.visual = visual.gameObject;
                    value.spawn = Child(root.transform, "Anchor", Vector3.zero);
                });
                var collider = Child(root.transform, "box", new Vector3(0, .81f, 0)).gameObject.AddComponent<CapsuleCollider>();
                collider.radius = 1.06f;
                collider.height = 1.8f;

                Material brass = Finish("Satin brass", "Mochie/Standard Lite", "#B98C52", .38f, .28f);
                Material enamel = Finish("Petrol enamel", "Udurgh/Surface", "#1B303D", .35f, .05f, "#0A1820");
                Material stone = Finish("Dark limestone", "Udurgh/Surface", "#C4AD8B", .28f, 0, "#6D5C43");
                stone.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture>("Assets/Udurgh/Shared/Textures/terrazzo_c.jpg"));
                stone.SetFloat("_TileMetres", 1.1f);
                stone.SetFloat("_WorldUV", 1);
                stone.EnableKeyword("_WORLD_UV");
                EditorUtility.SetDirty(stone);
                Material glow = Finish("Champagne inlay", "Udurgh/Surface", "#E5BF80", .25f, 0, "#B8884E");

                var stand = new List<(Mesh, Matrix4x4, Material)>();
                var crown = new List<(Mesh, Matrix4x4, Material)>();
                Mesh cylinder = Primitive(PrimitiveType.Cylinder);
                Mesh box = Primitive(PrimitiveType.Cube);
                void Part(List<(Mesh, Matrix4x4, Material)> group, Mesh mesh, Material material, Vector3 position, Vector3 scale, Quaternion? rotation = null)
                {
                    group.Add((mesh, Matrix4x4.TRS(position, rotation ?? Quaternion.identity, scale), material));
                }
                void Tier(float y, float radius, float height, Material material) =>
                    Part(stand, cylinder, material, new Vector3(0, y, 0), new Vector3(radius * 2, height * .5f, radius * 2));
                Tier(.016f, 2.24f, .032f, stone);
                Tier(.014f, 2.27f, .026f, brass);
                Tier(.10f, 1.33f, .20f, stone);
                Tier(.22f, 1.24f, .055f, brass);
                Tier(.43f, 1.02f, .10f, brass);
                Material glass = PetrolGlass();
                stand.Add((GlassBody(), Matrix4x4.identity, glass));
                Tier(2.14f, 1.12f, .055f, brass);
                Tier(2.29f, .91f, .035f, glow);
                Tier(2.40f, .50f, .19f, brass);
                for (int i = 0; i < 12; i++)
                {
                    Quaternion around = Quaternion.Euler(0, 30 * i, 0);
                    Part(stand, box, brass, around * new Vector3(0, .81f, .775f), new Vector3(.04f, .65f, .045f), around);
                }

                var faces = new TextMeshPro[3];
                for (int i = 0; i < faces.Length; i++)
                {
                    Quaternion around = Quaternion.Euler(0, 120 * i, 0);
                    void Panel(Mesh mesh, Material material, Vector3 position, Vector3 scale) =>
                        Part(stand, mesh, material, around * position, scale, around);
                    Panel(box, brass, new Vector3(0, 1.61f, .85f), new Vector3(1.69f, .91f, .18f));
                    Panel(box, enamel, new Vector3(0, 1.61f, .947f), new Vector3(1.59f, .81f, .037f));
                    Panel(box, glow, new Vector3(0, 1.385f, .972f), new Vector3(1.46f, .013f, .012f));
                    Transform dial = Child(visual, "Dial " + (i + 1), around * new Vector3(0, 1.61f, .982f));
                    dial.localRotation = around * Quaternion.Euler(0, 180, 0);
                    Label(dial, "2027", .242f, .16f, "#F1CA92");
                    faces[i] = Label(dial, PreviewTime(), -.02f, .235f, "#F7E1BC");
                    Label(dial, "MIDNIGHT UTC", -.295f, .086f, "#C0B092");
                }

                Sculpt(crown, brass, enamel, glow, box);
                FestivalLights(stand, brass, glow, box);
                RestoreBenches(root.transform, visual);
                ParticleSystem[] fireworks = Fireworks(visual);
                FairyLights(visual, stand, brass, box);
                Pole(visual, stand, glass, glow);
                Transform ball = BallDrop(visual);

                SaveGeometry(visual, "Medallion and pedestal", stand);
                SaveGeometry(rotor, "Sculpted numerals", crown);
                Udon.Add<CommonsNewYearCountdown>(visual.gameObject, timer =>
                {
                    timer.displays = faces;
                    timer.rotor = rotor;
                    timer.degreesPerSecond = 7.5f;
                    timer.fireworks = fireworks;
                    timer.ball = ball;
                    timer.ballTop = BallTop;
                    timer.ballBottom = BallBottom;
                });
                PrefabUtility.SaveAsPrefabAsset(root, Prefab);
                AssetDatabase.SaveAssets();
                foreach (Mesh mesh in crown.Concat(stand).Select(part => part.Item1).Distinct())
                    if (!EditorUtility.IsPersistent(mesh)) Object.DestroyImmediate(mesh);
            }
            finally { Object.DestroyImmediate(root); }
        }

        private static Transform Child(Transform parent, string name, Vector3 position)
        {
            var child = new GameObject(name).transform;
            child.SetParent(parent, false);
            child.localPosition = position;
            return child;
        }

        private static string PreviewTime()
        {
            var left = new DateTime(2027, 1, 1, 0, 0, 0, DateTimeKind.Utc) - DateTime.UtcNow;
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

        private static Mesh Primitive(PrimitiveType shape)
        {
            var temporary = GameObject.CreatePrimitive(shape);
            Mesh mesh = temporary.GetComponent<MeshFilter>().sharedMesh;
            Object.DestroyImmediate(temporary);
            return mesh;
        }

        private static void SaveGeometry(Transform parent, string group, List<(Mesh, Matrix4x4, Material)> parts)
        {
            foreach (var surfaces in parts.GroupBy(part => part.Item3))
            {
                Material material = surfaces.Key;
                string name = group + " " + material.name;
                string path = Folder + "/" + name + ".asset";
                var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
                bool isNew = mesh == null;
                if (isNew) mesh = new Mesh { name = name };
                else mesh.Clear();
                mesh.CombineMeshes(surfaces.Select(part => new CombineInstance { mesh = part.Item1, transform = part.Item2 }).ToArray());
                mesh.colors32 = Enumerable.Repeat(new Color32(255, 255, 255, 255), mesh.vertexCount).ToArray();
                if (isNew) AssetDatabase.CreateAsset(mesh, path);
                else EditorUtility.SetDirty(mesh);
                AssetDatabase.SaveAssetIfDirty(mesh);
                var geometry = Child(parent, name, Vector3.zero).gameObject;
                geometry.AddComponent<MeshFilter>().sharedMesh = mesh;
                var renderer = geometry.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = material;
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                renderer.lightProbeUsage = LightProbeUsage.BlendProbes;
                renderer.probeAnchor = parent;
            }
        }

    }
}
