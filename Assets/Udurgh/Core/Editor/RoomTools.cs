using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// Turns Rooms/&lt;Id&gt;/Generated/&lt;Id&gt;.fbx and .rig.json into Generated/&lt;Id&gt;.prefab, and keeps
    /// Rooms/&lt;Id&gt;/&lt;Id&gt;.prefab, a variant of it, for people. The first is overwritten every time; the
    /// second is made once and then belongs to whoever edits it.
    /// </summary>
    public static class RoomTools
    {
        public const string Rooms = "Assets/Udurgh/Rooms/";
        // No occlusion culling. A room sleeps when nobody is near it, so there was next to nothing left to save (2% at best),
        // and it made things vanish from single spots.
        private const StaticEditorFlags Still = StaticEditorFlags.BatchingStatic | StaticEditorFlags.ReflectionProbeStatic;

        [MenuItem("Udurgh/Build all rooms", priority = 1)]
        public static void BuildAll()
        {
            Udon.MakePrograms();
            Palette();
            foreach (string id in Ids()) Build(id);
        }

        [MenuItem("Udurgh/Build the selected room", priority = 2)]
        public static void BuildSelected()
        {
            string path = AssetDatabase.GetAssetPath(Selection.activeObject);
            if (!path.StartsWith(Rooms)) throw new Exception("Select a room's folder, or anything in it.");
            Udon.MakePrograms();
            Build(path.Substring(Rooms.Length).Split('/')[0]);
        }

        public static IEnumerable<string> Ids() =>
            Directory.GetDirectories(Rooms).Select(Path.GetFileName)
                .Where(id => !id.StartsWith("_") && File.Exists($"{Rooms}{id}/Generated/{id}.rig.json")).OrderBy(id => id);

        /// <summary>Shared/palette.json to Shared/Materials: the colours the whole building agrees on.</summary>
        /// <summary>Deletes materials that the room's script no longer makes and the room no longer wears.</summary>
        private static void Sweep(string folder, string prefab, JObject materials)
        {
            if (!Directory.Exists(folder + "/Materials")) return;
            var worn = new HashSet<string>(AssetDatabase.GetDependencies(prefab, true));
            foreach (string file in Directory.GetFiles(folder + "/Materials", "*.mat"))
            {
                string path = file.Replace('\\', '/');
                if (materials[Path.GetFileNameWithoutExtension(path)] == null && !worn.Contains(path)) AssetDatabase.DeleteAsset(path);
            }
        }

        [MenuItem("Udurgh/Advanced/Refresh shared materials")]
        public static void Palette()
        {
            var palette = JObject.Parse(File.ReadAllText("Assets/Udurgh/Shared/palette.json"));
            foreach (var one in palette) RigMaterials.Get(one.Key, (JObject)one.Value, "Assets/Udurgh/Shared", true);
        }

        public static GameObject Build(string id)
        {
            string folder = Rooms + id + "/Generated";
            // Blender may have written these a moment ago, and Unity goes on handing out what it read before that.
            AssetDatabase.ImportAsset($"{folder}/{id}.fbx");
            if (AssetDatabase.IsValidFolder(Rooms + id + "/Textures")) AssetDatabase.ImportAsset(Rooms + id + "/Textures", ImportAssetOptions.ImportRecursive);
            var rig = JObject.Parse(File.ReadAllText($"{folder}/{id}.rig.json"));
            var model = AssetDatabase.LoadAssetAtPath<GameObject>($"{folder}/{id}.fbx");
            var meshes = new Dictionary<string, MeshFilter>();
            if (model != null) foreach (var f in model.GetComponentsInChildren<MeshFilter>(true)) meshes[f.name] = f;

            var root = new GameObject(id);
            try
            {
                var c = new RoomRig { Root = root, Visual = Child(root, "Visual"), Logic = Child(root, "Logic") };
                c.Room = Udon.Add<Room>(root);
                c.Porch = Child(root, "Porch");
                var materials = (JObject)rig["materials"];
                foreach (JObject n in rig["nodes"].OfType<JObject>()) Part(c, n, meshes, materials, folder);
                foreach (JObject n in rig["nodes"].OfType<JObject>())
                    if (n["parent"] != null) c.Made[(string)n["name"]].transform.SetParent(c.Made[(string)n["parent"]].transform, true);
                foreach (JObject n in rig["nodes"].OfType<JObject>()) c.Dress(c.Made[(string)n["name"]], n);

                var spots = Child(c.Visual.gameObject, "Spots");
                foreach (JObject s in rig["spots"].OfType<JObject>())
                {
                    var go = new GameObject((string)s["name"]);
                    go.transform.SetParent(s["porch"] != null ? c.Porch : RoomRig.NeedsNetwork(s) || (string)s["kind"] == "spawn" ? c.Logic : spots, false);
                    // A seat is told what it is on and does not go along with it.
                    if (s["on"] != null && (string)s["kind"] != "seat") go.transform.SetParent(c.Made[(string)s["on"]].transform, false);
                    go.transform.position = RoomRig.V(s["at"], Vector3.zero);
                    go.transform.rotation = Quaternion.Euler(RoomRig.V(s["rot"], Vector3.zero));
                    // A seat is often called after the part it is in; the name goes on meaning the part.
                    if (!c.Made.ContainsKey(go.name)) c.Made[go.name] = go;
                    c.Spot(go, s);
                }
                var lights = Child(c.Visual.gameObject, "Baked lights");
                foreach (JObject l in rig["lights"].OfType<JObject>()) Light(l["porch"] != null ? c.Porch : lights, l);
                var solid = Child(c.Visual.gameObject, "Colliders");
                foreach (JObject b in rig["colliders"].OfType<JObject>())
                {
                    var go = new GameObject("box");
                    go.transform.SetParent(solid, false);
                    go.transform.localPosition = RoomRig.V(b["at"], Vector3.zero);
                    go.transform.localRotation = Quaternion.Euler(RoomRig.V(b["rot"], Vector3.zero));
                    go.AddComponent<BoxCollider>().size = RoomRig.V(b["size"], Vector3.one);
                }
                if (c.Room.spawn == null)
                {
                    c.Room.spawn = Child(c.Logic.gameObject, "spawn");
                    c.Room.spawn.localPosition = new Vector3(0, 0, 2);
                }
                Air(c.Room, id, c.Visual.gameObject, (JObject)rig["air"]);
                if (rig["dressing"] == null && rig["doorless"] == null) Exit(c.Visual);
                // Geometry that came from somewhere else than Blender: Rooms/<Id>/Building/Building.prefab.
                var building = AssetDatabase.LoadAssetAtPath<GameObject>($"{Rooms}{id}/Building/Building.prefab");
                if (building != null) ((GameObject)PrefabUtility.InstantiatePrefab(building)).transform.SetParent(c.Visual, false);
                Udon.Apply(c.Room);
                Ground(c);
                Seats(c);

                string made = $"{folder}/{id}.prefab", before = File.Exists(made) ? File.ReadAllText(made) : null;
                PrefabUtility.SaveAsPrefabAsset(root, made);
                Settled.Ids(made, before);
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(made);
                string own = $"{Rooms}{id}/{id}.prefab";
                if (!File.Exists(own))
                {
                    var instance = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
                    PrefabUtility.SaveAsPrefabAsset(instance, own);
                    UnityEngine.Object.DestroyImmediate(instance);
                }
                Sweep(folder, own, materials);
                Debug.Log($"[Udurgh] built {id}: {(int)(rig["triangles"] ?? 0)} triangles, {rig["nodes"].Count()} parts");
                return AssetDatabase.LoadAssetAtPath<GameObject>(own);
            }
            finally { UnityEngine.Object.DestroyImmediate(root); }
        }

        /// <summary>
        /// Moves what people and things stand on out of Visual. A pickup is moved by the physics of
        /// whoever owns it, who may well be in another room, and it would fall through a hidden floor
        /// for everybody.
        /// </summary>
        private static void Ground(RoomRig c)
        {
            // What comes and goes, or moves, keeps its own.
            var loose = c.Root.GetComponentsInChildren<Toggle>(true).SelectMany(t => t.shown.Concat(t.hidden)).Select(g => g != null ? g.transform : null)
                .Concat(c.Root.GetComponentsInChildren<Swinger>(true).Select(s => s.body))
                .Concat(c.Root.GetComponentsInChildren<Quantum>(true).Select(q => q.body))
                .Concat(c.Root.GetComponentsInChildren<DontLook>(true).Select(d => d.leaf))
                .Concat(c.Root.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("vacant ")))
                .Concat(c.Root.GetComponentsInChildren<Shatter>(true).SelectMany(s => new[] { s.cracked, s.broken }).Select(g => g != null ? g.transform : null))
                .Where(t => t != null).ToArray();
            // What burns or freezes is solid only at times, and is told which colliders those are.
            var fires = c.Root.GetComponentsInChildren<Burn>(true);
            var frosts = c.Root.GetComponentsInChildren<Freeze>(true);
            var comes = new Dictionary<UnityEngine.Object, List<Collider>>();
            void Tells(UnityEngine.Object who, Collider what)
            {
                if (!comes.TryGetValue(who, out var list)) comes[who] = list = new List<Collider>();
                list.Add(what);
            }
            foreach (Transform branch in new[] { c.Visual, c.Porch })
            {
                var solid = Child(branch == c.Visual ? c.Root : c.Porch.gameObject, "Solid");
                foreach (var one in branch.GetComponentsInChildren<Collider>(true))
                {
                    if (one.isTrigger || one.transform.IsChildOf(solid)) continue;
                    // What only answers to being touched goes as well: it feels that with something else.
                    if (one.GetComponentsInParent<VRC.Udon.UdonBehaviour>(true).Any(u => u.gameObject != c.Root && !(UdonSharpEditor.UdonSharpEditorUtility.GetProxyBehaviour(u) is Reactor))) continue;
                    if (one.GetComponentInParent<Rigidbody>(true) != null || loose.Any(t => one.transform.IsChildOf(t))) continue;
                    var go = Child(solid.gameObject, one.name).gameObject;
                    go.transform.SetPositionAndRotation(one.transform.position, one.transform.rotation);
                    go.transform.localScale = one.transform.lossyScale;
                    go.layer = one.gameObject.layer;
                    var copy = (Collider)go.AddComponent(one.GetType());
                    EditorUtility.CopySerialized(one, copy);
                    foreach (var fire in fires.Where(f => f.whole.Any(w => one.transform.IsChildOf(w.transform)))) Tells(fire, copy);
                    foreach (var frost in frosts.Where(f => one.transform.IsChildOf(f.ice.transform)))
                    {
                        copy.enabled = false;
                        Tells(frost, copy);
                    }
                    UnityEngine.Object.DestroyImmediate(one);
                }
            }
            foreach (var fire in fires) Udon.Add<Burn>(fire.gameObject, f => f.solids = comes.TryGetValue(f, out var list) ? list.ToArray() : new Collider[0]);
            foreach (var frost in frosts) Udon.Add<Freeze>(frost.gameObject, f => f.solids = comes.TryGetValue(f, out var list) ? list.ToArray() : new Collider[0]);
        }

        /// <summary>Tells every fire which seats go up with it: those that are in what burns.</summary>
        private static void Seats(RoomRig c)
        {
            foreach (var fire in c.Root.GetComponentsInChildren<Burn>(true))
            {
                Bounds b = fire.skins[0].bounds;
                foreach (var skin in fire.skins) b.Encapsulate(skin.bounds);
                b.Expand(new Vector3(-0.05f, 0.4f, -0.05f));
                Udon.Add<Burn>(fire.gameObject, f => f.seats = c.Root.GetComponentsInChildren<Seat>(true).Where(s => b.Contains(s.transform.position)).Select(s => s.gameObject).ToArray());
            }
        }

        private static Transform Child(GameObject parent, string name)
        {
            var t = new GameObject(name).transform;
            t.SetParent(parent.transform, false);
            return t;
        }

        private static void Part(RoomRig c, JObject n, Dictionary<string, MeshFilter> meshes, JObject materials, string folder)
        {
            string name = (string)n["name"];
            var go = new GameObject(name);
            bool logic = RoomRig.NeedsNetwork(n);
            go.transform.SetParent(n["porch"] != null ? c.Porch : logic ? c.Logic : c.Visual, false);
            go.transform.localPosition = RoomRig.V(n["at"], Vector3.zero);
            if (n["turned"] != null) go.transform.localRotation = Quaternion.Euler(RoomRig.V(n["rot"], Vector3.zero));
            c.Made[name] = go;
            if (!meshes.TryGetValue(name, out MeshFilter source))
            {
                Debug.LogWarning($"[Udurgh] {c.Root.name}: {name} is in the rig but not in the model");
                return;
            }
            go.AddComponent<MeshFilter>().sharedMesh = source.sharedMesh;
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterials = source.GetComponent<MeshRenderer>().sharedMaterials
                .Select(m => RigMaterials.Get(Clean(m.name), materials[Clean(m.name)] as JObject, folder)).ToArray();
            bool transparent = r.sharedMaterials.All(m => m != null && m.renderQueue >= 2900);
            bool moves = RoomRig.Moves(n);
            bool sky = n["sky"] != null;
            r.shadowCastingMode = transparent || sky ? UnityEngine.Rendering.ShadowCastingMode.Off : UnityEngine.Rendering.ShadowCastingMode.On;
            if (moves || transparent || n["loose"] != null)
            {
                r.receiveGI = ReceiveGI.LightProbes;
            }
            else
            {
                var flags = Still | StaticEditorFlags.ContributeGI;
                if (sky) flags = StaticEditorFlags.ContributeGI | StaticEditorFlags.ReflectionProbeStatic;
                GameObjectUtility.SetStaticEditorFlags(go, flags);
                float scale = RoomRig.F(n, "lm", sky ? 0.03f : 1);
                r.receiveGI = scale > 0 ? ReceiveGI.Lightmaps : ReceiveGI.LightProbes;
                var gi = new SerializedObject(r); // not before now: it would put back the flags and receiveGI it was made with
                gi.FindProperty("m_ScaleInLightmap").floatValue = Mathf.Max(0.001f, scale);
                gi.FindProperty("m_StitchLightmapSeams").boolValue = true;
                gi.ApplyModifiedPropertiesWithoutUndo();
            }
            if (n["solid"] != null)
            {
                var collider = go.AddComponent<MeshCollider>();
                collider.sharedMesh = source.sharedMesh;
            }
        }

        private static string Clean(string name) => name.Replace(" (Instance)", "");

        private static void Light(Transform parent, JObject l)
        {
            var go = new GameObject("light");
            go.transform.SetParent(parent, false);
            go.transform.localPosition = RoomRig.V(l["at"], Vector3.zero);
            go.transform.localRotation = Quaternion.Euler(RoomRig.V(l["rot"], Vector3.zero));
            var light = go.AddComponent<Light>();
            string kind = (string)l["kind"];
            light.type = kind == "spot" ? LightType.Spot : kind == "area" ? LightType.Area : LightType.Point;
            light.lightmapBakeType = LightmapBakeType.Baked;
            light.color = RigMaterials.Colour(l["colour"]);
            light.intensity = (float)l["power"];
            light.range = (float)l["reach"];
            light.spotAngle = (float)l["angle"];
            light.shadows = LightShadows.Soft;
            if (kind == "area") light.areaSize = new Vector2((float)l["size"][0], (float)l["size"][1]);
            else light.shadowRadius = RoomRig.F(l, "bulb", 0.12f);
            light.bounceIntensity = RoomRig.F(l, "bounce", 1.2f);
            if (l["cookie"] != null) light.cookie = AssetDatabase.LoadAssetAtPath<Texture>("Assets/Udurgh/Shared/Textures/" + (string)l["cookie"]);
        }

        private static void Air(Room room, string id, GameObject visual, JObject air)
        {
            room.id = id;
            room.visual = visual;
            if (air["ambient"] != null) room.ambient = RigMaterials.Colour(air["ambient"]);
            room.fog = air["fog"] != null;
            if (room.fog) room.fogColor = RigMaterials.Colour(air["fog"]);
            room.fogDensity = RoomRig.F(air, "density", 0.02f);
            if (air["bounds"] != null)
            {
                room.boundsCenter = RoomRig.V(air["bounds"][0], Vector3.zero);
                room.boundsSize = RoomRig.V(air["bounds"][1], Vector3.one);
            }
            EditorUtility.SetDirty(room);
        }

        /// <summary>The way back out. Where it leads is filled in when the world is put together.</summary>
        private static void Exit(Transform parent) => MakeDoorway(parent, "Way out", Quaternion.Euler(0, 180, 0), Vector3.zero);

        /// <summary>A door you can see and walk through. +Z of the result is the way through.</summary>
        public static Doorway MakeDoorway(Transform parent, string name, Quaternion facing, Vector3 at)
        {
            var door = Child(parent.gameObject, name);
            door.localPosition = at;
            door.localRotation = facing;
            var pane = Child(door.gameObject, "view").gameObject;
            pane.AddComponent<MeshFilter>().sharedMesh = Pane();
            RoomRig.Flat(pane.AddComponent<MeshRenderer>(), "doorway");
            // For what is thrown through. People are the Portal's business.
            var zone = door.gameObject.AddComponent<BoxCollider>();
            zone.isTrigger = true;
            zone.center = new Vector3(0, 1.55f, 0.35f);
            zone.size = new Vector3(1.5f, 3.1f, 1.3f);
            // Heads go through before feet do, so there is a little floor behind every door, and an end to it.
            var step = Child(door.gameObject, "step").gameObject.AddComponent<BoxCollider>();
            step.center = new Vector3(0, -0.1f, 0.7f);
            step.size = new Vector3(1.7f, 0.2f, 1.4f);
            var stop = Child(door.gameObject, "stop").gameObject.AddComponent<BoxCollider>();
            stop.center = new Vector3(0, 1.5f, 1.4f);
            stop.size = new Vector3(1.7f, 3.4f, 0.2f);
            door.gameObject.layer = LayerMask.NameToLayer("Ignore Raycast");
            var voice = RoomRig.Voice(door.gameObject, 0.35f, 7);
            voice.clip = RoomRig.Clip("doorway");
            return Udon.Add<Doorway>(door.gameObject, d => d.voice = voice);
        }

        /// <summary>The pane, in the doorway's own metres, so the shader can work from where it is looked at.</summary>
/// <summary>
        /// What fills a doorway: the inside of a shallow box behind the threshold, so that an eye passing
        /// through never finds an edge of it.
        /// </summary>
        public static Mesh Pane()
        {
            const string path = "Assets/Udurgh/Shared/Meshes/pane.asset";
            const float w = 0.79f, h = 3.14f, y = 0.004f, d = 0.6f;
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (mesh != null && mesh.vertexCount == 20) return mesh;
            bool made = mesh == null;
            if (made) mesh = new Mesh { name = "pane" };
            mesh.Clear();
            Vector3 P(float px, float py, float pz) => new Vector3(px * w, py > 0 ? h : y, pz * d);
            var sides = new[]
            {
                (P(-1, 0, 1), P(1, 0, 1), P(1, 1, 1), P(-1, 1, 1), Vector3.back),
                (P(-1, 0, 0), P(-1, 0, 1), P(-1, 1, 1), P(-1, 1, 0), Vector3.right),
                (P(1, 0, 1), P(1, 0, 0), P(1, 1, 0), P(1, 1, 1), Vector3.left),
                (P(-1, 0, 0), P(1, 0, 0), P(1, 0, 1), P(-1, 0, 1), Vector3.up),
                (P(-1, 1, 1), P(1, 1, 1), P(1, 1, 0), P(-1, 1, 0), Vector3.down),
            };
            mesh.vertices = sides.SelectMany(s => new[] { s.Item1, s.Item2, s.Item3, s.Item4 }).ToArray();
            mesh.normals = sides.SelectMany(s => Enumerable.Repeat(s.Item5, 4)).ToArray();
            mesh.uv = sides.SelectMany(s => new[] { Vector2.zero, Vector2.right, Vector2.one, Vector2.up }).ToArray();
            mesh.triangles = Enumerable.Range(0, 5).SelectMany(i => new[] { i * 4, i * 4 + 2, i * 4 + 1, i * 4, i * 4 + 3, i * 4 + 2 }).ToArray();
            mesh.RecalculateBounds();
            Directory.CreateDirectory("Assets/Udurgh/Shared/Meshes");
            if (made) AssetDatabase.CreateAsset(mesh, path);
            EditorUtility.SetDirty(mesh);
            return mesh;
        }

        /// <summary>What a wormhole is drawn on: a ball with a radius of a metre that all fits inside. Its faces stand just clear of it.</summary>
        public static Mesh Globe()
        {
            const string path = "Assets/Udurgh/Shared/Meshes/globe.asset";
            const int round = 32, up = 16;
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (mesh != null) return mesh;
            float r = 1.004f / Mathf.Cos(Mathf.PI / round) / Mathf.Cos(Mathf.PI / up / 2);
            var points = new List<Vector3>();
            for (int j = 0; j <= up; j++)
                for (int i = 0; i <= round; i++)
                {
                    float a = Mathf.PI * 2 * i / round, b = Mathf.PI * j / up;
                    points.Add(new Vector3(Mathf.Sin(b) * Mathf.Cos(a), Mathf.Cos(b), Mathf.Sin(b) * Mathf.Sin(a)) * r);
                }
            var faces = new List<int>();
            for (int j = 0; j < up; j++)
                for (int i = 0; i < round; i++)
                {
                    int a = j * (round + 1) + i, b = a + round + 1;
                    if (j > 0) faces.AddRange(new[] { a, a + 1, b + 1 });
                    if (j < up - 1) faces.AddRange(new[] { a, b + 1, b });
                }
            mesh = new Mesh { name = "globe", vertices = points.ToArray(), normals = points.Select(p => p.normalized).ToArray(), triangles = faces.ToArray() };
            mesh.RecalculateBounds();
            Directory.CreateDirectory("Assets/Udurgh/Shared/Meshes");
            AssetDatabase.CreateAsset(mesh, path);
            return mesh;
        }
    }
}
