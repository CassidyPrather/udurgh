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
        // Clear of one another's skies. They stand in rows a good way north of the hall, so that from inside any of them the hall
        // is the way its door is, and voices come from there. See Earshot.cs.
        private const float Apart = 160;

        /// <summary>What a room's room.json says about it.</summary>
        public class Entry
        {
            public string Id, Title, By, Door;
            /// <summary>There is one for each person. See Doorstep.cs.</summary>
            public bool Alone;
            public Room Room;
        }

        /// <summary>The rooms world.json says are away: nothing of them is in the world until it is their turn again.</summary>
        private static HashSet<string> Away()
        {
            var settings = JObject.Parse(File.ReadAllText(Settings));
            var away = new HashSet<string>(settings["away"]?.Select(a => (string)a) ?? Enumerable.Empty<string>());
            foreach (string id in settings["always"]?.Select(a => (string)a) ?? Enumerable.Empty<string>())
                if (away.Contains(id)) throw new System.Exception($"{Settings}: {id} is always in the world, and cannot be away");
            foreach (string id in away)
                if (id == "Commons" || !File.Exists($"{RoomTools.Rooms}{id}/room.json")) throw new System.Exception($"{Settings}: {id} cannot be away; no room with a room.json is called that");
            return away;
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
            var panes = Glazing.Hang(commons, also);

            var logic = new GameObject("World");
            var director = Udon.Add<RoomDirector>(logic);
            var shut = new Dictionary<Room, GameObject>();
            string[] all = Doors.All().ToArray();
            int doorless = 0;
            foreach (var e in entries)
            {
                e.Room = Bring(e.Id);
                e.Room.id = e.Id;
                if (e.Alone)
                {
                    // It is somewhere else for everybody, so nothing may be worked out about where it stands.
                    e.Room.alone = true;
                    e.Room.transform.position = new Vector3(-1.4f, 0, -4.4f) * Apart;
                    foreach (Transform t in e.Room.GetComponentsInChildren<Transform>(true)) GameObjectUtility.SetStaticEditorFlags(t.gameObject, 0);
                    Udon.Apply(e.Room);
                    continue;
                }
                int place = e.Door != null ? System.Array.IndexOf(all, e.Door) : all.Length + doorless++;
                e.Room.transform.position = new Vector3((place % 4 - 1.5f) * Apart, 0, (place / 4 + 4) * Apart);
                if (e.Door == null) continue;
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
                }
                var vacant = commons.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "vacant " + e.Door);
                if (vacant == null) continue;
                vacant.gameObject.SetActive(false);
                shut[e.Room] = vacant.gameObject;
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
                thing.home = thing.transform.position;
                Udon.Apply(thing);
            }
            Udon.Apply(director);
            Sleepers(director);
            OpenDoors(director);
            Holes(director);
            Wormholes(director);

            var arrival = new GameObject("Arrival").transform;
            arrival.SetPositionAndRotation(commons.spawn.position, commons.spawn.rotation);
            Transform lobby = new GameObject("Lobby").transform, home = new GameObject("Home").transform;
            lobby.SetPositionAndRotation(arrival.position, arrival.rotation);
            home.SetPositionAndRotation(arrival.position, arrival.rotation);
            var mats = Object.FindObjectsOfType<HomeMat>(true);
            var keeper = Udon.Add<HomeKeeper>(new GameObject("Homes"), k =>
            {
                k.director = director;
                k.arrival = arrival;
                k.lobby = lobby;
                k.home = home;
                k.mats = mats;
            });
            foreach (HomeMat mat in mats)
            {
                mat.keeper = keeper;
                Udon.Apply(mat);
            }
            var token = Object.FindObjectsOfType<HomeToken>(true).FirstOrDefault();
            if (token != null)
            {
                token.keeper = keeper;
                Udon.Apply(token);
                keeper.token = token;
                Udon.Apply(keeper);
            }
            Bunny(director);
            Cinema(director);
            Boards.Hang(settings, commons);
            Boards.Notices(settings, commons);
            Residents.Hang(entries, commons);
            House(director);
            Bolts.Hang(director, keeper, shut);
            Doorstep(director, keeper);
            Comfort(director);
            Breakable(director, panes);
            Mapped(director, entries);
            Pictures.Hang(director, settings);
            DevRoom.Hang(director, settings);
            foreach (Room room in director.rooms.Where(r => !r.alone))
            {
                var air = RoomPreview.AddVolume(room, room == commons ? 0.8f : 2);
                foreach (var dimmer in room.GetComponentsInChildren<Dimmer>(true)) Udon.Add<Dimmer>(dimmer.gameObject, d => d.air = air);
                Probes(room, room == commons ? 2.5f : 1.5f);
            }
            Describe(settings, arrival);
            EditorSceneManager.SaveScene(scene);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(Scene, true) };
            Debug.Log($"[Udurgh] the world has {entries.Count} rooms: {string.Join(", ", entries.Select(e => (e.Door ?? "holes") + " " + e.Id))}"
                + (Away().Count > 0 ? $"; away: {string.Join(", ", Away())}" : ""));
        }

        /// <summary>Every room that is ready, by door. Says so if two rooms want the same one.</summary>
        public static List<Entry> Entries()
        {
            var entries = new List<Entry>();
            var away = Away();
            foreach (string folder in Directory.GetDirectories(RoomTools.Rooms).OrderBy(f => f, System.StringComparer.Ordinal))
            {
                string id = Path.GetFileName(folder), about = folder + "/room.json";
                if (id.StartsWith("_") || !File.Exists(about) || away.Contains(id)) continue;
                var o = JObject.Parse(File.ReadAllText(about));
                if ((bool?)o["closed"] == true) continue;
                var e = new Entry { Id = id, Title = (string)o["title"] ?? id, By = (string)o["by"] ?? "", Door = (string)o["door"] };
                e.Alone = (bool?)o["private"] == true;
                if (e.Alone && e.Door != null) throw new System.Exception($"{about}: a private room has no door");
                // A room without a door is reached by mouse holes.
                if (e.Door == null)
                {
                    entries.Add(e);
                    continue;
                }
                if (!Doors.Find(e.Door, out _, out _)) throw new System.Exception($"{about}: there is no door {e.Door}; they are L1-01 to L1-12 and L2-01 to L2-12");
                var other = entries.FirstOrDefault(x => x.Door == e.Door);
                if (other != null) throw new System.Exception($"{e.Id} and {other.Id} both want door {e.Door}; change one room.json");
                entries.Add(e);
            }
            return entries.OrderBy(e => e.Door ?? "none", System.StringComparer.Ordinal).ToList();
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
                // As loud at the back row as at the front, and gone before the next room.
                spatial.Gain = 10;
                spatial.Near = 11;
                spatial.Far = 45;
                spatial.VolumetricRadius = 1.5f;
            }
            // The player's own slider goes up steeply: at the 0.45 it comes with, films were a whisper.
            var first = new SerializedObject(brain);
            first.FindProperty("defaultVolume").floatValue = 0.7f;
            first.ApplyModifiedPropertiesWithoutUndo();
            Udon.Apply(brain);
            var spill = Udon.Add<VRCLightVolumes.LightVolumeTVGI>(new GameObject("Spill"), g =>
            {
                g.TargetLightVolumes = new VRCLightVolumes.LightVolumeInstance[0];
                g.TargetPointLightVolumes = marks.SelectMany(m => m.GetComponentsInChildren<VRCLightVolumes.PointLightVolumeInstance>(true)).ToArray();
            });
            spill.transform.SetParent(player.transform, false);
            Udon.Add<global::Cinema>(player.transform.Find("Internals").gameObject, c =>
            {
                c.director = director;
                c.ears = Object.FindObjectOfType<Earshot>(true);
                c.screens = screens.ToArray();
                c.rooms = rooms.ToArray();
                c.voices = voices;
                c.spill = spill;
                c.standby = standby;
            });
        }

        /// <summary>The intercom's stations, and what comes for thieves.</summary>
        private static void House(RoomDirector director)
        {
            var claw = Object.FindObjectOfType<Claw>(true);
            var collector = Object.FindObjectOfType<Collector>(true);
            if (claw != null && collector != null)
            {
                claw.collector = collector;
                Udon.Apply(claw);
                collector.claw = claw;
                collector.director = director;
                Udon.Apply(collector);
            }

            var stations = Object.FindObjectsOfType<Press>(true).Where(p => p.message == nameof(Intercom._Talk)).ToArray();
            if (stations.Length == 0) return;
            AudioSource Everywhere(string name, float volume)
            {
                var a = new GameObject(name).AddComponent<AudioSource>();
                a.playOnAwake = false;
                a.spatialBlend = 0;
                a.volume = volume;
                a.priority = 20;
                var spatial = a.gameObject.AddComponent<VRCSpatialAudioSource>();
                spatial.EnableSpatialization = false;
                spatial.Gain = 0;
                return a;
            }
            var go = new GameObject("Intercom");
            AudioSource voice = Everywhere("bells", 0.45f), line = Everywhere("line", 0.22f);
            voice.transform.SetParent(go.transform, false);
            line.transform.SetParent(go.transform, false);
            line.clip = RoomRig.Clip("loop_line");
            line.loop = true;
            var intercom = Udon.Add<Intercom>(go, i =>
            {
                i.ears = Object.FindObjectOfType<Earshot>(true);
                i.voice = voice;
                i.bells = RoomRig.Clip("four_bells");
                i.over = RoomRig.Clip("over");
                i.line = line;
                i.lit = director.rooms[0].GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("intercom_lit")).Select(t => t.gameObject).ToArray();
            });
            foreach (Press station in stations)
            {
                station.target = intercom;
                Udon.Apply(station);
            }
        }

        // What people have to be stopped or carried by, whatever they have set: the ground, the walls, and what they climb.
        // Any other solid thing is furniture. "box" is what a room asks for with r.collider.
        private static readonly string[] Stays =
        {
            "box", "floor", "ground", "first", "second", "roof", "wall", "walls", "wall_front", "shell", "doors", "step", "stop", "stage", "riser", "rails",
            "balcony", "proscenium", "porch", "porch_posts", "porch_doors", "window_frames", "beach", "boulders", "frame", "gums", "steps", "boardwalk",
            "hills", "hut", "holdfast", "loom_tree", "yarn_tree", "bay", "hatch", "machine", "partitions", "pool_deck", "pool_walls", "dream_pool",
            "cloud_skirting", "island", "rocks", "great_stem", "deck", "pier_house", "ironwork", "boat", "jetty", "shack", "shed", "stones", "shutter",
            "branches", "old_tree", "ruler", "ladder", "matchboxes", "dominoes", "pipes", "claw_pane keeper", "Crosswalk", "L1 gallery", "L2 gallery",
            "Crown", "Jamb", "Threshold", "Stair foundation", "Commons elbow", "vacant", "claw_machine", "phantom_door", "porch_gate", "catwalk", "bridge_landings", "rock_shelf",
            "lobby", "door_frame", "Burrow/kitchen", "parlour", "mouth", "ways_through", "ribs", "kitchen_ribs", "panelling", "rings",
            "hearth", "brick_arch", "burrow_cloud", "pane", "window_pane", "small_pane", "window_glass", "side_glass", "door_glass", "bay_glass", "evening_window",
            "lake_ice", "pool_ice", "pond_ice", "Cottage/logs", "logs_outside", "chinking", "fence", "drifts", "stoop", "chimney", "fireplace", "skin_of_ice", "Cottage/pond"
        };

        /// <summary>
        /// What each person can set for themselves. Furniture goes on the Walkthrough layer, which stops things and not
        /// people; what is drawn stays where it was, because doors are looked through with that layer off.
        /// </summary>
        private static void Comfort(RoomDirector director)
        {
            var switches = Object.FindObjectsOfType<ComfortSwitch>(true).OrderBy(s => s.which).ToArray();
            if (switches.Length == 0) return;
            int through = LayerMask.NameToLayer("Walkthrough");
            var furniture = new List<GameObject>();
            var stays = new SortedSet<string>();
            var instead = new Dictionary<Collider, Collider>();
            foreach (Room room in Object.FindObjectsOfType<Room>(true))
                foreach (Collider c in room.GetComponentsInChildren<Collider>(true))
                {
                    if (c.isTrigger || c.gameObject.layer != 0 || c.GetComponentInParent<Rigidbody>(true) != null) continue;
                    string name = c.name, plain = name.EndsWith(" keeper") ? name.Substring(0, name.Length - 7) : name;
                    if (Stays.Any(s => name == s || room.id + "/" + plain == s || name.StartsWith(s + " ") || plain.StartsWith(s + "_") && int.TryParse(plain.Substring(s.Length + 1), out _))) continue;
                    // Nothing that size is furniture: it is what people stand on, or in.
                    if (Mathf.Max(c.bounds.size.x, c.bounds.size.z) > 6 && name != "chairs")
                    {
                        stays.Add(room.id + "/" + name);
                        continue;
                    }
                    if (c.GetComponent<Renderer>() == null)
                    {
                        c.gameObject.layer = through;
                        furniture.Add(c.gameObject);
                        continue;
                    }
                    // Something that is clicked, or switches its own collider, needs the one it has.
                    if (c.GetComponentInParent<Hinge>(true) != null || c.GetComponents<UdonSharp.UdonSharpBehaviour>().Any(b => !(b is Reactor) && !(b is Swinger) && !(b is Idle)))
                    {
                        stays.Add(room.id + "/" + name);
                        continue;
                    }
                    var solid = new GameObject(name + " solid") { layer = through };
                    solid.transform.SetParent(c.transform, false);
                    var copy = (Collider)solid.AddComponent(c.GetType());
                    EditorUtility.CopySerialized(c, copy);
                    c.enabled = false;
                    furniture.Add(solid);
                    instead[c] = copy;
                }
            // What burns takes away what stops people, and gives it back.
            foreach (var fire in Object.FindObjectsOfType<Burn>(true).Where(f => f.solids.Any(instead.ContainsKey)))
            {
                fire.solids = fire.solids.Select(c => instead.TryGetValue(c, out var copy) ? copy : c).ToArray();
                Udon.Apply(fire);
            }
            var seats = Object.FindObjectsOfType<Seat>(true).Select(s => s.GetComponent<Collider>()).ToArray();
            foreach (Collider seat in seats) seat.enabled = false;
            var comforts = Udon.Add<Comforts>(new GameObject("Comforts"), c =>
            {
                c.switches = switches;
                c.portal = Object.FindObjectOfType<Portal>(true);
                c.furniture = furniture.ToArray();
                c.seats = seats;
                c.loops = Object.FindObjectsOfType<AudioSource>(true).Where(a => a.loop && a.playOnAwake && a.name.StartsWith("loop ")).ToArray();
            });
            foreach (ComfortSwitch one in switches)
            {
                one.comforts = comforts;
                Udon.Apply(one);
            }
            Debug.Log($"[Udurgh] {furniture.Count} pieces of furniture and {seats.Length} seats can be switched; solid all the same: {string.Join(", ", stays)}");
        }

        /// <summary>Lights for whoever is on the doorstep, who would be black: it moves, so nothing about it can be baked. They
        /// shine on people and on nothing else, and only while the doorstep is shown.</summary>
        public static void Welcome(Room step)
        {
            var old = step.visual.transform.Find("for whoever is here");
            if (old != null) Object.DestroyImmediate(old.gameObject);
            var both = new GameObject("for whoever is here").transform;
            both.SetParent(step.visual.transform, false);
            void Shine(string name, Vector3 to, string colour, float power)
            {
                var light = new GameObject(name).AddComponent<Light>();
                light.transform.SetParent(both, false);
                light.transform.localRotation = Quaternion.LookRotation(to);
                light.type = LightType.Directional;
                light.lightmapBakeType = LightmapBakeType.Realtime;
                light.shadows = LightShadows.None;
                light.cullingMask = LayerMask.GetMask("Player", "PlayerLocal", "MirrorReflection");
                ColorUtility.TryParseHtmlString(colour, out Color c);
                light.color = c;
                light.intensity = power;
            }
            // From over the glass and the lamp; and what the floor and the other walls throw back.
            Shine("key", new Vector3(-0.6f, -0.8f, 0.35f), "#ffe6c8", 0.75f);
            Shine("fill", new Vector3(0.7f, 0.25f, 0.55f), "#cdbfae", 0.4f);
            Shine("behind", new Vector3(0, 0.45f, -0.9f), "#cdbfae", 0.3f);
        }

        /// <summary>The room before the first, for whoever has asked to be let in and not just to arrive.</summary>
        private static void Doorstep(RoomDirector director, HomeKeeper keeper)
        {
            Room room = director.rooms.FirstOrDefault(r => r.alone);
            if (room == null) return;
            Welcome(room);
            var step = Udon.Add<global::Doorstep>(new GameObject("Doorstep keeper"), d =>
            {
                d.director = director;
                d.homes = keeper;
                d.index = System.Array.IndexOf(director.rooms, room);
            });
            foreach (Press press in room.GetComponentsInChildren<Press>(true).Where(p => p.message == nameof(global::Doorstep._Enter)))
            {
                press.target = step;
                Udon.Apply(press);
            }
            keeper.doorstep = step;
            Udon.Apply(keeper);
        }

        /// <summary>Tells every map which room each of its marks is for. One for a door that nobody lives behind stays dark.</summary>
        private static void Mapped(RoomDirector director, List<Entry> entries)
        {
            var floors = new Dictionary<string, Vector2> { ["G"] = new Vector2(-50, 4), ["L1"] = new Vector2(4, 8.5f), ["L2"] = new Vector2(8.5f, 50) };
            foreach (Whereabouts map in Object.FindObjectsOfType<Whereabouts>(true))
                Udon.Add<Whereabouts>(map.gameObject, w =>
                {
                    w.director = director;
                    w.rooms = w.keys.Select(k => floors.ContainsKey(k) ? 0 : System.Array.IndexOf(director.rooms, entries.FirstOrDefault(e => !e.Alone && (e.Door == k || e.Id == k))?.Room)).ToArray();
                    w.between = w.keys.Select(k => floors.TryGetValue(k, out Vector2 floor) ? floor : Vector2.zero).ToArray();
                });
        }

        /// <summary>Tells what flies about of the galleries' glass, and the Restorer of everything that can be put back.</summary>
        private static void Breakable(RoomDirector director, Panes panes)
        {
            if (panes != null)
            {
                Udon.Add<Panes>(panes.gameObject, p => p.director = director);
                foreach (Relay thing in director.things) Udon.Add<Relay>(thing.gameObject, r => r.panes = panes);
                foreach (Launcher launcher in Object.FindObjectsOfType<Launcher>(true)) Udon.Add<Launcher>(launcher.gameObject, l => l.panes = panes);
                foreach (Bow bow in Object.FindObjectsOfType<Bow>(true)) Udon.Add<Bow>(bow.gameObject, b => b.panes = panes);
            }
            var noise = new GameObject("Knocks");
            var voices = Enumerable.Range(0, 6).Select(i =>
            {
                var one = new GameObject("voice " + i);
                one.transform.SetParent(noise.transform, false);
                return RoomRig.Voice(one, 0.8f, 14);
            }).ToArray();
            var knocks = Udon.Add<Knocks>(noise, k =>
            {
                k.voices = voices;
                k.clips = RoomRig.Landing.SelectMany(l => l.clips).Select(RoomRig.Clip).ToArray();
            });
            foreach (Relay thing in director.things) Udon.Add<Relay>(thing.gameObject, r => r.knocks = knocks);
            // Whether somebody meant to go through a pane that has cracked already.
            var blows = Udon.Add<Blows>(new GameObject("Blows"));
            if (panes != null) Udon.Add<Panes>(panes.gameObject, p => p.blows = blows);
            foreach (Shatter one in Object.FindObjectsOfType<Shatter>(true).Where(s => s.cracked != null)) Udon.Add<Shatter>(one.gameObject, s => s.blows = blows);
            // What can be carried comes last: by then it is whole again.
            var things = Object.FindObjectsOfType<Shatter>(true).Cast<UdonSharp.UdonSharpBehaviour>()
                .Concat(Object.FindObjectsOfType<Burn>(true)).Concat(Object.FindObjectsOfType<Freeze>(true)).Concat(Object.FindObjectsOfType<Cook>(true)).Concat(Object.FindObjectsOfType<Panes>(true)).Concat(Object.FindObjectsOfType<Edible>(true)).Concat(Object.FindObjectsOfType<Clawed>(true))
                .Concat(Object.FindObjectsOfType<Lamp>(true).Where(l => !l.tough)).Concat(director.things).ToArray();
            var all = Udon.Add<Restorer>(new GameObject("Restorer"), r => r.things = things);
            var presses = Object.FindObjectsOfType<Press>(true).Where(p => p.message == nameof(Restorer._Restore)).ToArray();
            foreach (Press press in presses)
            {
                Restorer to = all;
                // Beside a bolt it is for that room and nothing else.
                Bolt bolt = press.GetComponentInParent<Bolt>(true);
                if (bolt != null)
                {
                    Room room = director.rooms[bolt.room];
                    var own = new GameObject("Restorer " + room.id);
                    own.transform.SetParent(all.transform, false);
                    to = Udon.Add<Restorer>(own, r => r.things = things.Where(t => t.GetComponentInParent<Room>(true) == room).ToArray());
                }
                press.target = to;
                Udon.Apply(press);
            }
            Debug.Log($"[Udurgh] {things.Length} things can be put back, by {presses.Length} buttons" + (panes != null ? $"; one of them is {panes.at.Length} panes" : ""));
        }

        private static void Bunny(RoomDirector director)
        {
            // One place to a room, so that meeting it is rare.
            var places = director.rooms.Select(r => r.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.StartsWith("bunny spot"))).Where(t => t != null).ToArray();
            if (places.Length == 0) return;
            var body = new GameObject("Quantum bunny");
            var figure = new GameObject("figure", typeof(MeshFilter), typeof(MeshRenderer));
            figure.transform.SetParent(body.transform, false);
            figure.transform.localScale = Vector3.one * 0.12f;
            figure.GetComponent<MeshFilter>().sharedMesh = AssetDatabase.LoadAssetAtPath<Mesh>("Assets/Udurgh/Shared/Meshes/stanford-bunny.asset");
            // Plain china, lit by the room it is in.
            RoomRig.Flat(figure.GetComponent<MeshRenderer>(), "white");
            figure.GetComponent<MeshRenderer>().lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.BlendProbes;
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
            var pins = room.GetComponentsInChildren<Launcher>(true).SelectMany(l => l.pins).Concat(room.GetComponentsInChildren<Bow>(true).Select(b => b.ray.transform.parent)).ToArray();
            return room.GetComponentsInChildren<T>(true).Where(c => c.GetComponentInParent<Relay>(true) == null
                // These go wherever somebody takes them, or runs from them.
                && c.GetComponentInParent<Collector>(true) == null && c.GetComponentInParent<HomeToken>(true) == null
                && !pins.Any(pin => c.transform.IsChildOf(pin))
                && !c.transform.IsChildOf(room.visual.transform) && (porch == null || !c.transform.IsChildOf(porch)));
        }

        /// <summary>
        /// Mouse holes come in pairs, one in each of two rooms, that have the same way. See Hole.cs. One that leads to a
        /// room that is away is a hole in the wall, and answers nobody.
        /// </summary>
        private static void Holes(RoomDirector director)
        {
            var shut = new HashSet<string>(Away().Select(id => AssetDatabase.LoadAssetAtPath<GameObject>($"{RoomTools.Rooms}{id}/{id}.prefab"))
                .Where(prefab => prefab != null).SelectMany(prefab => prefab.GetComponentsInChildren<Hole>(true)).Select(h => h.way));
            foreach (var pair in Object.FindObjectsOfType<Hole>(true).GroupBy(h => h.way))
            {
                Hole[] ends = pair.ToArray();
                if (ends.Length == 1 && shut.Contains(pair.Key))
                {
                    UdonSharpEditor.UdonSharpEditorUtility.DestroyImmediate(ends[0]);
                    continue;
                }
                if (ends.Length != 2) throw new System.Exception($"mouse holes come in pairs, and there are {ends.Length} called {pair.Key}");
                for (int i = 0; i < 2; i++)
                {
                    ends[i].director = director;
                    ends[i].far = ends[1 - i];
                    ends[i].room = System.Array.IndexOf(director.rooms, ends[1 - i].GetComponentInParent<Room>(true));
                    Udon.Apply(ends[i]);
                }
            }
        }

        /// <summary>
        /// Wormholes come in pairs as well. Whoever goes in against the way that one end faces comes out the way the other does.
        /// </summary>
        private static void Wormholes(RoomDirector director)
        {
            var ears = Object.FindObjectOfType<Earshot>(true);
            var eyes = Object.FindObjectOfType<Portal>(true);
            foreach (var pair in Object.FindObjectsOfType<Wormhole>(true).GroupBy(w => w.way))
            {
                Wormhole[] ends = pair.OrderBy(w => System.Array.IndexOf(director.rooms, w.GetComponentInParent<Room>(true))).ToArray();
                if (ends.Length == 1 && Away().Count > 0)
                {
                    ends[0].gameObject.SetActive(false);
                    continue;
                }
                if (ends.Length != 2) throw new System.Exception($"wormholes come in pairs, and there are {ends.Length} called {pair.Key}");
                Vector3 one = ends[0].arrive.forward, other = ends[1].arrive.forward;
                Vector3 across = (one - other).magnitude > 0.01f ? (one - other).normalized : Vector3.Cross(one, Vector3.up).normalized;
                for (int i = 0; i < 2; i++)
                {
                    ends[i].director = director;
                    ends[i].ears = ears;
                    ends[i].eyes = eyes;
                    ends[i].far = ends[1 - i];
                    ends[i].room = System.Array.IndexOf(director.rooms, ends[1 - i].GetComponentInParent<Room>(true));
                    ends[i].from = System.Array.IndexOf(director.rooms, ends[i].GetComponentInParent<Room>(true));
                    ends[i].mirror = across;
                    Udon.Apply(ends[i]);
                }
            }
        }

        /// <summary>The one real portal, which stands in whichever doorway somebody is at. See Portal.cs.</summary>
        public static void OpenDoors(RoomDirector director)
        {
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
                eye.useOcclusionCulling = false;
                // Not menus, nor the local player's headless body.
                eye.cullingMask = ~LayerMask.GetMask("UI", "UiMenu", "PlayerLocal", "InternalUI", "Walkthrough");
                return eye;
            }
            Earshot ears = Ears(director);
            Udon.Add<Portal>(pane, p =>
            {
                p.director = director;
                p.ins = director.rooms.Select(r => Object.FindObjectsOfType<Doorway>(true).FirstOrDefault(d => d.leadsTo == r && r != director.rooms[0])).ToArray();
                p.outs = p.ins.Select(d => d != null ? d.partner : null).ToArray();
                p.pane = seen;
                p.ears = ears;
                p.left = Eye("left eye");
                p.right = Eye("right eye");
                p.both = Eye("both eyes");
            });
        }

        /// <summary>Doubles of every loop, for hearing one room from another. See Earshot.cs.</summary>
        private static Earshot Ears(RoomDirector director)
        {
            var go = new GameObject("Earshot");
            var loops = Object.FindObjectsOfType<AudioSource>(true)
                .Where(a => a.loop && a.clip != null && a.volume > 0.01f && a.GetComponentInParent<Room>(true) != null && a.GetComponentInParent<Relay>(true) == null
                    // What is meant to be come upon is not to be heard in every room round about.
                    && a.GetComponentInParent<DontLook>(true) == null && a.GetComponentInParent<Lurker>(true) == null && a.GetComponentInParent<Collector>(true) == null)
                .OrderByDescending(a => a.volume * a.maxDistance).ToArray();
            var doubles = loops.Select(loop =>
            {
                var twin = new GameObject(loop.name);
                twin.transform.SetParent(go.transform, false);
                var a = twin.AddComponent<AudioSource>();
                EditorUtility.CopySerialized(loop, a);
                a.playOnAwake = false;
                a.volume = 0;
                var spatial = twin.AddComponent<VRCSpatialAudioSource>();
                if (loop.TryGetComponent(out VRCSpatialAudioSource own)) EditorUtility.CopySerialized(own, spatial);
                twin.SetActive(false);
                return a;
            }).ToArray();
            return Udon.Add<Earshot>(go, e =>
            {
                e.director = director;
                e.loops = loops;
                e.doubles = doubles;
                // The centrepiece is not a room anybody can be in. It is heard with the commons.
                e.rooms = loops.Select(a => Mathf.Max(0, System.Array.IndexOf(director.rooms, a.GetComponentInParent<Room>(true)))).ToArray();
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
                if (File.ReadAllText(Settings).Contains("\"centre\": \"NewYear2027\""))
                {
                    // Building its room has taken its clock and its fireworks off it.
                    EditorSceneManager.SaveOpenScenes();
                    CommonsNewYear.Install();
                }
                ShowAll(true);
                EditorSettings.enableCookiesInLightmapper = true;
                var how = RoomPreview.Settings(final ? 14 : 6, final);
                if (System.Environment.GetCommandLineArgs().Contains("-cpu")) how.lightmapper = LightingSettings.Lightmapper.ProgressiveCPU;
                Lightmapping.lightingSettings = how;
                if (System.Environment.GetCommandLineArgs().Contains("-glim"))
                {
                    Glim(final, done => EditorApplication.Exit(done ? 0 : 1));
                    return;
                }
                KeptAir.Reuse();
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

        /// <summary>
        /// The light from Glim, on the graphics card: minutes instead of an hour and more. scripts/glim.sh installs it, and
        /// docs/BAKING.md says how the two compare. It is asked by name, because most copies of the project do not have it.
        /// </summary>
        private static void Glim(bool final, System.Action<bool> then)
        {
            var start = System.Type.GetType("Udurgh.Editor.GlimBake, Udurgh.Glim.Editor")?.GetMethod("Start");
            if (start == null) throw new System.Exception("Glim is not installed; see scripts/glim.sh");
            // It has the air of every room done before KeptAir has compared them, in a form that KeptAir does not keep.
            foreach (var volume in Object.FindObjectsOfType<VRCLightVolumes.LightVolumeInstance>(true))
            {
                volume.Bake = true;
                Udon.Apply(volume);
            }
            _fromGlim = true;
            System.Action<bool> over = done =>
            {
                if (done) Finish(then);
                else then?.Invoke(false);
            };
            start.Invoke(null, new object[] { final, final ? 4096 : 2048, over });
        }

        private static bool _fromGlim;

        [MenuItem("Udurgh/Bake the world (with Glim)", priority = 23)]
        public static void BakeGlim()
        {
            ShowAll(true);
            Lightmapping.lightingSettings = RoomPreview.Settings(14, true);
            Glim(true, null);
        }

        /// <summary>Starts the bake and returns. Finish() has to run once it is done, and does so by itself if the editor stays open.</summary>
        public static void Bake(float texels, bool final)
        {
            ShowAll(true);
            EditorSettings.enableCookiesInLightmapper = true;
            Lightmapping.lightingSettings = RoomPreview.Settings(texels, final);
            KeptAir.Reuse();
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

        // The lightmapper sometimes leaves a few points thousands of times too bright, mostly in the corner of
        // something. A reflection probe that sees one lights its whole room with it.
        private const float Absurd = 50;

        /// <summary>Fills such points from what is round them, and takes the reflections again if there were any.</summary>
        private static void Mend()
        {
            int mended = 0;
            string copy = Path.GetDirectoryName(Scene).Replace('\\', '/') + "/mend.exr";
            foreach (string path in LightmapSettings.lightmaps.Select(m => AssetDatabase.GetAssetPath(m.lightmapColor)).Where(p => p.EndsWith(".exr")).Distinct())
            {
                File.Copy(path, copy, true);
                AssetDatabase.ImportAsset(copy);
                var importer = (TextureImporter)AssetImporter.GetAtPath(copy);
                importer.sRGBTexture = importer.mipmapEnabled = false;
                importer.isReadable = true;
                importer.maxTextureSize = 8192;
                importer.SetPlatformTextureSettings(new TextureImporterPlatformSettings { name = "Standalone", overridden = true, maxTextureSize = 8192, format = TextureImporterFormat.RGBAHalf });
                importer.SaveAndReimport();
                var picture = AssetDatabase.LoadAssetAtPath<Texture2D>(copy);
                int fixedHere = Mend(picture);
                if (fixedHere == 0) continue;
                mended += fixedHere;
                File.WriteAllBytes(path, picture.EncodeToEXR(Texture2D.EXRFlags.CompressZIP));
                AssetDatabase.ImportAsset(path);
            }
            AssetDatabase.DeleteAsset(copy);
            if (mended == 0) return;
            Debug.Log($"[Udurgh] mended {mended} points of the lightmaps");
            var probes = Object.FindObjectsOfType<ReflectionProbe>(true).Where(p => p.mode == UnityEngine.Rendering.ReflectionProbeMode.Baked && p.bakedTexture != null).ToArray();
            float[] strong = probes.Select(p => p.intensity).ToArray();
            // Or they would see the old ones in everything that shines.
            foreach (var probe in probes) probe.intensity = 0;
            try
            {
                foreach (var probe in probes)
                    if (!Lightmapping.BakeReflectionProbe(probe, AssetDatabase.GetAssetPath(probe.bakedTexture))) throw new System.Exception("the reflections were not taken again");
            }
            finally
            {
                for (int i = 0; i < probes.Length; i++) probes[i].intensity = strong[i];
            }
        }

        private static int Mend(Texture2D picture)
        {
            Color[] points = picture.GetPixels();
            int wide = picture.width, high = picture.height;
            var bad = new HashSet<int>(Enumerable.Range(0, points.Length).Where(i => !(points[i].maxColorComponent < Absurd)));
            int count = bad.Count;
            while (bad.Count > 0)
            {
                var good = new Dictionary<int, Color>();
                foreach (int i in bad)
                {
                    int x = i % wide, y = i / wide, n = 0;
                    Color sum = Color.clear;
                    for (int v = Mathf.Max(0, y - 1); v <= Mathf.Min(high - 1, y + 1); v++)
                        for (int u = Mathf.Max(0, x - 1); u <= Mathf.Min(wide - 1, x + 1); u++)
                            if (!bad.Contains(v * wide + u))
                            {
                                sum += points[v * wide + u];
                                n++;
                            }
                    if (n > 0) good[i] = sum / n;
                }
                if (good.Count == 0) return 0;
                foreach (var pair in good)
                {
                    points[pair.Key] = pair.Value;
                    bad.Remove(pair.Key);
                }
            }
            if (count > 0) picture.SetPixels(points);
            return count;
        }

        private static void Rest()
        {
            Mend();
            KeptAir.Remember(Lightmapping.lightingSettings.name == "final" && !_fromGlim);
            _fromGlim = false;
            Photograph();
            StaticOcclusionCulling.Clear(); // RoomTools.Still says why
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
            Wormhole[] balls = Object.FindObjectsOfType<Wormhole>(true).Where(w => w.far != null).ToArray();
            foreach (Wormhole ball in balls) ball.ball.enabled = false;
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
                foreach (Wormhole ball in balls)
                {
                    // What is seen in this one is all round the other.
                    string name = $"{Windows}/{ball.way} from {rooms.First(r => ball.transform.IsChildOf(r.transform)).id}";
                    Room there = rooms.First(r => ball.far.transform.IsChildOf(r.transform));
                    there.Air();
                    camera.transform.position = ball.far.transform.position;
                    var material = new Material(ball.ball.sharedMaterial);
                    Cubemap window = Shoot(camera, Quaternion.identity, 1024, name + ".asset"), far = Shoot(camera, Quaternion.identity, 512, name + " far.asset", Shader.Find("Hidden/Udurgh/Distance"));
                    // Nobody reads these but the graphics card, and there they are. A second one in memory is 23 MB for both balls.
                    foreach (Cubemap cube in new[] { window, far })
                    {
                        var own = new SerializedObject(cube);
                        own.FindProperty("m_IsReadable").boolValue = false;
                        own.ApplyModifiedPropertiesWithoutUndo();
                    }
                    material.SetTexture("_Window", window);
                    material.SetTexture("_Far", far);
                    material.SetFloat("_Radius", ball.radius);
                    material.SetVector("_Mirror", ball.mirror);
                    AssetDatabase.DeleteAsset(name + ".mat");
                    AssetDatabase.CreateAsset(material, name + ".mat");
                    ball.ball.sharedMaterial = material;
                }
            }
            finally
            {
                Object.DestroyImmediate(camera.gameObject);
                foreach (var pane in Object.FindObjectsOfType<Doorway>(true).Select(d => d.transform.Find("view").gameObject)) pane.SetActive(true);
                foreach (Wormhole ball in balls) ball.ball.enabled = true;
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

        /// <summary>Six photographs, turned so the cubemap's own axes are the doorway's. how: a shader to draw everything with instead.</summary>
        private static Cubemap Shoot(Camera camera, Quaternion look, int size, string path, Shader how = null)
        {
            // How far off things are cannot be packed, nor averaged where one is in front of another.
            var cube = new Cubemap(size, how == null ? TextureFormat.RGBAHalf : TextureFormat.RHalf, how == null);
            var target = new RenderTexture(size, size, 24, RenderTextureFormat.ARGBHalf, RenderTextureReadWrite.Linear) { antiAliasing = how == null ? 4 : 1 };
            Color empty = camera.backgroundColor;
            if (how != null) camera.backgroundColor = Color.white * camera.farClipPlane;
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
                if (how == null) camera.Render();
                else camera.RenderWithShader(how, "");
                RenderTexture.active = target;
                flat.ReadPixels(new Rect(0, 0, size, size), 0, 0);
                RenderTexture.active = null;
                Color[] from = flat.GetPixels(), to = new Color[from.Length];
                // A cubemap's rows run from the top.
                for (int y = 0; y < size; y++) System.Array.Copy(from, y * size, to, (size - 1 - y) * size, size);
                cube.SetPixels(to, face);
            }
            camera.targetTexture = null;
            camera.backgroundColor = empty;
            Object.DestroyImmediate(target);
            Object.DestroyImmediate(flat);
            cube.Apply(how == null);
            if (how == null) EditorUtility.CompressCubemapTexture(cube, TextureFormat.BC6H, TextureCompressionQuality.Normal);
            AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(cube, path);
            return cube;
        }
    }
}
