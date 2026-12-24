using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using VRC.Dynamics;
using VRC.SDK3.Dynamics.Contact.Components;
using VRC.Core;
using VRC.SDK3.Components;

namespace Udurgh.Editor
{
    /// <summary>
    /// Puts the world together: the commons in the middle, every room that has a room.json hung on the
    /// door it asks for, and all the wiring between them. The scene it writes is never edited by hand
    /// and is not kept in git, so two people adding two rooms have nothing to conflict over.
    /// </summary>
    public static class WorldTools
    {
        public const string Scene = "Assets/Udurgh/World/LosPetitUsagi.unity";
        public const string Settings = "Assets/Udurgh/World/world.json";
        private const string Windows = "Assets/Udurgh/World/Windows";
        // Clear of one another's skies.
        private const float Apart = 160;

        /// <summary>What a room's room.json says about it.</summary>
        public class Entry
        {
            public string Id, Title, By, Door;
            public Room Room;
        }

        [MenuItem("Udurgh/Put the world together", priority = 20)]
        public static void Assemble()
        {
            Udon.MakePrograms();
            var settings = JObject.Parse(File.ReadAllText(Settings));
            var entries = Entries();
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            EditorSceneManager.SaveScene(scene, Scene);
            RoomPreview.Dark();

            Room commons = Bring("Commons");
            commons.id = "Commons";
            var also = new List<GameObject>();
            string centre = (string)settings["centre"];
            if (!string.IsNullOrEmpty(centre))
            {
                Room piece = Bring(centre);
                piece.transform.position = new Vector3(0, 0.4475f, 0);
                also.Add(piece.visual);
            }
            var doors = new GameObject("Doors");
            var porches = new GameObject("Porches");
            also.Add(doors);
            also.Add(porches);

            var logic = new GameObject("World");
            var director = Udon.Add<RoomDirector>(logic);
            string[] all = Doors.All().ToArray();
            foreach (var e in entries)
            {
                e.Room = Bring(e.Id);
                e.Room.id = e.Id;
                int place = System.Array.IndexOf(all, e.Door);
                e.Room.transform.position = new Vector3((place % 6 - 2.5f) * Apart, 0, (place / 6 + 2) * Apart);
                Doors.Find(e.Door, out Vector3 at, out Vector3 inward);
                Quaternion facing = Quaternion.LookRotation(inward);

                var out_ = e.Room.transform.Find("Visual/Way out").GetComponent<Doorway>();
                var in_ = RoomTools.MakeDoorway(doors.transform, e.Door + " " + e.Id, facing, at);
                in_.leadsTo = e.Room;
                in_.far = out_.transform;
                out_.leadsTo = commons;
                out_.far = in_.transform;
                in_.partner = out_;
                out_.partner = in_;
                Udon.Apply(in_);
                Udon.Apply(out_);

                Transform porch = e.Room.transform.Find("Porch");
                if (porch != null && porch.childCount > 0)
                {
                    porch.SetPositionAndRotation(at, facing);
                    also.Add(porch.gameObject);
                    porch.Find("Solid").SetParent(e.Room.transform, true);
                }
                var vacant = commons.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "vacant " + e.Door);
                if (vacant != null) vacant.gameObject.SetActive(false);
            }
            commons.also = also.ToArray();
            Udon.Apply(commons);

            director.rooms = new[] { commons }.Concat(entries.Select(e => e.Room)).ToArray();
            director.walk = (float?)settings["walk"] ?? 2;
            director.run = (float?)settings["run"] ?? 4;
            director.jump = (float?)settings["jump"] ?? 3;
            director.things = Object.FindObjectsOfType<Relay>(true);
            foreach (Relay thing in director.things)
            {
                thing.ears = thing.GetComponentsInChildren<VRCContactReceiver>(true);
                thing.mouths = thing.GetComponentsInChildren<VRCContactSender>(true);
                thing.seen = thing.GetComponentsInChildren<Renderer>(true);
                Udon.Apply(thing);
            }
            Udon.Apply(director);
            Sleepers(director);
            OpenDoors(director);

            var arrival = new GameObject("Arrival").transform;
            arrival.SetPositionAndRotation(commons.spawn.position, commons.spawn.rotation);
            var mats = Object.FindObjectsOfType<HomeMat>(true);
            var keeper = Udon.Add<HomeKeeper>(new GameObject("Homes"), k =>
            {
                k.director = director;
                k.arrival = arrival;
                k.mats = mats;
            });
            foreach (HomeMat mat in mats)
            {
                mat.keeper = keeper;
                Udon.Apply(mat);
            }
            Bunny(director);
            Cinema(director);
            Pictures.Hang(Object.FindObjectsOfType<Transform>(true).Where(t => t.name.StartsWith("pictures ")));
            foreach (Room room in director.rooms)
            {
                RoomPreview.AddVolume(room, room == commons ? 0.8f : 2);
                Probes(room, room == commons ? 2.5f : 1.5f);
            }
            Describe(settings, arrival);
            EditorSceneManager.SaveScene(scene);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(Scene, true) };
            Debug.Log($"[Udurgh] the world has {entries.Count} rooms: {string.Join(", ", entries.Select(e => e.Door + " " + e.Id))}");
        }

        /// <summary>Every room that is ready, by door. Says so if two rooms want the same one.</summary>
        public static List<Entry> Entries()
        {
            var entries = new List<Entry>();
            foreach (string folder in Directory.GetDirectories(RoomTools.Rooms).OrderBy(f => f, System.StringComparer.Ordinal))
            {
                string id = Path.GetFileName(folder), about = folder + "/room.json";
                if (id.StartsWith("_") || !File.Exists(about)) continue;
                var o = JObject.Parse(File.ReadAllText(about));
                if ((bool?)o["closed"] == true) continue;
                var e = new Entry { Id = id, Title = (string)o["title"] ?? id, By = (string)o["by"] ?? "", Door = (string)o["door"] };
                if (!Doors.Find(e.Door, out _, out _)) throw new System.Exception($"{about}: there is no door {e.Door}; they are L1-01 to L1-12 and L2-01 to L2-12");
                var other = entries.FirstOrDefault(x => x.Door == e.Door);
                if (other != null) throw new System.Exception($"{e.Id} and {other.Id} both want door {e.Door}; change one room.json");
                entries.Add(e);
            }
            return entries.OrderBy(e => e.Door, System.StringComparer.Ordinal).ToList();
        }

        private static Room Bring(string id)
        {
            string path = $"{RoomTools.Rooms}{id}/{id}.prefab";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (prefab == null) throw new System.Exception("no prefab at " + path + "; run Udurgh > Build all rooms");
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            go.transform.position = Vector3.zero;
            return go.GetComponent<Room>();
        }

        /// <summary>One USharpVideo player, wired to every screen and every set of buttons the rooms asked for.</summary>
        private static void Cinema(RoomDirector director)
        {
            var marks = director.rooms.SelectMany(r => r.GetComponentsInChildren<Transform>(true)).Where(t => t.name == "cinema screen").ToArray();
            if (marks.Length == 0) return;
            var player = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/USharpVideo/USharpVideo.prefab"));
            PrefabUtility.UnpackPrefabInstance(player, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            player.name = "Cinema";
            player.transform.position = Vector3.zero;
            player.transform.localScale = Vector3.one;
            var brain = player.GetComponent<UdonSharp.Video.USharpVideoPlayer>();
            var buttons = player.transform.Find("ControlsUI").gameObject;
            var standby = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Udurgh/Shared/Textures/standby_big_x.jpg");

            var screens = new List<UdonSharp.Video.VideoScreenHandler>();
            var rooms = new List<int>();
            foreach (Transform mark in marks)
            {
                screens.Add(Udon.Add<UdonSharp.Video.VideoScreenHandler>(mark.parent.gameObject, h =>
                {
                    var o = new SerializedObject(h);
                    o.FindProperty("sourceVideoPlayer").objectReferenceValue = brain;
                    o.ApplyModifiedPropertiesWithoutUndo();
                    h.standbyTexture = standby;
                }));
                rooms.Add(System.Array.IndexOf(director.rooms, mark.GetComponentInParent<Room>(true)));
            }
            foreach (Transform place in director.rooms.SelectMany(r => r.GetComponentsInChildren<Transform>(true)).Where(t => t.name == "cinema controls").ToArray())
            {
                float width = place.localScale.x;
                place.localScale = Vector3.one;
                var set = Object.Instantiate(buttons, place);
                set.name = "ControlsUI";
                var rect = (RectTransform)set.transform;
                rect.localPosition = Vector3.zero;
                rect.localRotation = Quaternion.identity;
                rect.localScale = Vector3.one * (width / rect.rect.width);
                foreach (var b in set.GetComponentsInChildren<UdonSharp.UdonSharpBehaviour>(true)) Udon.Apply(b);
            }
            Object.DestroyImmediate(buttons);
            Object.DestroyImmediate(player.transform.Find("VideoScreen").gameObject);

            Transform voices = player.transform.Find("AudioSources");
            foreach (AudioSource a in voices.GetComponentsInChildren<AudioSource>(true))
            {
                a.spatialBlend = 1;
                a.dopplerLevel = 0;
                a.transform.localPosition = Vector3.Scale(a.transform.localPosition, new Vector3(0.5f, 0.5f, 0));
                var spatial = a.GetComponent<VRCSpatialAudioSource>();
                spatial.EnableSpatialization = true;
                spatial.UseAudioSourceVolumeCurve = false;
                spatial.Gain = 10;
                spatial.Near = 4;
                spatial.Far = 24;
                spatial.VolumetricRadius = 0.5f;
            }
            var spill = Udon.Add<VRCLightVolumes.LightVolumeTVGI>(new GameObject("Spill"), g =>
            {
                g.TargetLightVolumes = new VRCLightVolumes.LightVolumeInstance[0];
                g.TargetPointLightVolumes = marks.SelectMany(m => m.GetComponentsInChildren<VRCLightVolumes.PointLightVolumeInstance>(true)).ToArray();
            });
            spill.transform.SetParent(player.transform, false);
            Udon.Add<global::Cinema>(player.transform.Find("Internals").gameObject, c =>
            {
                c.director = director;
                c.screens = screens.ToArray();
                c.rooms = rooms.ToArray();
                c.voices = voices;
                c.spill = spill;
                c.standby = standby;
            });
        }

        private static void Bunny(RoomDirector director)
        {
            var places = director.rooms.SelectMany(r => r.GetComponentsInChildren<Transform>(true)).Where(t => t.name.StartsWith("bunny spot")).ToArray();
            if (places.Length == 0) return;
            var body = new GameObject("Quantum bunny");
            var figure = new GameObject("figure", typeof(MeshFilter), typeof(MeshRenderer));
            figure.transform.SetParent(body.transform, false);
            figure.transform.localScale = Vector3.one * 0.25f;
            figure.GetComponent<MeshFilter>().sharedMesh = AssetDatabase.LoadAssetAtPath<Mesh>("Assets/Udurgh/Shared/Meshes/stanford-bunny.asset");
            RoomRig.Flat(figure.GetComponent<MeshRenderer>(), "dither");
            Udon.Add<Quantum>(body, q =>
            {
                q.body = body.transform;
                q.shown = figure.GetComponent<MeshRenderer>();
                q.places = places;
                q.director = director;
            });
        }

        /// <summary>For avatars whose shaders know nothing of light volumes.</summary>
        private static void Probes(Room room, float every)
        {
            Physics.SyncTransforms();
            Vector3 size = room.boundsSize, low = room.boundsCenter - size / 2;
            var points = new List<Vector3>();
            int nx = Mathf.Clamp(Mathf.RoundToInt(size.x / every), 2, 20), nz = Mathf.Clamp(Mathf.RoundToInt(size.z / every), 2, 26);
            float[] heights = room.id == "Commons"
                ? new[] { 0.9f, 2.4f, 5.4f, 7f, 9.9f, 11.5f, 16f }
                : new[] { low.y + 0.4f, low.y + 1.7f, low.y + Mathf.Min(size.y - 0.3f, 4) };
            for (int x = 0; x < nx; x++)
                for (int z = 0; z < nz; z++)
                    foreach (float y in heights)
                    {
                        var p = new Vector3(low.x + size.x * (x + 0.5f) / nx, y, low.z + size.z * (z + 0.5f) / nz);
                        if (!Physics.CheckSphere(room.transform.TransformPoint(p), 0.12f)) points.Add(p);
                    }
            var go = new GameObject("Light probes " + room.id);
            go.transform.position = room.transform.position;
            go.AddComponent<LightProbeGroup>().probePositions = points.ToArray();
        }

        private static void Describe(JObject settings, Transform arrival)
        {
            var go = new GameObject("VRCWorld");
            var camera = new GameObject("Reference camera").AddComponent<Camera>();
            camera.nearClipPlane = 0.02f;
            camera.farClipPlane = 250;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = Color.black;
            camera.enabled = false;
            var d = go.AddComponent<VRCSceneDescriptor>();
            d.spawns = new[] { arrival };
            d.spawnOrder = VRC.SDKBase.VRC_SceneDescriptor.SpawnOrder.First;
            d.spawnOrientation = VRC.SDKBase.VRC_SceneDescriptor.SpawnOrientation.AlignPlayerWithSpawnPoint;
            d.ReferenceCamera = camera.gameObject;
            d.RespawnHeightY = -30;
            d.ObjectBehaviourAtRespawnHeight = VRC.SDKBase.VRC_SceneDescriptor.RespawnHeightBehaviour.Respawn;
            d.ForbidUserPortals = false;
            var pipeline = go.GetComponent<PipelineManager>();
            if (pipeline == null) pipeline = go.AddComponent<PipelineManager>();
            pipeline.blueprintId = (string)settings["world"] ?? "";
            EditorUtility.SetDirty(pipeline);
            EditorUtility.SetDirty(d);
        }

        // -- light ----------------------------------------------------------------------------------------

        /// <summary>
        /// Tells each room what of it lies outside Visual and still need not run while nobody is in it.
        /// Its porch stands in the commons and is switched with that, so it is not in the list.
        /// </summary>
        public static void Sleepers(RoomDirector director)
        {
            Room commons = director.rooms[0];
            var every = Object.FindObjectsOfType<Room>(true);
            foreach (Room room in director.rooms)
            {
                // The centrepiece is a room of its own that nobody can be in; it goes with the commons.
                var own = every.Where(r => r == room || (room == commons && !director.rooms.Contains(r))).ToArray();
                room.ears = own.SelectMany(r => Outside<VRCContactReceiver>(r)).ToArray();
                room.mouths = own.SelectMany(r => Outside<VRCContactSender>(r)).ToArray();
                room.props = own.SelectMany(r => Outside<Renderer>(r)).ToArray();
                Udon.Apply(room);
            }
        }

        private static IEnumerable<T> Outside<T>(Room room) where T : Component
        {
            var porch = room.transform.Find("Porch");
            return room.GetComponentsInChildren<T>(true).Where(c => c.GetComponentInParent<Relay>(true) == null
                && !c.transform.IsChildOf(room.visual.transform) && (porch == null || !c.transform.IsChildOf(porch)));
        }

        /// <summary>The one real portal, which stands in whichever doorway somebody is at. See Portal.cs.</summary>
        public static void OpenDoors(RoomDirector director)
        {
            foreach (Room room in director.rooms)
            {
                // Through a door you hear whatever that room's loudest loop is.
                AudioSource loop = room.GetComponentsInChildren<AudioSource>(true).Where(a => a.loop && a.clip != null && a.GetComponentInParent<Relay>(true) == null)
                    .OrderByDescending(a => a.volume * a.maxDistance).FirstOrDefault();
                room.murmur = loop != null ? loop.clip : null;
                room.murmurVolume = loop != null ? loop.volume * 0.6f : 0;
                Udon.Apply(room);
            }
            const string path = "Assets/Udurgh/Shared/Materials/portal.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null) AssetDatabase.CreateAsset(material = new Material(Shader.Find("Udurgh/Portal")), path);
            var go = new GameObject("Portal");
            var pane = new GameObject("pane");
            pane.transform.SetParent(go.transform, false);
            pane.AddComponent<MeshFilter>().sharedMesh = RoomTools.Pane();
            var seen = pane.AddComponent<MeshRenderer>();
            seen.sharedMaterial = material;
            seen.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            seen.receiveShadows = false;
            seen.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
            seen.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
            seen.enabled = false;
            Camera Eye(string name)
            {
                var eye = new GameObject(name).AddComponent<Camera>();
                eye.transform.SetParent(go.transform, false);
                eye.enabled = false;
                eye.stereoTargetEye = StereoTargetEyeMask.None;
                eye.clearFlags = CameraClearFlags.SolidColor;
                eye.backgroundColor = Color.black;
                eye.allowHDR = true;
                eye.allowMSAA = true;
                // The eye stands outside the room it looks into, where nothing was worked out about what hides what.
                eye.useOcclusionCulling = false;
                // Not menus, nor the local player's headless body.
                eye.cullingMask = ~LayerMask.GetMask("UI", "UiMenu", "PlayerLocal", "InternalUI", "Walkthrough");
                return eye;
            }
            var voice = new GameObject("murmur");
            voice.transform.SetParent(go.transform, false);
            AudioSource murmur = RoomRig.Voice(voice, 0, 7, 1);
            murmur.loop = true;
            Udon.Add<Portal>(pane, p =>
            {
                p.director = director;
                p.ins = director.rooms.Select(r => Object.FindObjectsOfType<Doorway>(true).FirstOrDefault(d => d.leadsTo == r && r != director.rooms[0])).ToArray();
                p.outs = p.ins.Select(d => d != null ? d.partner : null).ToArray();
                p.pane = seen;
                p.murmur = murmur;
                p.left = Eye("left eye");
                p.right = Eye("right eye");
                p.both = Eye("both eyes");
            });
        }

        [MenuItem("Udurgh/Bake the world (quick)", priority = 21)]
        public static void BakeQuick() => Bake(6, false);

        [MenuItem("Udurgh/Bake the world (final)", priority = 22)]
        public static void BakeFinal() => Bake(14, true);

        /// <summary>
        /// Everything from the rooms' files to a baked world, for a machine with nobody at it
        /// (scripts/world.sh). It is also the way to bake at home: -cpu keeps it off the GPU
        /// lightmapper, which has mostly never finished this world, and nobody knows why.
        /// </summary>
        public static void Batch()
        {
            bool final = System.Environment.GetCommandLineArgs().Contains("-final");
            try
            {
                RoomTools.BuildAll();
                Assemble();
                ShowAll(true);
                EditorSettings.enableCookiesInLightmapper = true;
                var how = RoomPreview.Settings(final ? 14 : 6, final);
                if (System.Environment.GetCommandLineArgs().Contains("-cpu")) how.lightmapper = LightingSettings.Lightmapper.ProgressiveCPU;
                Lightmapping.lightingSettings = how;
                Lightmapping.bakeCompleted -= Finish;
                if (!Lightmapping.Bake()) throw new System.Exception("the bake did not finish");
                Finish(done => EditorApplication.Exit(done ? 0 : 1));
            }
            catch (System.Exception e)
            {
                Debug.LogException(e);
                EditorApplication.Exit(1);
            }
        }

        /// <summary>Starts the bake and returns. Finish() has to run once it is done, and does so by itself if the editor stays open.</summary>
        public static void Bake(float texels, bool final)
        {
            ShowAll(true);
            EditorSettings.enableCookiesInLightmapper = true;
            Lightmapping.lightingSettings = RoomPreview.Settings(texels, final);
            Lightmapping.bakeCompleted -= Finish;
            Lightmapping.bakeCompleted += Finish;
            if (!Lightmapping.BakeAsync()) throw new System.Exception("the bake did not start");
        }

        /// <summary>After a bake: pack the light volumes, photograph the far side of each door, and work out what hides what.</summary>
        [MenuItem("Udurgh/Advanced/Finish the bake")]
        public static void Finish()
        {
            Lightmapping.bakeCompleted -= Finish;
            Finish(null);
        }

        private static void Finish(System.Action<bool> then)
        {
            RoomPreview.Atlas(packed =>
            {
                try
                {
                    if (!packed) throw new System.Exception("the light volumes were not packed");
                    Rest();
                }
                catch (System.Exception e)
                {
                    Debug.LogException(e);
                    packed = false;
                }
                then?.Invoke(packed);
            });
        }

        private static void Rest()
        {
            Photograph();
            StaticOcclusionCulling.smallestOccluder = 2;
            StaticOcclusionCulling.smallestHole = 0.3f;
            StaticOcclusionCulling.backfaceThreshold = 100;
            StaticOcclusionCulling.Compute();
            EditorSceneManager.MarkAllScenesDirty();
            EditorSceneManager.SaveOpenScenes();
            Debug.Log("[Udurgh] the world is baked");
        }

        private static void ShowAll(bool on)
        {
            foreach (Room room in Object.FindObjectsOfType<Room>(true)) if (room.visual != null) room.visual.SetActive(on);
        }

        /// <summary>
        /// Every doorway's window: a cubemap from just past the far threshold, and the box it is cut from.
        /// </summary>
        public static void Photograph()
        {
            Directory.CreateDirectory(Windows);
            foreach (var pane in Object.FindObjectsOfType<Doorway>(true).Select(d => d.transform.Find("view").gameObject)) pane.SetActive(false);
            var shared = AssetDatabase.LoadAssetAtPath<Material>("Assets/Udurgh/Shared/Materials/doorway.mat");
            var rooms = Object.FindObjectsOfType<Room>(true).Where(r => r.id != null && r.visual != null).ToArray();
            Room commons = rooms.First(r => r.id == "Commons");
            var camera = new GameObject("photographer").AddComponent<Camera>();
            camera.nearClipPlane = 0.05f;
            camera.farClipPlane = 250;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = Color.black;
            camera.allowHDR = true;
            camera.useOcclusionCulling = false;
            try
            {
                foreach (Doorway door in Object.FindObjectsOfType<Doorway>(true).OrderBy(d => d.leadsTo == commons))
                {
                    // Looking from the far threshold into the far place, +z of this frame is on in.
                    Vector3 foot = door.far.position;
                    Quaternion look = Quaternion.LookRotation(-door.far.forward);
                    string name = door.leadsTo == commons ? "out of " + door.GetComponentInParent<Room>(true).id : "into " + door.leadsTo.id;
                    var eye = new Vector3(0, 1.6f, 0.35f);
                    door.leadsTo.Air();
                    camera.transform.position = foot + look * eye;
                    Cubemap window = Shoot(camera, look, door.leadsTo == commons ? 128 : 256, $"{Windows}/{name}.asset");
                    var material = new Material(shared);
                    material.SetTexture("_Window", window);
                    Bounds box = Box(door, commons, foot, look);
                    material.SetVector("_BoxMin", box.min);
                    material.SetVector("_BoxMax", box.max);
                    material.SetVector("_Eye", eye);
                    if (door.leadsTo.fog)
                    {
                        Color haze = door.leadsTo.fogColor.linear;
                        haze.a = Mathf.Clamp01(door.leadsTo.fogDensity * 8);
                        material.SetVector("_Haze", haze);
                    }
                    string path = $"{Windows}/{name}.mat";
                    AssetDatabase.DeleteAsset(path);
                    AssetDatabase.CreateAsset(material, path);
                    door.transform.Find("view").GetComponent<MeshRenderer>().sharedMaterial = material;
                }
            }
            finally
            {
                Object.DestroyImmediate(camera.gameObject);
                foreach (var pane in Object.FindObjectsOfType<Doorway>(true).Select(d => d.transform.Find("view").gameObject)) pane.SetActive(true);
                commons.Air();
            }
            AssetDatabase.SaveAssets();
        }

        /// <summary>The far place's walls, measured from the far threshold.</summary>
        private static Bounds Box(Doorway door, Room commons, Vector3 foot, Quaternion look)
        {
            // Outside a front door is a gallery, not the whole building.
            if (door.leadsTo == commons) return new Bounds(new Vector3(0, 2.1f, 1.4f), new Vector3(14, 4.2f, 2.8f));
            Vector3 centre = Quaternion.Inverse(look) * (door.leadsTo.transform.TransformPoint(door.leadsTo.boundsCenter) - foot);
            Vector3 size = door.leadsTo.boundsSize;
            var box = new Bounds(centre, size);
            // Nothing in the picture is behind the threshold or under it.
            box.min = new Vector3(box.min.x, Mathf.Max(box.min.y, 0), Mathf.Max(box.min.z, -0.1f));
            return box;
        }

        /// <summary>Six photographs, turned so the cubemap's own axes are the doorway's.</summary>
        private static Cubemap Shoot(Camera camera, Quaternion look, int size, string path)
        {
            var cube = new Cubemap(size, TextureFormat.RGBAHalf, true);
            var target = new RenderTexture(size, size, 24, RenderTextureFormat.ARGBHalf, RenderTextureReadWrite.Linear) { antiAliasing = 4 };
            var flat = new Texture2D(size, size, TextureFormat.RGBAHalf, false, true);
            var faces = new (CubemapFace, Vector3, Vector3)[]
            {
                (CubemapFace.PositiveX, Vector3.right, Vector3.up), (CubemapFace.NegativeX, Vector3.left, Vector3.up),
                (CubemapFace.PositiveY, Vector3.up, Vector3.back), (CubemapFace.NegativeY, Vector3.down, Vector3.forward),
                (CubemapFace.PositiveZ, Vector3.forward, Vector3.up), (CubemapFace.NegativeZ, Vector3.back, Vector3.up),
            };
            camera.fieldOfView = 90;
            camera.aspect = 1;
            camera.targetTexture = target;
            foreach (var (face, forward, up) in faces)
            {
                camera.transform.rotation = look * Quaternion.LookRotation(forward, up);
                camera.Render();
                RenderTexture.active = target;
                flat.ReadPixels(new Rect(0, 0, size, size), 0, 0);
                RenderTexture.active = null;
                Color[] from = flat.GetPixels(), to = new Color[from.Length];
                // A cubemap's rows run from the top.
                for (int y = 0; y < size; y++) System.Array.Copy(from, y * size, to, (size - 1 - y) * size, size);
                cube.SetPixels(to, face);
            }
            camera.targetTexture = null;
            Object.DestroyImmediate(target);
            Object.DestroyImmediate(flat);
            cube.Apply(true);
            EditorUtility.CompressCubemapTexture(cube, TextureFormat.BC6H, TextureCompressionQuality.Normal);
            AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(cube, path);
            return cube;
        }
    }
}
