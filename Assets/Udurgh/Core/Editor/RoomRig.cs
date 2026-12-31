using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json.Linq;
using UdonSharp;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using VRC.Dynamics;
using VRC.SDK3.Components;
using VRC.SDK3.Dynamics.Contact.Components;
using VRCLightVolumes;

namespace Udurgh.Editor
{
    /// <summary>
    /// What the words in a rig file mean. A part or a spot may carry any of the words below, each with
    /// its own settings; that is the whole of how a model gets behaviour, so somebody who has never
    /// opened Unity can ask for it. docs/RIG.md lists them for people.
    /// </summary>
    public class RoomRig
    {
        private const string Audio = "Assets/Udurgh/Shared/Audio/";
        private const string Materials = RigMaterials.Shared;

        /// <summary>Everything an avatar can reach out with, and everything that can be thrown or swung.</summary>
        private static readonly string[] Reach =
        {
            "Hand", "Finger", "Foot", "Head", "Torso", "Weapon", "Shield", "Projectile", "Damage", "DamageBlunt", "DamageSharp",
        };

        public GameObject Root;
        public Transform Visual, Logic, Porch;
        public Room Room;
        public readonly Dictionary<string, GameObject> Made = new Dictionary<string, GameObject>();
        public readonly List<UdonSharpBehaviour> Listeners = new List<UdonSharpBehaviour>();

        // -- parts ----------------------------------------------------------------------------------

        /// <summary>Whether anything on this object has to go on running, for everyone, while nobody looks.</summary>
        public static bool NeedsNetwork(JObject o) =>
            new[] { "lamp", "shatter", "flame", "edible", "grab", "toggle", "dimmer", "board_game", "pool", "darts", "claw", "collector", "launcher", "bow", "carry_home", "hinge" }.Any(k => o[k] != null)
            || (string)o["kind"] == "flame" || (string)o["kind"] == "arcade";

        public static bool Moves(JObject o) =>
            new[] { "swing", "idle", "edible", "grab", "shatter", "loose", "guest", "bloom", "shy", "carry_home", "comfort", "collector", "launcher", "bow", "hinge" }.Any(k => o[k] != null) || o["parent"] != null;

        /// <summary>Second pass, once every part exists: gives one part what its rig asks for.</summary>
        public void Dress(GameObject go, JObject o)
        {
            // These have to do with what the others make of it.
            var last = new[] { "burn", "freeze", "tether" }.Concat(o["grab"] != null ? new[] { "shatter" } : new string[0]).ToArray();
            foreach (var word in o.Properties().OrderBy(p => last.Contains(p.Name)).Select(p => new KeyValuePair<string, JToken>(p.Name, p.Value)).ToArray())
            {
                var s = word.Value as JObject ?? new JObject();
                bool plain = word.Value.Type == JTokenType.Boolean && !(bool)word.Value;
                if (plain) continue;
                switch (word.Key)
                {
                    case "touch": Listen(go, s, null, null, null); break;
                    case "swing": Swing(go, s); break;
                    case "idle": Idle(go, s); break;
                    case "lamp": Lamp(go, s); break;
                    case "water": Water(go, s); break;
                    case "shatter": Shatter(go, s, o["grab"] != null); break;
                    case "burn": Burn(go, s); break;
                    case "freeze": Freeze(go, s); break;
                    case "hinge": Hinge(go, s); break;
                    case "claws": Claws(go, s); break;
                    case "edible": Edible(go, s); break;
                    case "grab": Grab(go, s); break;
                    case "cook": Cook(go, s); break;
                    case "toggle": Toggle(go, s); break;
                    case "dimmer": Dimmer(go, s); break;
                    case "clock": Clock(go, s); break;
                    case "sender": Send(go, s); break;
                    case "sound": Loop(go, s); break;
                    case "bits": Bits(go, s); break;
                    case "home": Home(go, s); break;
                    case "carry_home": CarryHome(go); break;
                    case "press": Press(go, s); break;
                    case "hole": Hole(go, s); break;
                    case "seat": Seat(go, s); break;
                    case "mirror": Mirror(go, s); break;
                    case "guest": Guest(go, s); break;
                    case "flash": Flash(go, s); break;
                    case "bloom": Bloom(go, s); break;
                    case "shy": Shy(go, s); break;
                    case "trace": Trace(go, s); break;
                    case "screen": Screen(go, s); break;
                    case "board_game": BoardGame(go, s); break;
                    case "pool": Pool(go, s); break;
                    case "darts": Darts(go, s); break;
                    case "claw": Claw(go, s); break;
                    case "comfort": Comfort(go, s); break;
                    case "collector": Collector(go, s); break;
                    case "launcher": Launcher(go, s); break;
                    case "bow": Bow(go, s); break;
                    case "tether": Tether(go, s); break;
                    case "whereabouts": Whereabouts(go, s); break;
                }
            }
        }

        public void Spot(GameObject go, JObject o)
        {
            switch ((string)o["kind"])
            {
                case "spawn": Room.spawn = go.transform; break;
                case "touch": Listen(go, o, null, null, null); break;
                case "sender": Send(go, o); break;
                case "sound": Loop(go, o); break;
                case "bits": Bits(go, o); break;
                case "seat": Seat(go, o); break;
                case "flame": Flame(go, o); break;
                case "glow": Glow(go, Vector3.zero, o); break;
                case "probe": Probe(go, o); break;
                case "mirror": Mirror(go, o); break;
                case "cabbage": Cabbage(go, o); break;
                case "bunny": go.name = "bunny spot"; break;
                case "arcade": Arcade(go, o); break;
                case "controls":
                    // WorldTools hangs the video player's buttons here, this many metres wide.
                    go.name = "cinema controls";
                    go.transform.localScale = Vector3.one * F(o, "width", 1);
                    break;
                case "board":
                case "hop_board":
                case "way":
                case "directory":
                case "homeworld":
                case "licence":
                case "departures":
                case "lock":
                    // Boards hangs the words here, and stands the portal there. Residents hangs who lives where. A lock is
                    // where the bolt goes of a room that has no door to put it by.
                    go.name = (string)o["kind"] + " place";
                    break;
                case "dev":
                    // DevRoom puts the words and the charts on it.
                    go.name = "dev " + o["name"];
                    break;
                case "art":
                    // Pictures makes the frame, and Gallery fetches what hangs in it.
                    go.name = "art " + o["name"];
                    break;
                case "portal": Portal(go, o); break;
                case "wormhole": Wormhole(go, o); break;
                case "tops": Tops(go, o); break;
                case "jam": Jam(go, o); break;
                case "empty": break;
                default: Debug.LogWarning($"[Udurgh] {Root.name}: nothing here is called {o["kind"]}"); break;
            }
        }

        /// <summary>A way out to another world that is always open. s: world, its id.</summary>
        private static void Portal(GameObject go, JObject s)
        {
            var trigger = go.AddComponent<BoxCollider>();
            trigger.isTrigger = true;
            trigger.center = Vector3.up;
            trigger.size = new Vector3(1, 2, 0.8f);
            var way = go.AddComponent<VRCPortalMarker>();
            way.roomId = (string)s["world"];
        }

        // -- hearing contacts -------------------------------------------------------------------------

        /// <summary>
        /// A Reactor with its receiver. s: tags, radius, size, at, sounds, reach (metres heard), burst,
        /// cooldown. Without a shape it takes the object's own bounds.
        /// </summary>
        private Reactor Listen(GameObject go, JObject s, UdonSharpBehaviour target, string any, string mine, string[] tags = null)
        {
            Reactor old = go.GetComponent<Reactor>();
            if (old != null)
            {
                // One object, two answers (a lamp that also swings): the second listens from a child.
                var child = new GameObject(go.name + " touch");
                child.transform.SetParent(go.transform, false);
                CopyBounds(go, child, out Vector3 c, out Vector3 z);
                s = (JObject)s.DeepClone();
                if (s["radius"] == null && s["size"] == null) { s["size"] = Arr(z); s["at"] = Arr(c); }
                go = child;
            }
            var receiver = go.AddComponent<VRCContactReceiver>();
            receiver.collisionTags = new List<string>(s["tags"] != null ? s["tags"].Select(t => (string)t) : tags ?? Reach);
            Shape(receiver, go, s);
            receiver.allowSelf = receiver.allowOthers = true;
            receiver.localOnly = false;
            receiver.contentTypes = DynamicsUsageFlags.Everything;
            receiver.receiverType = ContactReceiver.ReceiverType.Constant;
            EditorUtility.SetDirty(receiver);
            return Udon.Add<Reactor>(go, r =>
            {
                r.target = target;
                r.anyEvent = any ?? "";
                r.mineEvent = mine ?? "";
                r.cooldown = F(s, "cooldown", 0.1f);
                if (s["sounds"] != null)
                {
                    r.clips = Takes(s["sounds"].Select(n => (string)n).ToList()).Select(Clip).Where(c => c != null).ToArray();
                    r.voice = Voice(go, F(s, "volume", 0.7f), F(s, "reach", 8));
                    r.pitchSpread = F(s, "pitch", 0.07f);
                }
                if (s["burst"] != null)
                {
                    r.burst = Burst(go.transform, (string)s["burst"], s["burstcolour"]);
                    r.burstCount = (int)F(s, "count", 8);
                }
            });
        }

        /// <summary>A Reactor for something that is not in any rig: a box that hears blows and answers taps.</summary>
        public static Reactor Hear(GameObject go, Vector3 size, string[] sounds, float volume, UdonSharpBehaviour target, string mine) =>
            new RoomRig().Listen(go, new JObject { ["size"] = Arr(size), ["sounds"] = new JArray(sounds), ["volume"] = volume, ["cooldown"] = 0.12f }, target, null, mine);

        private static JArray Arr(Vector3 v) => new JArray(v.x, v.y, v.z);

        private static void CopyBounds(GameObject from, GameObject to, out Vector3 centre, out Vector3 size)
        {
            var mesh = from.GetComponent<MeshFilter>();
            Bounds b = mesh != null && mesh.sharedMesh != null ? mesh.sharedMesh.bounds : new Bounds(Vector3.zero, Vector3.one * 0.5f);
            centre = b.center;
            size = b.size;
        }

        private static void Shape(ContactBase contact, GameObject go, JObject s)
        {
            Outline(contact, go, s);
            if (contact.shapeType == ContactBase.ShapeType.Box && Mathf.Max(contact.size.x, contact.size.y, contact.size.z) > Widest + 0.01f)
                Debug.LogWarning("[Udurgh] " + go.name + " is " + contact.size + " and only listens in the middle " + Widest + " m of it");
        }

        private static void Outline(ContactBase contact, GameObject go, JObject s)
        {
            Vector3 at = V(s["at_local"] ?? s["at"] ?? null, Vector3.zero);
            if ((string)s["kind"] != null) at = V(s["at_local"], Vector3.zero);
            if (s["radius"] != null)
            {
                contact.shapeType = ContactBase.ShapeType.Sphere;
                contact.radius = (float)s["radius"];
                contact.position = at;
            }
            else if (s["size"] != null)
            {
                contact.shapeType = ContactBase.ShapeType.Box;
                contact.size = V(s["size"], Vector3.one);
                contact.position = at;
            }
            else
            {
                CopyBounds(go, go, out Vector3 centre, out Vector3 size);
                contact.shapeType = ContactBase.ShapeType.Box;
                contact.size = Vector3.Max(size + Vector3.one * F(s, "margin", 0.03f), Vector3.one * 0.08f);
                contact.position = centre + V(s["at_local"], Vector3.zero);
            }
        }

        // -- the words ----------------------------------------------------------------------------------

        private void Swing(GameObject go, JObject s)
        {
            var swinger = Udon.Add<Swinger>(go, w =>
            {
                w.body = go.transform;
                w.stiffness = F(s, "stiffness", 30);
                w.damping = F(s, "damping", 1.6f);
                w.push = F(s, "push", 60);
                w.limit = F(s, "limit", 40);
                w.hangs = s["stands"] == null;
            });
            var r = Listen(go, s, swinger, "_Touched", null, Reach.Concat(new[] { "Wind" }).ToArray());
            Udon.Add<Swinger>(go, w => w.reactor = r);
        }

        private void Idle(GameObject go, JObject s)
        {
            Udon.Add<Idle>(go, i =>
            {
                i.spin = V(s["spin"] is JValue round ? new JArray(0, (float)round, 0) : s["spin"], Vector3.zero);
                i.bob = V(s["bob"], Vector3.zero);
                i.rock = V(s["rock"], Vector3.zero);
                i.period = F(s, "period", 4);
                i.offset = F(s, "offset", 0);
            });
        }

        private void Lamp(GameObject go, JObject s)
        {
            var lights = new List<PointLightVolumeInstance>();
            if (s["light"] is JObject l) lights.Add(Glow(go, V(l["at"], Vector3.zero), l));
            var r0 = go.GetComponent<Renderer>();
            string bulb = (string)s["bulb"];
            int slot = 0;
            if (r0 != null && bulb != null)
                for (int i = 0; i < r0.sharedMaterials.Length; i++)
                    if (r0.sharedMaterials[i].name == bulb) slot = i;
            var renderers = new List<Renderer>();
            if (r0 != null) renderers.Add(r0);
            if (s["also"] != null) renderers.AddRange(s["also"].Select(n => Made[(string)n].GetComponent<Renderer>()));
            Color glow = r0 != null ? r0.sharedMaterials[slot].GetColor("_EmissionColor") : Color.white;
            var voice = Voice(go, 0.5f, 8);
            var lamp = Udon.Add<Lamp>(go, a =>
            {
                a.bulbs = renderers.ToArray();
                a.slot = slot;
                a.glow = glow;
                a.lights = lights.ToArray();
                a.voice = voice;
                a.click = Clip("click");
                a.fizz = Clip("spark");
                a.sparks = s["dry"] == null ? Burst(go.transform, "sparks", null) : null;
                a.on = s["off"] == null;
                a.tough = s["tough"] != null;
                a.blow = F(s, "blow", 0);
                a.pop = Clip("bulb_pop");
                a.glass = s["tough"] == null ? Burst(go.transform, "shards", null) : null;
                a.tap = s["notap"] == null;
            }, "Switch", 1.5f);
            Interactable(go, s);
            var r = Listen(go, s, lamp, "_Touched", "_Mine",
                new[] { "Finger", "Hand", "Head", "Weapon", "Projectile", "Damage", "DamageBlunt", "DamageSharp", "Water", "Wet" });
            Udon.Add<Lamp>(go, a => a.reactor = r);
            EditorUtility.SetDirty(go);
        }

        private void Water(GameObject go, JObject s)
        {
            CopyBounds(go, go, out Vector3 centre, out Vector3 size);
            var ripples = Udon.Add<Ripples>(go, w =>
            {
                w.water = go.GetComponent<Renderer>();
                w.rain = F(s, "rain", 0);
                w.rainSize = new Vector2(size.x, size.z);
            });
            // A slab at the surface, so a hand held still under it does not go on splashing.
            float deep = F(s, "deep", 0.3f);
            var zone = new JObject(s) { ["size"] = Arr(new Vector3(size.x, 0.12f, size.z)), ["at_local"] = Arr(centre) };
            if (zone["sounds"] == null) zone["sounds"] = deep < 0.4f ? new JArray("splash_0", "splash_1", "splash_2", "splash_3") : new JArray("splash_2", "plunge_0", "plunge_1");
            if (zone["burst"] == null) zone["burst"] = "drops";
            zone.Remove("at");
            string[] hears = Reach.Concat(new[] { "Consumable", "ConsumableFood", "Fire" }).ToArray();
            void Wets(GameObject from, Vector3 at, Vector3 wide)
            {
                var wet = from.AddComponent<VRCContactSender>();
                wet.shapeType = ContactBase.ShapeType.Box;
                wet.size = new Vector3(wide.x, deep, wide.z);
                wet.position = at - Vector3.up * deep * 0.5f;
                wet.collisionTags = new List<string>(s["send"] != null ? s["send"].Select(t => (string)t) : new[] { "Water", "Wet" });
                wet.contentTypes = DynamicsUsageFlags.Everything;
            }
            if (Mathf.Max(size.x, size.z) <= Widest)
            {
                var r = Listen(go, zone, ripples, "_Touched", null, hears);
                Udon.Add<Ripples>(go, w => w.reactor = r);
                Wets(go, centre, size);
                return;
            }
            Vector3 patch = Vector3.Min(size, new Vector3(Widest, 1, Widest));
            var near = new Transform[3];
            var ears = new Reactor[3];
            for (int i = 0; i < 3; i++)
            {
                GameObject one = Patch(go, go.name + " patch " + i, centre);
                var here = new JObject(zone) { ["size"] = Arr(new Vector3(patch.x, 0.12f, patch.z)), ["at_local"] = Arr(Vector3.zero) };
                ears[i] = Listen(one, here, ripples, "_Touched" + i, null, hears);
                Wets(one, Vector3.zero, patch);
                near[i] = one.transform;
            }
            Udon.Add<Ripples>(go, w => w.patches = ears);
            Udon.Add<Shallows>(go, w =>
            {
                w.mine = new[] { near[0] };
                w.thing = near[1];
                w.other = near[2];
                w.middle = centre;
                w.slack = new Vector2(size.x - patch.x, size.z - patch.z) / 2;
                w.patch = new Vector2(patch.x, patch.z);
            });
        }

        /// <summary>VRChat makes any wider contact this wide, without a word.</summary>
        private const float Widest = 6;

        private static GameObject Patch(GameObject on, string name, Vector3 at)
        {
            var one = new GameObject(name);
            one.transform.SetParent(on.transform, false);
            one.transform.localPosition = at;
            return one;
        }

        /// <summary>What each thing sounds like, and what flies off it. The first sound is a crack, the second the end of it.</summary>
        private static readonly Dictionary<string, string[]> Breaks = new Dictionary<string, string[]>
        {
            { "glass", new[] { "glass_2", "glass_smash", "shards", null } },
            { "china", new[] { "china_1", "china_smash", "shards", "#f4efe4" } },
            { "wood", new[] { "wood_1", "wood_smash", "splinters", null } },
            { "plaster", new[] { "wood_0", "china_smash", "dust", "#e8e2d6" } },
            { "ice", new[] { "ice_sets", "glass_1", "shards", "#e4f5ff" } },
        };

        /// <summary>The way through something flat, however it was turned when it was made, or zero for what is not flat.</summary>
        private static Vector3 Through(GameObject go)
        {
            var mesh = go.TryGetComponent(out MeshFilter filter) ? filter.sharedMesh : null;
            if (mesh == null) return Vector3.zero;
            Vector3[] at = mesh.vertices;
            int[] of = mesh.triangles;
            var faces = Enumerable.Range(0, of.Length / 3).Select(i => Vector3.Cross(at[of[i * 3 + 1]] - at[of[i * 3]], at[of[i * 3 + 2]] - at[of[i * 3]])).OrderByDescending(n => n.sqrMagnitude).ToArray();
            if (faces.Length == 0) return Vector3.zero;
            Vector3 way = faces[0].normalized, sum = Vector3.zero;
            foreach (Vector3 n in faces.Where(n => Mathf.Abs(Vector3.Dot(n.normalized, way)) > 0.9f)) sum += n * Mathf.Sign(Vector3.Dot(n, way));
            return sum.magnitude > 0.5f * faces.Sum(n => n.magnitude) ? sum.normalized : Vector3.zero;
        }

        /// <summary>s: of, cracked, broken, mends, blow, open, count, shardcolour. carried: it is a thing that is picked up.</summary>
        private void Shatter(GameObject go, JObject s, bool carried)
        {
            GameObject cracked = s["cracked"] != null ? Made[(string)s["cracked"]] : null;
            GameObject broken = s["broken"] != null ? Made[(string)s["broken"]] : null;
            string of = (string)s["of"] ?? "glass";
            if (!Breaks.TryGetValue(of, out string[] how)) throw new Exception($"{Root.name}: {go.name} is to break like {of}, and nobody knows how that is; there are {string.Join(", ", Breaks.Keys)}");
            CopyBounds(go, go, out Vector3 centre, out Vector3 size);
            // The script outlives the pane, so it lives beside it; or on what is carried, whose looks are then a child of it.
            var keeper = new GameObject(go.name + " keeper");
            keeper.transform.SetParent(carried ? go.transform : Logic, false);
            keeper.transform.SetPositionAndRotation(go.transform.position, go.transform.rotation);
            GameObject whole = carried ? Looks(go) : go;
            BoxCollider blocker = null;
            if (s["open"] == null && !carried)
            {
                blocker = keeper.AddComponent<BoxCollider>();
                blocker.center = centre;
                blocker.size = Vector3.Max(size, Vector3.one * 0.03f);
            }
            var voice = Voice(keeper, 0.9f, 14);
            var shards = Burst(keeper.transform, how[2], s["shardcolour"] ?? (how[3] == null ? null : new JValue(how[3])));
            shards.transform.localPosition = centre;
            var glass = Udon.Add<Shatter>(keeper, g =>
            {
                g.whole = whole;
                g.cracked = cracked;
                g.broken = broken;
                g.voice = voice;
                g.crackSound = Clip(how[0]);
                // A pane comes down in sheets, and a scent bottle does not.
                g.breakSound = Clip(of != "glass" ? how[1] : size.magnitude > 0.55f ? "pane_smash" : "glass_crash");
                g.blocker = blocker;
                g.shards = shards;
                g.shardCount = (int)F(s, "count", 40);
                g.blow = F(s, "blow", 0);
                g.mends = F(s, "mends", 600);
                if (!carried) return;
                g.carried = go.GetComponent<VRCPickup>();
                g.relay = go.GetComponent<Relay>();
            });
            if (s["guards"] != null) Udon.Add<Shatter>(keeper, g => g.guarded = Made[(string)s["guards"]].GetComponent<Relay>());
            if (s["key"] != null) Udon.Add<Tether>(((Tether)Made[(string)s["key"]].GetComponent<Relay>().target).gameObject, t => t.glass = glass);
            var zone = new JObject { ["size"] = Arr(Vector3.Max(size, Vector3.one * 0.08f)), ["at_local"] = Arr(centre), ["volume"] = 0.35f,
                ["sounds"] = of == "wood" ? new JArray("wood_0", "wood_1") : of == "china" || of == "plaster" ? new JArray("china_0", "china_1") : new JArray("tink_0", "tink_1", "tink_2") };
            var r = Listen(keeper, zone, glass, "_Touched", "_Struck");
            Udon.Add<Shatter>(keeper, g =>
            {
                g.reactor = r;
                g.through = Through(go);
            });
            if (carried)
            {
                Udon.Add<Relay>(go, l => l.fragile = glass);
                if (broken != null)
                {
                    GameObjectUtility.SetStaticEditorFlags(broken, 0);
                    // It lies where the thing came down, and that may be in another room, while this one is hidden.
                    broken.transform.SetParent(go.transform, true);
                }
            }
            if (cracked != null) cracked.SetActive(false);
            if (broken != null) broken.SetActive(false);
        }

        /// <summary>Hands what is seen of a thing, and the parts that hang on it, to a child that can be hidden without it.</summary>
        private GameObject Looks(GameObject go)
        {
            var parts = new HashSet<GameObject>(Made.Values);
            var hang = go.transform.Cast<Transform>().Where(t => parts.Contains(t.gameObject)).ToArray();
            var looks = new GameObject("looks") { layer = go.layer };
            looks.transform.SetParent(go.transform, false);
            foreach (Transform one in hang) one.SetParent(looks.transform, true);
            var filter = go.GetComponent<MeshFilter>();
            var skin = go.GetComponent<MeshRenderer>();
            if (filter == null || skin == null) return looks;
            EditorUtility.CopySerialized(filter, looks.AddComponent<MeshFilter>());
            EditorUtility.CopySerialized(skin, looks.AddComponent<MeshRenderer>());
            UnityEngine.Object.DestroyImmediate(skin);
            UnityEngine.Object.DestroyImmediate(filter);
            return looks;
        }

        /// <summary>s: takes, burnt, also, flame (how high, against what suits its size), damp, returns.</summary>
        private void Burn(GameObject go, JObject s)
        {
            var whole = new List<GameObject> { go };
            if (s["also"] != null) whole.AddRange(s["also"].Select(n => Made[(string)n]));
            GameObject burnt = s["burnt"] != null ? Made[(string)s["burnt"]] : null;
            var skins = whole.SelectMany(g => g.GetComponentsInChildren<MeshRenderer>(true)).Distinct().ToArray();
            if (skins.Length == 0) throw new Exception($"{Root.name}: {go.name} is to burn, and there is nothing of it to see");
            Bounds b = skins[0].bounds;
            foreach (var skin in skins) b.Encapsulate(skin.bounds);
            var keeper = new GameObject(go.name + " fire");
            keeper.transform.SetParent(Logic, false);
            keeper.transform.position = b.center;
            var burning = new GameObject("burning");
            burning.transform.SetParent(keeper.transform, false);
            float high = F(s, "flame", 1) * Mathf.Clamp(b.size.y * 0.7f, 0.22f, 1.5f);
            int many = Mathf.Clamp(Mathf.RoundToInt((b.size.x + b.size.z) * (b.size.y + 0.3f) * 2.5f), 3, 10);
            for (int i = 0; i < many; i++)
            {
                // Round and round, and further in the higher up.
                float up = Mathf.Repeat(i * 0.618f, 1) * 0.72f, out_ = Mathf.Sqrt((i + 0.5f) / many) * 0.42f * (1 - 0.7f * up), tall = high * (0.65f + 0.5f * Mathf.Repeat(i * 0.37f, 1));
                var card = new GameObject("flame", typeof(MeshFilter), typeof(MeshRenderer));
                card.transform.SetParent(burning.transform, false);
                card.transform.localPosition = new Vector3(Mathf.Cos(i * 2.4f) * out_ * b.size.x, (up - 0.5f) * b.size.y, Mathf.Sin(i * 2.4f) * out_ * b.size.z);
                card.transform.localScale = new Vector3(tall * 0.75f, tall, 1);
                card.GetComponent<MeshFilter>().sharedMesh = Card();
                Flat(card.GetComponent<MeshRenderer>(), "flame");
            }
            var hot = burning.AddComponent<VRCContactSender>();
            hot.shapeType = ContactBase.ShapeType.Box;
            hot.size = Vector3.Min(b.size + Vector3.one * 0.12f, Vector3.one * 5);
            hot.collisionTags = new List<string> { "Fire", "Hot" };
            hot.contentTypes = DynamicsUsageFlags.Everything;
            Glow(burning, Vector3.up * b.size.y * 0.25f, new JObject { ["colour"] = "#ff8a3c", ["power"] = 2 + 3 * high, ["reach"] = 4 + 2 * high, ["bulb"] = 0.25f });
            Loop(burning, new JObject { ["clip"] = "loop_fire", ["volume"] = 0.8f, ["reach"] = 14, ["near"] = 1 });
            foreach (string of in new[] { "embers", "smoke" })
            {
                var air = new GameObject(of);
                air.transform.SetParent(burning.transform, false);
                air.transform.localPosition = Vector3.up * b.size.y * 0.35f;
                Bits(air, new JObject { ["of"] = of, ["size"] = Arr(Vector3.Max(b.size * 0.7f, Vector3.one * 0.15f)) });
            }
            burning.SetActive(false);
            var voice = Voice(keeper, 0.8f, 12);
            var puff = Burst(keeper.transform, "smoke", null);
            var fire = Udon.Add<Burn>(keeper, f =>
            {
                f.whole = whole.ToArray();
                f.burnt = burnt;
                f.burning = burning;
                f.skins = skins;
                f.smoke = puff;
                f.voice = voice;
                f.catches = Clip("ignite");
                f.hisses = Clip("hiss");
                f.takes = F(s, "takes", 14);
                f.damp = F(s, "damp", 60);
                f.returns = F(s, "returns", 0);
            });
            Vector3 catches = s["at_local"] != null ? keeper.transform.InverseTransformPoint(go.transform.TransformPoint(V(s["at_local"], Vector3.zero))) : Vector3.zero;
            var r = Listen(keeper, new JObject { ["size"] = s["size"] ?? Arr(Vector3.Min(b.size + Vector3.one * 0.06f, Vector3.one * 6)), ["at_local"] = Arr(catches), ["cooldown"] = 0.15f },
                fire, null, "_Mine", new[] { "Fire", "Water", "Wet" });
            Udon.Add<Burn>(keeper, f => f.reactor = r);
            if (burnt != null) burnt.SetActive(false);
        }

        /// <summary>s: ice, thaws. On water: what listens and wets there stops while it is hard.</summary>
        private void Freeze(GameObject go, JObject s)
        {
            GameObject ice = Made[(string)s["ice"]];
            CopyBounds(go, go, out Vector3 centre, out Vector3 size);
            var keeper = new GameObject(go.name + " frost");
            keeper.transform.SetParent(Logic, false);
            keeper.transform.SetPositionAndRotation(go.transform.position, go.transform.rotation);
            var voice = Voice(keeper, 0.9f, 14, 2);
            var frost = Burst(keeper.transform, "snow", null);
            frost.transform.localPosition = centre;
            var shape = frost.shape;
            shape.shapeType = ParticleSystemShapeType.Box;
            shape.scale = new Vector3(size.x * 0.8f, size.z * 0.8f, 0.1f);
            var cold = Udon.Add<Freeze>(keeper, f =>
            {
                f.ice = ice;
                f.ears = go.GetComponentsInChildren<VRCContactReceiver>(true);
                f.mouths = go.GetComponentsInChildren<VRCContactSender>(true);
                f.voice = voice;
                f.sets = Clip("ice_sets");
                f.melts = Clip("drip_1");
                f.frost = frost;
                f.thaws = F(s, "thaws", 120);
            });
            // A wide water listens for this too in a patch that goes with whoever is there.
            var along = go.GetComponent<Shallows>();
            GameObject ear = along == null ? keeper : Patch(keeper, keeper.name + " patch", centre);
            var zone = new JObject { ["size"] = Arr(Vector3.Min(new Vector3(size.x, Mathf.Max(size.y, 0.3f), size.z), Vector3.one * Widest)), ["at_local"] = Arr(along == null ? centre : Vector3.zero), ["cooldown"] = 0.3f };
            var r = Listen(ear, zone, cold, null, "_Mine", new[] { "Cold", "Freezer", "Fire", "Hot" });
            if (along != null) Udon.Add<Shallows>(go, w => w.mine = w.mine.Append(ear.transform).ToArray());
            Udon.Add<Freeze>(keeper, f => f.reactor = r);
            Room.listeners = (Room.listeners ?? new UdonSharpBehaviour[0]).Append(cold).ToArray();
            ice.SetActive(false);
        }

        /// <summary>s: open (degrees), axis (x, y or z), or slide (metres), seconds, text, sound, shuts.</summary>
        private void Hinge(GameObject go, JObject s)
        {
            CopyBounds(go, go, out Vector3 centre, out Vector3 size);
            int about = Mathf.Max(0, "xyz".IndexOf((string)s["axis"] ?? "y", StringComparison.Ordinal));
            var voice = Voice(go, 0.5f, 9);
            var solids = go.GetComponentsInChildren<Collider>(true).Where(c => !c.isTrigger).ToArray();
            // Round all of it, or a click would have to find the frame.
            var box = go.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.center = centre;
            box.size = Vector3.Max(size + Vector3.one * 0.01f, Vector3.one * 0.06f);
            Vector3 axis = Vector3.zero;
            axis[about] = 1;
            Vector3 slide = V(s["slide"], Vector3.zero);
            var hinge = Udon.Add<Hinge>(go, h =>
            {
                h.slide = slide;
                h.axis = axis;
                h.open = F(s, "open", 75);
                h.seconds = Mathf.Max(0.1f, F(s, "seconds", 0.7f));
                h.solids = solids;
                h.voice = voice;
                h.creak = Clip((string)s["sound"] ?? "creak_0");
                h.shuts = Clip((string)s["shuts"] ?? "wood_0");
            }, (string)s["text"] ?? "Open or shut", 2.2f);
            // A finger opens it at the edge that swings, where the handle is.
            Vector3 low = centre - size / 2, high = centre + size / 2, far = Vector3.zero, zone = Vector3.zero;
            int wide = Enumerable.Range(0, 3).Where(i => i != about).OrderByDescending(i => Mathf.Max(Mathf.Abs(low[i]), Mathf.Abs(high[i]))).First();
            for (int i = 0; i < 3; i++)
            {
                far[i] = i == wide ? (Mathf.Abs(low[i]) > Mathf.Abs(high[i]) ? low[i] + size[i] * 0.08f : high[i] - size[i] * 0.08f) : centre[i];
                zone[i] = i == wide ? Mathf.Clamp(size[i] * 0.2f, 0.06f, 0.16f) : Mathf.Clamp(size[i], 0.08f, 0.5f);
            }
            // A drawer has its handle on the side it comes out at.
            if (slide != Vector3.zero)
                for (int i = 0; i < 3; i++)
                {
                    bool out_ = Mathf.Abs(slide[i]) > slide.magnitude * 0.7f;
                    far[i] = !out_ ? centre[i] : slide[i] > 0 ? high[i] : low[i];
                    zone[i] = out_ ? 0.08f : Mathf.Clamp(size[i], 0.08f, 0.5f);
                }
            var r = Listen(go, new JObject { ["size"] = Arr(zone), ["at_local"] = Arr(far), ["cooldown"] = 1 }, hinge, null, "_Mine", new[] { "Finger" });
            Udon.Add<Hinge>(go, h => h.reactor = r);
        }

        private void Edible(GameObject go, JObject s)
        {
            var stages = new List<GameObject> { go };
            if (s["stages"] != null) stages.AddRange(s["stages"].Select(n => Made[(string)n]));
            else
            {
                // Gone in one bite. The last stage is what is left, and there has to be one, or there is nothing to bite off.
                var none = new GameObject(go.name + " eaten");
                none.transform.SetPositionAndRotation(go.transform.position, go.transform.rotation);
                stages.Add(none);
            }
            // The pickup is an empty that carries the stages, because a synced script and a
            // VRCObjectSync may not share an object.
            var carrier = new GameObject(go.name + " carrier");
            carrier.transform.SetParent(Logic, false);
            carrier.transform.SetPositionAndRotation(go.transform.position, go.transform.rotation);
            CopyBounds(go, go, out Vector3 centre, out Vector3 size);
            foreach (var stage in stages) stage.transform.SetParent(carrier.transform, true);
            for (int i = 1; i < stages.Count; i++) stages[i].SetActive(false);
            var brain = new GameObject("eating");
            brain.transform.SetParent(carrier.transform, false);
            var voice = Voice(brain, 0.6f, 5);
            var crumbs = Burst(brain.transform, (string)s["crumbs"] ?? "crumbs", s["crumbcolour"]);
            bool drink = s["drink"] != null;
            var food = Udon.Add<Edible>(brain, e =>
            {
                e.stages = stages.ToArray();
                e.voice = voice;
                e.bite = Clip((string)s["bite"] ?? (drink ? "drip_0" : "bite"));
                e.crumbs = crumbs;
                e.returns = F(s, "returns", 30);
            });
            var zone = new JObject { ["radius"] = Mathf.Max(0.07f, size.magnitude * 0.4f), ["at_local"] = Arr(centre), ["cooldown"] = 0.7f };
            var r = Listen(brain, zone, food, null, "_Mine", drink ? new[] { "Head", "Water" } : new[] { "Head" });
            if (drink)
            {
                // Cheers.
                var clink = new GameObject("clink");
                clink.transform.SetParent(carrier.transform, false);
                Listen(clink, new JObject { ["radius"] = Mathf.Max(0.05f, size.magnitude * 0.3f), ["at_local"] = Arr(centre), ["cooldown"] = 0.5f,
                    ["tags"] = new JArray("ConsumableDrink"), ["sounds"] = new JArray("tink_0", "tink_1", "tink_2"), ["volume"] = 0.6f, ["burst"] = "stars", ["count"] = 5 }, null, null, null);
            }
            Udon.Add<Edible>(brain, e => e.reactor = r);
            var pickup = MakePickup(carrier, new Bounds(centre, size), s, food, drink ? "Drink" : "Bite");
            var sender = carrier.AddComponent<VRCContactSender>();
            sender.radius = Mathf.Max(0.05f, size.magnitude * 0.35f);
            sender.position = centre;
            sender.collisionTags = new List<string> { "Consumable", drink ? "ConsumableDrink" : "ConsumableFood" };
            if (s["hot"] != null) sender.collisionTags.Add("Hot");
            if (s["cold"] != null) sender.collisionTags.Add("Cold");
            sender.contentTypes = DynamicsUsageFlags.Everything;
            _ = pickup;
        }

        /// <summary>s: marks (loose parts that lie on it and have it as parent, hidden until somebody makes them), mends (seconds), sounds,
        /// text, size and at_local (where hands count).</summary>
        private void Claws(GameObject go, JObject s)
        {
            var marks = s["marks"].Select(n => Made[(string)n]).ToArray();
            if (marks.Length > 31) throw new Exception($"{Root.name}: {go.name} has {marks.Length} marks, and there is room for 31");
            var keeper = new GameObject(go.name + " claws");
            keeper.transform.SetParent(Logic, false);
            keeper.transform.SetPositionAndRotation(go.transform.position, go.transform.rotation);
            var voice = Voice(keeper, F(s, "volume", 0.5f), 9);
            var threads = Burst(keeper.transform, "dust", s["dust"]);
            var clawed = Udon.Add<Clawed>(keeper, c =>
            {
                c.marks = marks;
                c.places = marks.Select(m => keeper.transform.InverseTransformPoint(m.transform.position)).ToArray();
                c.threads = threads;
                c.voice = voice;
                c.clips = s["sounds"].Select(n => Clip((string)n)).ToArray();
                c.mends = F(s, "mends", 900);
            }, (string)s["text"] ?? "Scratch it", 2.2f);
            CopyBounds(go, go, out Vector3 centre, out Vector3 size);
            centre = V(s["at_local"], centre);
            size = V(s["size"], size);
            var ear = new GameObject("ear");
            ear.transform.SetParent(keeper.transform, false);
            var r = Listen(ear, new JObject { ["size"] = Arr(size), ["at_local"] = Arr(centre), ["cooldown"] = 0.2f }, clawed, null, "_Mine");
            Udon.Add<Clawed>(keeper, c => c.reactor = r, (string)s["text"] ?? "Scratch it", 2.2f);
            var box = keeper.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.center = centre;
            box.size = size;
            foreach (GameObject mark in marks) mark.SetActive(false);
        }

        /// <summary>s: at (where the chain starts) and eye (where it ends), both in the space of the thing; length; link (a part, one
        /// link standing upright), pitch (metres from one link to the next). On something with grab, which comes first.</summary>
        private void Tether(GameObject go, JObject s)
        {
            var brain = new GameObject(go.name + " tether");
            brain.transform.SetParent(Logic, false);
            brain.transform.SetPositionAndRotation(go.transform.TransformPoint(V(s["at"], Vector3.zero)), go.transform.rotation);
            GameObject link = Made[(string)s["link"]];
            GameObjectUtility.SetStaticEditorFlags(link, 0);
            float length = F(s, "length", 0.6f);
            var links = new Transform[Mathf.Max(2, Mathf.RoundToInt(length / F(s, "pitch", 0.022f)))];
            for (int i = 0; i < links.Length; i++)
            {
                links[i] = (i == 0 ? link : UnityEngine.Object.Instantiate(link, link.transform.parent)).transform;
                if (i > 0) links[i].name = $"{link.name} {i}";
            }
            var tether = Udon.Add<Tether>(brain, t =>
            {
                t.relay = go.GetComponent<Relay>();
                t.anchor = brain.transform;
                t.eye = V(s["eye"], Vector3.zero);
                t.length = length;
                t.links = links;
            });
            tether.Lay(go.transform);
            Udon.Add<Relay>(go, l => l.target = tether);
        }

        private void Grab(GameObject go, JObject s)
        {
            CopyBounds(go, go, out Vector3 centre, out Vector3 size);
            var pickup = MakePickup(go, new Bounds(centre, size), s, null, (string)s["use"] ?? "");
            string[] says = s["tags_out"] != null ? s["tags_out"].Select(t => (string)t).ToArray() : new string[0];
            if (says.Contains("DamageBlunt") || says.Contains("DamageSharp"))
                Udon.Add<Relay>(go, l =>
                {
                    l.blunt = says.Contains("DamageBlunt");
                    l.sharp = !l.blunt;
                });
            if (s["pour"] is JObject pour) { Pours(go, pickup, pour); return; }
            if (s["tags_out"] == null) return;
            var sender = go.AddComponent<VRCContactSender>();
            sender.radius = F(s, "radius", Mathf.Max(0.05f, size.magnitude * 0.3f));
            sender.position = V(s["tip"], centre);
            sender.collisionTags = s["tags_out"].Select(t => (string)t).ToList();
            sender.contentTypes = DynamicsUsageFlags.Everything;
        }

        /// <summary>s: done, burnt (parts), takes, burns, returns (seconds), sound, edible. On something with grab, which comes first.</summary>
        private void Cook(GameObject go, JObject s)
        {
            var pickup = go.GetComponent<VRCPickup>();
            if (pickup == null) throw new Exception($"{Root.name}: {go.name} is to be cooked, and has no grab before that");
            var mesh = go.GetComponent<MeshFilter>();
            Bounds b = mesh != null && mesh.sharedMesh != null ? mesh.sharedMesh.bounds : new Bounds(Vector3.zero, Vector3.one * 0.1f);
            var looks = new[] { Looks(go), Made[(string)s["done"]], Made[(string)s["burnt"]] };
            foreach (GameObject look in looks.Skip(1))
            {
                look.transform.SetParent(go.transform, false);
                look.transform.localPosition = Vector3.zero;
                look.transform.localRotation = Quaternion.identity;
                foreach (Transform t in look.GetComponentsInChildren<Transform>(true))
                {
                    t.gameObject.layer = go.layer;
                    GameObjectUtility.SetStaticEditorFlags(t.gameObject, 0);
                }
                look.SetActive(false);
            }
            var brain = new GameObject("cooking");
            brain.transform.SetParent(go.transform, false);
            var voice = Voice(brain, 0.7f, 7);
            var loop = new GameObject("sizzle");
            loop.transform.SetParent(go.transform, false);
            var sizzle = Voice(loop, 0.5f, 6);
            sizzle.clip = Clip((string)s["sound"] ?? "loop_fry");
            sizzle.loop = true;
            var steam = Burst(brain.transform, "steam", null);
            var smoke = Burst(brain.transform, "smoke", null);
            steam.transform.localPosition = smoke.transform.localPosition = b.center;
            var heat = brain.AddComponent<VRCContactReceiver>();
            heat.collisionTags = new List<string> { "Fire" };
            heat.shapeType = ContactBase.ShapeType.Box;
            // Over a flame is near enough: a pan has a bottom.
            heat.size = Vector3.Max(b.size, Vector3.one * 0.06f) + Vector3.up * 0.08f;
            heat.position = b.center + Vector3.down * 0.04f;
            heat.allowSelf = heat.allowOthers = true;
            heat.localOnly = false;
            heat.contentTypes = DynamicsUsageFlags.Everything;
            heat.receiverType = ContactReceiver.ReceiverType.Constant;
            bool edible = s["edible"] != null && (bool)s["edible"];
            var cook = Udon.Add<global::Cook>(brain, c =>
            {
                c.looks = looks;
                c.pickup = pickup;
                c.feels = heat;
                c.takes = F(s, "takes", 12);
                c.burns = F(s, "burns", 25);
                c.returns = F(s, "returns", 45);
                c.sizzle = sizzle;
                c.voice = voice;
                c.lands = (string)s["sound"] == "loop_simmer" ? null : Clip("sizzle_0");
                c.bite = Clip("bite");
                c.steam = steam;
                c.smoke = smoke;
            });
            if (!edible) return;
            var mouth = new GameObject("mouth");
            mouth.transform.SetParent(go.transform, false);
            var r = Listen(mouth, new JObject { ["radius"] = Mathf.Max(0.07f, b.size.magnitude * 0.5f), ["at_local"] = Arr(b.center), ["cooldown"] = 0.8f }, cook, null, "_Mine", new[] { "Head" });
            Udon.Add<global::Cook>(brain, c => c.reactor = r);
            pickup.UseText = "Eat";
            pickup.AutoHold = VRC.SDKBase.VRC_Pickup.AutoHoldMode.Yes;
            Udon.Add<Relay>(go, l => l.target = cook);
            if (go.GetComponent<VRCContactSender>() != null) return;
            var sender = go.AddComponent<VRCContactSender>();
            sender.radius = Mathf.Max(0.05f, b.size.magnitude * 0.35f);
            sender.position = b.center;
            sender.collisionTags = new List<string> { "Consumable", "ConsumableFood" };
            sender.contentTypes = DynamicsUsageFlags.Everything;
        }

        /// <summary>s: lip (from its pivot), colour, tags. It says what runs out of it only while it runs.</summary>
        private void Pours(GameObject go, VRCPickup pickup, JObject s)
        {
            Vector3 lip = V(s["lip"], Vector3.forward * 0.1f);
            var stream = new GameObject("stream");
            stream.transform.SetParent(go.transform, false);
            stream.transform.localPosition = lip;
            var wet = stream.AddComponent<VRCContactSender>();
            wet.shapeType = ContactBase.ShapeType.Capsule;
            wet.radius = 0.04f;
            wet.height = 0.6f;
            wet.position = Vector3.down * 0.3f;
            wet.collisionTags = s["tags"] != null ? s["tags"].Select(t => (string)t).ToList() : new List<string> { "Water", "Wet", "Hot" };
            wet.contentTypes = DynamicsUsageFlags.Everything;
            var drops = Burst(go.transform, "stream", s["colour"]);
            drops.transform.localPosition = lip;
            var sound = new GameObject("pouring");
            sound.transform.SetParent(go.transform, false);
            var voice = Voice(sound, 0.5f, 6);
            voice.clip = Clip("loop_pour");
            voice.loop = true;
            Udon.Add<Pour>(go, p =>
            {
                p.pickup = pickup;
                p.stream = stream;
                p.drops = drops;
                p.voice = voice;
                p.lip = new Vector3(lip.x, 0, lip.z).normalized;
            });
        }

        /// <summary>
        /// A surface that keeps marks. s: feet (follow feet, on ground), size and at_local for ground
        /// that is not the whole of the part, regrow (seconds), pixels.
        /// </summary>
        private void Trace(GameObject go, JObject s)
        {
            CopyBounds(go, go, out Vector3 centre, out Vector3 size);
            bool feet = s["feet"] != null;
            // The script is synced, so it lives beside what it draws on.
            var keeper = new GameObject(go.name + " traces");
            keeper.transform.SetParent(Logic, false);
            keeper.transform.SetPositionAndRotation(go.transform.TransformPoint(V(s["at_local"], centre)),
                go.transform.rotation * (feet ? Quaternion.LookRotation(Vector3.up, Vector3.forward) : Quaternion.identity));
            var flat = feet ? new Vector2(size.x, size.z) : new Vector2(size.x, size.y);
            if (s["size"] != null) flat = new Vector2((float)s["size"][0], (float)s["size"][1]);
            var voice = feet ? null : Voice(keeper, 0.5f, 4);
            var traces = Udon.Add<Traces>(keeper, t =>
            {
                t.shown = go.GetComponent<Renderer>();
                t.step = AssetDatabase.LoadAssetAtPath<Material>(Materials + "trace_step.mat");
                t.size = flat;
                t.feet = feet;
                t.chalk = s["chalk"] != null;
                t.regrows = F(s, "regrow", 45);
                t.pixels = (int)F(s, "pixels", 512);
                t.voice = voice;
                t.squeak = Clip(t.chalk ? "chalk_0" : "rub_0");
            }, feet ? null : "Draw on it", 2.5f);
            if (feet) return;
            var box = keeper.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.size = new Vector3(flat.x, flat.y, 0.02f);
            var ear = keeper.AddComponent<VRCContactReceiver>();
            ear.collisionTags = new List<string> { "Finger", "Hand", "Foot", "Head", "Brush", "Weapon", "Projectile", "Hot", "Fire", "Cold", "Freezer", "Water", "Wet" };
            ear.shapeType = ContactBase.ShapeType.Box;
            ear.size = new Vector3(flat.x, flat.y, 0.14f);
            ear.allowSelf = ear.allowOthers = true;
            ear.localOnly = false;
            ear.contentTypes = DynamicsUsageFlags.Everything;
            ear.receiverType = ContactReceiver.ReceiverType.Constant;
        }

        /// <summary>What it sounds like when it lands: three clips to each. Which of them a thing has is said with "lands", or guessed from the
        /// sounds it makes when it is touched.</summary>
        public static readonly (string kind, string[] clips)[] Landing =
        {
            ("wood", new[] { "wood_0", "wood_1", "wood_0" }),
            ("glass", new[] { "tink_0", "tink_1", "tink_2" }),
            ("china", new[] { "china_0", "china_1", "mug_0" }),
            ("metal", new[] { "metal_0", "metal_1", "metal_2" }),
            ("soft", new[] { "cloth_0", "cloth_1", "cloth_0" }),
            ("heavy", new[] { "thud_0", "thud_1", "wall_light" }),
            ("paper", new[] { "book_0", "book_1", "page_0" }),
            ("ball", new[] { "ball_0", "ball_1", "ball_0" }),
            ("bell", new[] { "bell_1", "tink_1", "bell_1" }),
        };

        private int Lands(JObject s)
        {
            string kind = (string)s["lands"];
            if (kind == "nothing") return -1;
            if (kind == null)
            {
                string first = (string)(s["sounds"] as JArray)?.FirstOrDefault() ?? "";
                var says = s["tags_out"]?.Select(t => (string)t).ToArray() ?? new string[0];
                kind = says.Contains("DamageBlunt") || F(s, "mass", 0.4f) > 3 ? "heavy" : first.StartsWith("tink") || first.StartsWith("glass") ? "glass"
                    : first.StartsWith("china") || first.StartsWith("mug") || first.StartsWith("plate") ? "china" : first.StartsWith("metal") ? "metal"
                    : first.StartsWith("cloth") || first.StartsWith("rustle") || first == "" ? "soft" : first.StartsWith("book") || first.StartsWith("page") ? "paper"
                    : first.StartsWith("ball") ? "ball" : first.StartsWith("bell") ? "bell" : "wood";
            }
            int which = Array.FindIndex(Landing, l => l.kind == kind);
            if (which < 0) throw new Exception($"{Root.name}: nothing lands like {kind}; there are {string.Join(", ", Landing.Select(l => l.kind))}, and nothing");
            return which;
        }

        private VRCPickup MakePickup(GameObject go, Bounds b, JObject s, UdonSharpBehaviour target, string use)
        {
            var body = go.AddComponent<Rigidbody>();
            body.mass = F(s, "mass", 0.4f);
            // It stays exactly as it was arranged until somebody takes it, unless it is meant to roll about.
            bool still = s["floats"] == null && s["free"] == null;
            body.isKinematic = still || s["floats"] != null;
            body.useGravity = s["floats"] == null;
            body.drag = s["floats"] != null ? 1.5f : 0.05f;
            var box = go.AddComponent<BoxCollider>();
            box.center = b.center;
            box.size = Vector3.Max(b.size * 0.95f, Vector3.one * 0.03f);
            go.layer = LayerMask.NameToLayer("Pickup");
            foreach (Transform t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = go.layer;
            var pickup = go.AddComponent<VRCPickup>();
            pickup.orientation = VRC.SDKBase.VRC_Pickup.PickupOrientation.Any;
            pickup.AutoHold = string.IsNullOrEmpty(use) ? VRC.SDKBase.VRC_Pickup.AutoHoldMode.No : VRC.SDKBase.VRC_Pickup.AutoHoldMode.Yes;
            pickup.InteractionText = (string)s["name"] ?? "";
            pickup.UseText = use ?? "";
            pickup.proximity = 1.2f;
            var sync = go.AddComponent<VRCObjectSync>();
            sync.AllowCollisionOwnershipTransfer = false;
            // Things thrown at a board have to be stopped by it.
            if (s["point"] != null) body.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
            Udon.Add<Relay>(go, r =>
            {
                r.point = V(s["point"], Vector3.zero);
                r.body = body;
                r.target = target;
                r.sync = sync;
                r.pickup = pickup;
                r.goesHome = F(s, "home_after", 120);
                r.still = still || s["floats"] != null;
                r.lands = Lands(s);
            });
            if (s["free"] != null)
            {
                // A paw that sweeps past takes it along.
                var paw = new GameObject("paw");
                paw.transform.SetParent(go.transform, false);
                var relay = go.GetComponent<Relay>();
                var swipe = Listen(paw, new JObject { ["size"] = Arr(Vector3.Max(b.size, Vector3.one * 0.05f)), ["at_local"] = Arr(b.center), ["cooldown"] = 0.4f }, relay, null, "_Pawed", new[] { "Hand", "Foot" });
                Udon.Add<Relay>(go, l => l.paw = swipe);
            }
            if (s["sounds"] != null || s["burst"] != null)
            {
                var knock = new GameObject("knock");
                knock.transform.SetParent(go.transform, false);
                var zone = new JObject(s) { ["size"] = Arr(b.size), ["at_local"] = Arr(b.center) };
                zone.Remove("at");
                Listen(knock, zone, null, null, null);
            }
            return pickup;
        }

        /// <summary>WorldTools says which rooms they are.</summary>
        private void Whereabouts(GameObject go, JObject s)
        {
            var marks = ((JObject)s["marks"]).Properties().ToArray();
            Udon.Add<global::Whereabouts>(go, w =>
            {
                w.keys = marks.Select(m => m.Name).ToArray();
                w.marks = marks.Select(m => Made[(string)m.Value]).ToArray();
            });
            foreach (var mark in marks) Made[(string)mark.Value].SetActive(false);
        }

        private void Toggle(GameObject go, JObject s)
        {
            GameObject[] Things(string key) => s[key] == null ? new GameObject[0] : s[key].Select(n => Made[(string)n]).ToArray();
            var voice = Voice(go, 0.6f, 6);
            var toggle = Udon.Add<Toggle>(go, t =>
            {
                t.shown = Things("shows");
                t.hidden = Things("hides");
                t.on = s["on"] != null;
                t.everyone = s["everyone"] != null;
                t.voice = voice;
                t.click = Clip((string)s["sound"] ?? "click");
            }, (string)s["text"] ?? "Switch", 2);
            Interactable(go, s);
            var r = Listen(go, new JObject { ["cooldown"] = 0.6f }, toggle, null, "_Mine", new[] { "Finger" });
            Udon.Add<Toggle>(go, t => t.reactor = r);
        }

        private void Dimmer(GameObject go, JObject s)
        {
            var voice = Voice(go, 0.6f, 6);
            var dimmer = Udon.Add<Dimmer>(go, d =>
            {
                if (s["levels"] != null) d.levels = s["levels"].Select(l => (float)l).ToArray();
                if (s["knob"] != null) d.knob = Made[(string)s["knob"]].transform;
                d.turn = V(s["turn"], d.turn);
                d.voice = voice;
                d.click = Clip((string)s["sound"] ?? "click");
            }, (string)s["text"] ?? "Dim", 2.5f);
            Interactable(go, s);
            var r = Listen(go, new JObject { ["cooldown"] = 0.6f }, dimmer, null, "_Mine", new[] { "Finger" });
            Udon.Add<Dimmer>(go, d => d.reactor = r);
            Room.listeners = (Room.listeners ?? new UdonSharpBehaviour[0]).Append(dimmer).ToArray();
        }

        private void Clock(GameObject go, JObject s)
        {
            Transform Hand(string key) => Made[(string)s[key]].transform;
            Udon.Add<Clock>(go, c =>
            {
                c.hour = Hand("hour");
                c.minute = Hand("minute");
                c.second = Hand("second");
            });
        }

        private void Send(GameObject go, JObject s)
        {
            var sender = go.AddComponent<VRCContactSender>();
            sender.collisionTags = s["tags"].Select(t => (string)t).ToList();
            Shape(sender, go, s);
            sender.contentTypes = DynamicsUsageFlags.Everything;
        }

        private void Flame(GameObject go, JObject s)
        {
            var size = s["size"] != null ? V(s["size"], Vector3.one) : new Vector3(0.05f, 0.09f, 0.05f);
            var burning = new GameObject("burning");
            burning.transform.SetParent(go.transform, false);
            var card = new GameObject("flame", typeof(MeshFilter), typeof(MeshRenderer));
            card.transform.SetParent(burning.transform, false);
            card.transform.localScale = new Vector3(size.x * 1.8f, size.y, 1);
            card.GetComponent<MeshFilter>().sharedMesh = Card();
            Flat(card.GetComponent<MeshRenderer>(), (string)s["material"] ?? "flame");
            var hot = burning.AddComponent<VRCContactSender>();
            hot.radius = Mathf.Max(0.04f, size.y * 0.5f);
            hot.position = Vector3.up * size.y * 0.5f;
            hot.collisionTags = new List<string> { "Fire", "Hot" };
            hot.contentTypes = DynamicsUsageFlags.Everything;
            if (s["light"] is JObject l) Glow(burning, Vector3.up * size.y * 0.8f, l);
            var voice = Voice(go, 0.5f, 6);
            var smoke = Burst(go.transform, "smoke", null);
            var flame = Udon.Add<Flame>(go, f =>
            {
                f.burning = burning;
                f.smoke = smoke;
                f.voice = voice;
                f.catches = Clip("ignite");
                f.hisses = Clip("hiss");
                f.lit = s["out"] == null;
                f.relights = F(s, "relights", 0);
            }, s["nouse"] == null ? "Light or snuff" : null, 1.2f);
            if (s["nouse"] == null)
            {
                var c = go.AddComponent<BoxCollider>();
                c.isTrigger = true;
                c.size = new Vector3(Mathf.Max(0.08f, size.x * 1.2f), size.y * 1.4f, Mathf.Max(0.08f, size.x * 1.2f));
                c.center = Vector3.up * size.y * 0.4f;
            }
            var zone = new JObject { ["radius"] = Mathf.Max(0.05f, size.y * 0.55f), ["at_local"] = Arr(Vector3.up * size.y * 0.5f), ["cooldown"] = 0.4f };
            var r = Listen(go, zone, flame, null, "_Mine", new[] { "Fire", "Hot", "Water", "Wet", "Wind", "Cold", "Freezer" });
            // A lit flame must not hear itself: it would answer its own Fire for ever.
            var ear = r.GetComponent<VRCContactReceiver>();
            ear.allowSelf = true;
            Udon.Add<Flame>(go, f => f.reactor = r);
        }

        private void Seat(GameObject go, JObject s)
        {
            var seat = new GameObject(go.name + " seat");
            seat.transform.SetParent(go.transform, false);
            seat.transform.localPosition = V(s["at_local"], Vector3.zero);
            seat.transform.localRotation = Quaternion.Euler(0, F(s, "yaw", 0), 0);
            var box = seat.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.size = V(s["size"], new Vector3(0.55f, 0.35f, 0.55f));
            var enter = new GameObject("sit").transform;
            enter.SetParent(seat.transform, false);
            enter.localPosition = new Vector3(0, 0.06f, 0);
            var station = seat.AddComponent<VRCStation>();
            station.PlayerMobility = VRC.SDKBase.VRCStation.Mobility.Immobilize;
            station.canUseStationFromStation = true;
            // Not seated is standing, on the bed as well. To lie is to sit with another pose, and where that is not
            // taken up it is at least to sit.
            station.seated = true;
            if (s["lie"] != null) station.animatorController = Poses.Lounge();
            station.stationEnterPlayerLocation = enter;
            station.stationExitPlayerLocation = enter;
            // On something that swings or bobs, the seat stays where it is and holds the thing still.
            GameObject on = s["on"] != null ? Made[(string)s["on"]] : null;
            Udon.Add<Seat>(seat, c =>
            {
                c.swinger = on != null ? on.GetComponent<Swinger>() : null;
                c.idle = on != null ? on.GetComponent<Idle>() : null;
            }, (string)s["text"] ?? "Sit", 2);
        }

        private void Home(GameObject go, JObject s)
        {
            var voice = Voice(go, 0.5f, 6);
            var arrive = new GameObject("arrive").transform;
            arrive.SetParent(go.transform, false);
            arrive.localRotation = Quaternion.Euler(0, F(s, "yaw", 0), 0);
            Udon.Add<HomeMat>(go, m =>
            {
                m.arrive = arrive;
                m.lit = s["lit"] != null ? Made[(string)s["lit"]] : null;
                m.voice = voice;
                m.voice.clip = Clip("chime_4");
            }, (string)s["text"] ?? "Arrive here from now on", 2.5f);
            if (s["lit"] != null) Made[(string)s["lit"]].SetActive(false);
            Interactable(go, s);
        }

        /// <summary>
        /// The mat that says where you arrive. Each person has their own and sees nobody else's; WorldTools
        /// takes it out of the room, because it goes wherever it is carried.
        /// </summary>
        private void CarryHome(GameObject go)
        {
            CopyBounds(go, go, out Vector3 centre, out Vector3 size);
            var body = go.AddComponent<Rigidbody>();
            body.isKinematic = true;
            body.useGravity = false;
            var box = go.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.center = centre;
            box.size = Vector3.Max(size, Vector3.one * 0.08f);
            go.layer = LayerMask.NameToLayer("Pickup");
            var pickup = go.AddComponent<VRCPickup>();
            pickup.orientation = VRC.SDKBase.VRC_Pickup.PickupOrientation.Any;
            pickup.InteractionText = "You arrive here. Put it where you like";
            pickup.proximity = 2;
            var voice = Voice(go, 0.5f, 6);
            Udon.Add<HomeToken>(go, t =>
            {
                t.voice = voice;
                t.settles = Clip("chime_4");
                t.refuses = Clip("wood_0");
            });
        }

        /// <summary>Somewhere to watch from. WorldTools plugs every one of these into the world's one video player.</summary>
        private void Screen(GameObject go, JObject s)
        {
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>("Assets/Udurgh/Shared/Materials/screen.mat");
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            var at = new GameObject("cinema screen");
            at.transform.SetParent(go.transform, false);
            if (s["light"] is JObject l) Glow(at, V(l["at"], new Vector3(0, 0, 0.6f)), l);
        }

        private void Mirror(GameObject go, JObject s)
        {
            Vector3 size = V(s["size"], new Vector3(2, 2, 1));
            var mirror = new GameObject("mirror", typeof(MeshFilter), typeof(MeshRenderer));
            mirror.transform.SetParent(go.transform, false);
            mirror.transform.localRotation = Quaternion.Euler(0, 180, 0);
            mirror.transform.localScale = new Vector3(size.x, size.y, 1);
            // It is the shape of its glass, or it would show in front of the frame.
            mirror.GetComponent<MeshFilter>().sharedMesh = s["round"] != null ? Disc() : Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            var r = mirror.GetComponent<MeshRenderer>();
            r.sharedMaterial = new Material(Shader.Find("FX/MirrorReflection"));
            var m = mirror.AddComponent<VRCMirrorReflection>();
            m.m_DisablePixelLights = true;
            m.m_ReflectLayers = LayerMask.GetMask("Default", "Player", "MirrorReflection", "Pickup", "PickupNoEnvironment", "Environment", "Walkthrough");
            var plate = AssetDatabase.LoadAssetAtPath<Material>("Assets/Udurgh/Shared/Materials/mirror.mat");
            if (plate != null) r.sharedMaterial = plate;
            mirror.SetActive(false);
            var box = go.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.size = new Vector3(size.x, size.y, 0.05f);
            var voice = Voice(go, 0.4f, 5);
            Udon.Add<Toggle>(go, t =>
            {
                t.shown = s["lurks"] != null ? new[] { mirror, Lurk(go) } : new[] { mirror };
                t.hidden = s["hides"] == null ? new GameObject[0] : s["hides"].Select(n => Made[(string)n]).ToArray();
                t.voice = voice;
                t.click = Clip("click");
            }, "Mirror toggle", 3);
        }

        /// <summary>What stands behind people in that mirror, and nowhere else. See Lurker.cs.</summary>
        private GameObject Lurk(GameObject glass)
        {
            var go = new GameObject("lurker") { layer = LayerMask.NameToLayer("MirrorReflection") };
            go.transform.SetParent(glass.transform, false);
            go.transform.localPosition = Vector3.forward * 6;
            go.transform.localScale = Vector3.one * 0.9f;
            go.AddComponent<MeshFilter>().sharedMesh = AssetDatabase.LoadAssetAtPath<Mesh>("Assets/Udurgh/Shared/Meshes/manifold-5.asset");
            var skin = go.AddComponent<MeshRenderer>();
            Flat(skin, "cabbage_5");
            var hum = Voice(go, 0.25f, 6, 0.8f);
            hum.clip = Clip("dial_tone");
            hum.loop = true;
            hum.playOnAwake = true;
            Udon.Add<Lurker>(go, l =>
            {
                l.glass = glass.transform;
                l.shown = skin;
                l.hum = hum;
            });
            go.SetActive(false);
            return go;
        }

        private void Flash(GameObject go, JObject s)
        {
            var skin = go.GetComponent<Renderer>();
            int slot = 0;
            if (s["slot"] != null)
                for (int i = 0; i < skin.sharedMaterials.Length; i++)
                    if (skin.sharedMaterials[i].name == (string)s["slot"]) slot = i;
            var flash = Udon.Add<Flash>(go, f =>
            {
                f.skin = skin;
                f.slot = slot;
                f.rest = skin.sharedMaterials[slot].GetColor("_EmissionColor");
                f.lit = RigMaterials.Colour(s["colour"]).linear * F(s, "power", 3);
                f.fade = F(s, "fade", 1.2f);
            });
            var r = Listen(go, s, flash, "_Touched", null);
            Udon.Add<Flash>(go, f => f.reactor = r);
        }

        private void Bloom(GameObject go, JObject s)
        {
            var petals = s["petals"].Select(n => Made[(string)n].transform).ToArray();
            var bloom = Udon.Add<Bloom>(go, b =>
            {
                b.petals = petals;
                b.shut = F(s, "shut", 0);
                b.open = F(s, "open", 70);
                b.opens = F(s, "opens", 1.6f);
                b.stays = F(s, "stays", 7);
                b.heart = s["heart"] != null ? Made[(string)s["heart"]].transform : null;
            });
            // Sixteen tags is all there is room for, and whatever is DamageBlunt says Damage too.
            var r = Listen(go, s, bloom, "_Touched", null, Reach.Where(t => t != "DamageBlunt").Concat(new[] { "Water", "Wet", "Fire", "Hot", "Freezer", "Cold" }).ToArray());
            Udon.Add<Bloom>(go, b => b.reactor = r);
        }

        /// <summary>A door that is ajar until it is looked at. s: ajar, clip, light, mark (where to look), nerve.</summary>
        private void Shy(GameObject go, JObject s)
        {
            var inside = new GameObject("orchestra");
            inside.transform.SetParent(Visual, false);
            inside.transform.position = go.transform.TransformPoint(V(s["mark"], Vector3.zero));
            var orchestra = Voice(inside, F(s, "volume", 0.5f), F(s, "reach", 16), 1);
            orchestra.clip = Clip((string)s["clip"]);
            orchestra.loop = true;
            var light = new GameObject("their light");
            light.transform.SetParent(inside.transform, false);
            if (s["light"] is JObject l) Glow(light, V(l["at"], Vector3.zero), l);
            if (s["sliver"] != null) Made[(string)s["sliver"]].transform.SetParent(light.transform, true);
            var latch = new GameObject("latch");
            latch.transform.SetParent(inside.transform, false);
            var voice = Voice(latch, 0.9f, 14);
            Udon.Add<DontLook>(inside, d =>
            {
                d.leaf = go.transform;
                d.ajar = F(s, "ajar", 24);
                d.light = light;
                d.orchestra = orchestra;
                d.voice = voice;
                d.slam = Clip("door_close");
                d.creak = Clip("creak_1");
                d.mark = inside.transform;
                d.nerve = F(s, "nerve", 7);
            });
        }

        /// <summary>A winter cabbage's crossing. o: to, degree (3, 4 or 5), size, period, crossing, offset.</summary>
        private void Cabbage(GameObject go, JObject o)
        {
            int degree = (int)F(o, "degree", 5);
            go.transform.localScale = Vector3.one * F(o, "size", 2);
            go.AddComponent<MeshFilter>().sharedMesh = AssetDatabase.LoadAssetAtPath<Mesh>($"Assets/Udurgh/Shared/Meshes/manifold-{degree}.asset");
            var skin = go.AddComponent<MeshRenderer>();
            Flat(skin, "cabbage_" + degree);
            var hum = Voice(go, 0.3f, F(o, "reach", 9), 1.5f);
            hum.clip = Clip("dial_tone");
            hum.loop = true;
            Udon.Add<WinterCabbage>(go, c =>
            {
                c.shown = skin;
                c.hum = hum;
                c.from = go.transform.localPosition;
                c.to = V(o["to"], Vector3.zero);
                c.period = F(o, "period", 900);
                c.crossing = F(o, "crossing", 240);
                c.offset = F(o, "offset", 0);
            });
        }

        private void Guest(GameObject go, JObject s)
        {
            var needle = Made[(string)s["needle"]].transform;
            var mouth = new GameObject("grille");
            mouth.transform.SetParent(go.transform, false);
            mouth.transform.localPosition = V(s["mouth"], Vector3.zero);
            var voice = Voice(mouth, 1, 18, 2);
            var guest = Udon.Add<Guest>(go, g =>
            {
                g.needle = needle;
                g.body = go.transform;
                g.voice = voice;
                g.rev = Clip("engine_rev");
                g.horn = Clip("horn");
                g.courses = (int)F(s, "courses", 8);
            });
            var r = Listen(mouth, new JObject { ["radius"] = 0.55f, ["burst"] = "smoke" }, guest, "_Touched", null, new[] { "Consumable", "ConsumableFood", "ConsumableDrink" });
            Udon.Add<Guest>(go, g => g.grille = r);
            Send(mouth, new JObject { ["tags"] = new JArray("Head"), ["radius"] = 0.32f });
            Listen(go, new JObject { ["tags"] = new JArray("Hand", "Finger"), ["cooldown"] = 1, ["sounds"] = new JArray("plate_1"), ["volume"] = 0.2f }, guest, "_Pat", null);
        }

        private void Probe(GameObject go, JObject s)
        {
            var probe = go.AddComponent<ReflectionProbe>();
            probe.mode = UnityEngine.Rendering.ReflectionProbeMode.Baked;
            probe.size = V(s["size"], new Vector3(10, 4, 10));
            probe.center = V(s["centre"], Vector3.zero);
            probe.boxProjection = s["open"] == null;
            probe.resolution = (int)F(s, "resolution", 128);
            probe.intensity = F(s, "power", 1);
            probe.nearClipPlane = 0.05f;
            probe.farClipPlane = 250;  // as far as people see. Short of its sky, a room is reflected with a black one
            probe.clearFlags = UnityEngine.Rendering.ReflectionProbeClearFlags.SolidColor;
            probe.backgroundColor = Color.black;
            GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.ReflectionProbeStatic);
        }

        /// <summary>A light that can change: it is worked out per pixel by VRC Light Volumes, cheaply.</summary>
        private PointLightVolumeInstance Glow(GameObject parent, Vector3 at, JObject s)
        {
            var go = new GameObject("light volume");
            go.transform.SetParent(parent.transform, false);
            go.transform.localPosition = at;
            return Udon.Add<PointLightVolumeInstance>(go, l =>
            {
                l.Color = RigMaterials.Colour(s["colour"]);
                l.Intensity = F(s, "power", 1);
                l.LightSourceSize = F(s, "bulb", 0.12f);
                l.Range = F(s, "reach", 5);
                l.IsDynamic = parent.GetComponentInParent<Swinger>() != null || parent.GetComponentInParent<Rigidbody>() != null || s["moves"] != null;
            });
        }

        private void Loop(GameObject go, JObject s)
        {
            var child = new GameObject("loop " + (string)s["clip"]);
            child.transform.SetParent(go.transform, false);
            var a = Voice(child, F(s, "volume", 0.4f), F(s, "reach", 12), F(s, "near", 1.5f));
            a.clip = Clip((string)s["clip"]);
            a.loop = true;
            a.playOnAwake = true;
            a.pitch = F(s, "pitch", 1);
        }

        // -- games ---------------------------------------------------------------------------------------

        /// <summary>What the local player's keys and hands do at any of them. One for the room.</summary>
        private Controls Hands()
        {
            var old = Logic.GetComponentInChildren<Controls>(true);
            if (old != null) return old;
            var go = new GameObject("hands");
            go.transform.SetParent(Logic, false);
            return Udon.Add<Controls>(go);
        }

        /// <summary>A place to click that has its answer in a game. at and size are in the space of on.</summary>
        private static void Knob(Transform on, Vector3 at, Vector3 size, string text, UdonSharpBehaviour target, string message)
        {
            var go = new GameObject(text);
            go.transform.SetParent(on, false);
            go.transform.localPosition = at;
            var box = go.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.size = size;
            Udon.Add<Press>(go, p =>
            {
                p.target = target;
                p.message = message;
            }, text, 2);
        }

        private static GameObject Shape(Transform parent, string name, Mesh mesh, string material)
        {
            var go = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(parent, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            Flat(go.GetComponent<MeshRenderer>(), material);
            return go;
        }

        /// <summary>
        /// Takes a part that is many small things in one model to pieces, so that a game can move them and the room's
        /// script need not have a part for each. Every loose shape goes to the nearest centre. The part's own renderer
        /// goes; the pieces are its children, in the order of centres, and are not drawn from the far end of the room.
        /// </summary>
        private Transform[] Split(GameObject go, IList<Vector3> centres, IList<Quaternion> turns = null)
        {
            var source = go.GetComponent<MeshFilter>().sharedMesh;
            var look = go.GetComponent<MeshRenderer>();
            Vector3[] at = source.vertices, normal = source.normals;
            Vector4[] tangent = source.tangents;
            Vector2[] uv = source.uv;
            Color[] colour = source.colors;

            // Corners at one place belong to one shape.
            var leader = new Dictionary<Vector3Int, Vector3Int>();
            Vector3Int Find(Vector3Int a)
            {
                if (!leader.TryGetValue(a, out Vector3Int b)) return leader[a] = a;
                while (b != leader[b]) b = leader[b] = leader[leader[b]];
                return leader[a] = b;
            }
            Vector3Int Key(int i) => Vector3Int.RoundToInt(at[i] * 20000);
            int[] all = source.triangles;
            for (int i = 0; i < all.Length; i += 3)
            {
                leader[Find(Key(all[i + 1]))] = Find(Key(all[i]));
                leader[Find(Key(all[i + 2]))] = Find(Key(all[i]));
            }
            var boxes = new Dictionary<Vector3Int, Bounds>();
            foreach (int i in all)
            {
                Vector3Int k = Find(Key(i));
                if (!boxes.TryGetValue(k, out Bounds b)) b = new Bounds(at[i], Vector3.zero);
                b.Encapsulate(at[i]);
                boxes[k] = b;
            }
            var owner = boxes.ToDictionary(b => b.Key, b => Enumerable.Range(0, centres.Count).OrderBy(i => (centres[i] - b.Value.center).sqrMagnitude).First());

            string path = $"{RoomTools.Rooms}{Root.name}/Generated/{go.name}.asset";
            // Unity calls the first mesh in a file after the file.
            var kept = AssetDatabase.LoadAllAssetsAtPath(path).OfType<Mesh>().GroupBy(m => m.name == go.name ? $"{go.name} 0" : m.name).ToDictionary(g => g.Key, g => g.First());
            var made = new Transform[centres.Count];
            for (int n = 0; n < centres.Count; n++)
            {
                Quaternion back = turns == null ? Quaternion.identity : Quaternion.Inverse(turns[n]);
                var mesh = new Mesh { name = $"{go.name} {n}" };
                var from = new List<int>();
                var to = new Dictionary<int, int>();
                var parts = new List<int[]>();
                var wears = new List<Material>();
                for (int sub = 0; sub < source.subMeshCount; sub++)
                {
                    int[] t = source.GetTriangles(sub);
                    var mine = new List<int>();
                    for (int i = 0; i < t.Length; i += 3)
                    {
                        if (owner[Find(Key(t[i]))] != n) continue;
                        for (int j = i; j < i + 3; j++)
                        {
                            if (!to.TryGetValue(t[j], out int v)) { v = to[t[j]] = from.Count; from.Add(t[j]); }
                            mine.Add(v);
                        }
                    }
                    if (mine.Count == 0) continue;
                    parts.Add(mine.ToArray());
                    wears.Add(look.sharedMaterials[sub]);
                }
                if (from.Count == 0) Debug.LogWarning($"[Udurgh] {Root.name}: {go.name} has nothing at {centres[n]}");
                mesh.vertices = from.Select(i => back * (at[i] - centres[n])).ToArray();
                if (normal.Length > 0) mesh.normals = from.Select(i => back * normal[i]).ToArray();
                if (tangent.Length > 0) mesh.tangents = from.Select(i => { Vector3 t = back * (Vector3)tangent[i]; return new Vector4(t.x, t.y, t.z, tangent[i].w); }).ToArray();
                if (uv.Length > 0) mesh.uv = from.Select(i => uv[i]).ToArray();
                if (colour.Length > 0) mesh.colors = from.Select(i => colour[i]).ToArray();
                mesh.subMeshCount = parts.Count;
                for (int i = 0; i < parts.Count; i++) mesh.SetTriangles(parts[i], i);
                mesh.RecalculateBounds();
                mesh = Keep(mesh, path, kept);

                var piece = new GameObject($"{go.name} {n}", typeof(MeshFilter), typeof(MeshRenderer));
                piece.transform.SetParent(go.transform, false);
                piece.transform.localPosition = centres[n];
                if (turns != null) piece.transform.localRotation = turns[n];
                piece.GetComponent<MeshFilter>().sharedMesh = mesh;
                var r = piece.GetComponent<MeshRenderer>();
                r.sharedMaterials = wears.ToArray();
                r.receiveGI = ReceiveGI.LightProbes;
                r.shadowCastingMode = look.shadowCastingMode;
                made[n] = piece.transform;
            }
            UnityEngine.Object.DestroyImmediate(look);
            UnityEngine.Object.DestroyImmediate(go.GetComponent<MeshFilter>());
            return made;
        }

        /// <summary>Into the file at path, over the one of that name if there is one, so that nothing loses hold of it.</summary>
        private static Mesh Keep(Mesh mesh, string path, Dictionary<string, Mesh> kept)
        {
            if (kept.TryGetValue(mesh.name, out Mesh old))
            {
                // Not CopySerialized, which goes on drawing the old shape until the editor is started again.
                old.Clear();
                old.indexFormat = mesh.indexFormat;
                old.vertices = mesh.vertices;
                old.normals = mesh.normals;
                old.tangents = mesh.tangents;
                old.uv = mesh.uv;
                old.colors = mesh.colors;
                old.subMeshCount = mesh.subMeshCount;
                for (int i = 0; i < mesh.subMeshCount; i++) old.SetTriangles(mesh.GetTriangles(i), i);
                old.RecalculateBounds();
                EditorUtility.SetDirty(old);
                return old;
            }
            if (kept.Count == 0) AssetDatabase.CreateAsset(mesh, path);
            else AssetDatabase.AddObjectToAsset(mesh, path);
            return kept[mesh.name] = mesh;
        }

        /// <summary>Not drawn at all once they are this small a part of the view.</summary>
        private static void Far(GameObject go, float small)
        {
            var group = go.AddComponent<LODGroup>();
            group.SetLODs(new[] { new LOD(small, go.GetComponentsInChildren<Renderer>(true)) });
            group.RecalculateBounds();
        }

        private static Vector3[] Places(JToken t) => t.Select(p => V(p, Vector3.zero)).ToArray();

        /// <summary>
        /// Chess or draughts, on a part that has every piece where it starts, one dot and the marker for whose turn it
        /// is. Its origin is the middle of the board. s: game, cell, beside (where each lies once taken), dot, turn, bell.
        /// </summary>
        private void BoardGame(GameObject go, JObject s)
        {
            int game = (string)s["game"] == "draughts" ? BoardRules.Draughts : BoardRules.Chess;
            float cell = F(s, "cell", 0.088f);
            var b = new int[BoardRules.Size];
            BoardRules.Set(game, b);
            int[] squares = Enumerable.Range(0, 64).Where(i => b[i] != 0).ToArray();
            var centres = squares.Select(i => new Vector3(((i >> 3) - 3.5f) * cell, 0, ((i & 7) - 3.5f) * cell)).ToList();
            int count = centres.Count;
            Vector3 dot = V(s["dot"], Vector3.zero);
            centres.Add(dot);
            centres.Add(V(s["turn"], Vector3.zero));
            Transform[] all = Split(go, centres);
            var men = all.Take(count).ToArray();
            // The same piece is the same model, and is drawn in one go with the others.
            for (int i = 0; i < count; i++)
                men[i].GetComponent<MeshFilter>().sharedMesh = men[Array.FindIndex(squares, q => b[q] == b[squares[i]])].GetComponent<MeshFilter>().sharedMesh;
            Mesh Of(int what) => men[Array.FindIndex(squares, q => b[q] == what)].GetComponent<MeshFilter>().sharedMesh;
            Mesh[] crowned = game == BoardRules.Chess ? new[] { Of(BoardRules.Queen), Of(BoardRules.Queen + 8) } : new[] { Twice(go, Of(BoardRules.Man), F(s, "tall", 0.012f)), Twice(go, Of(BoardRules.Man + 8), F(s, "tall", 0.012f)) };
            Far(go, 0.05f);
            var dots = new List<Transform>();
            for (int i = 0; i < (game == BoardRules.Chess ? 27 : 4); i++)
            {
                var one = i == 0 ? all[count].gameObject : UnityEngine.Object.Instantiate(all[count].gameObject, go.transform);
                one.name = "dot";
                one.SetActive(false);
                dots.Add(one.transform);
            }
            var voice = Voice(go, 0.5f, 7);
            var box = go.AddComponent<BoxCollider>();
            box.isTrigger = true;
            float tall = game == BoardRules.Chess ? 0.13f : 0.03f;
            box.size = new Vector3(cell * 8, tall, cell * 8);
            box.center = Vector3.up * tall * 0.5f;
            var board = Udon.Add<GameBoard>(go, g =>
            {
                g.game = game;
                g.cell = cell;
                g.men = men;
                g.skins = men.Select(m => m.GetComponent<MeshFilter>()).ToArray();
                g.crowned = crowned;
                g.beside = Places(s["beside"]);
                g.dots = dots.ToArray();
                g.turn = all[count + 1];
                g.voice = voice;
                g.down = Clip("wood_0");
                g.take = Clip("wood_1");
                g.refuse = Clip("click");
                g.ring = Clip("ding");
                g.end = Clip("chime_4");
            }, "", 2.5f);
            Knob(go.transform, V(s["bell"], Vector3.zero), new Vector3(0.10f, 0.10f, 0.10f), "Again", board, "_Ring");
        }

        /// <summary>A king: one man on another.</summary>
        private Mesh Twice(GameObject go, Mesh man, float tall)
        {
            string path = $"{RoomTools.Rooms}{Root.name}/Generated/{go.name}.asset";
            var kept = AssetDatabase.LoadAllAssetsAtPath(path).OfType<Mesh>().GroupBy(m => m.name).ToDictionary(g => g.Key, g => g.First());
            var mesh = new Mesh { name = man.name + " crowned" };
            mesh.CombineMeshes(new[] { new CombineInstance { mesh = man, transform = Matrix4x4.identity }, new CombineInstance { mesh = man, transform = Matrix4x4.Translate(Vector3.up * tall) } }, true, true);
            return Keep(mesh, path, kept);
        }

        /// <summary>
        /// Pool, on a part that has the white ball and the fifteen as PoolRules racks them. Its origin is the middle of
        /// the cloth. s: cues, triangle (at, size: what racks them again, in the part's space).
        /// </summary>
        private void Pool(GameObject go, JObject s)
        {
            var x = new float[PoolRules.Balls];
            var z = new float[PoolRules.Balls];
            PoolRules.Rack(x, z, new float[PoolRules.Balls], new float[PoolRules.Balls], new bool[PoolRules.Balls]);
            Transform[] balls = Split(go, Enumerable.Range(0, PoolRules.Balls).Select(i => new Vector3(x[i], PoolRules.Radius, z[i])).ToArray());
            Far(go, 0.04f);
            GameObject[] cues = s["cues"].Select(n => Made[(string)n]).ToArray();
            float length = F(s, "length", 1.45f);
            var line = new GameObject("line");
            line.transform.SetParent(go.transform, false);
            var strip = Shape(line.transform, "strip", Resources.GetBuiltinResource<Mesh>("Cube.fbx"), "neon");
            strip.transform.localPosition = new Vector3(0, -0.026f, 0.5f);
            strip.transform.localScale = new Vector3(0.007f, 0.003f, 1);
            var ghost = new GameObject("ghost");
            ghost.transform.SetParent(go.transform, false);
            var disc = Shape(ghost.transform, "disc", Disc(), "neon");
            disc.transform.localPosition = Vector3.down * 0.0245f;
            disc.transform.localRotation = Quaternion.Euler(90, 0, 0);
            disc.transform.localScale = Vector3.one * 0.05f;
            var shown = new GameObject("shown cue");
            shown.transform.SetParent(go.transform, false);
            var stick = new GameObject("cue", typeof(MeshFilter), typeof(MeshRenderer));
            stick.transform.SetParent(shown.transform, false);
            stick.transform.localRotation = Quaternion.Euler(90, 0, 0);
            stick.transform.localPosition = Vector3.back * length;
            stick.GetComponent<MeshFilter>().sharedMesh = cues[0].GetComponent<MeshFilter>().sharedMesh;
            stick.GetComponent<MeshRenderer>().sharedMaterials = cues[0].GetComponent<MeshRenderer>().sharedMaterials;
            foreach (var aid in new[] { line, ghost, shown }) aid.SetActive(false);
            var voice = Voice(go, 0.6f, 9, 1);
            var pool = Udon.Add<Pool>(go, p =>
            {
                p.balls = balls;
                p.cues = cues.Select(c => (VRC.SDKBase.VRC_Pickup)c.GetComponent<VRCPickup>()).ToArray();
                p.tip = Vector3.up * length;
                p.line = line.transform;
                p.ghost = ghost.transform;
                p.shown = shown.transform;
                p.voice = voice;
                p.clack = Clip("tink_2");
                p.cushion = Clip("cloth_1");
                p.pocket = Clip("wood_1");
            });
            foreach (var cue in cues)
                Udon.Add<Relay>(cue, r =>
                {
                    r.target = pool;
                    r.taken = "_Taken";
                });
            Knob(go.transform, V(s["triangle"]["at"], Vector3.zero), V(s["triangle"]["size"], Vector3.one * 0.3f), "Rack them", pool, "_Rack");
        }

        /// <summary>
        /// Darts, on a part that has six drums of numbers, the marker beside them and the ring to aim with. s: board (a
        /// part that faces the way this one does), darts, drums (where), turn, ring, rows (between them), rack (at, size).
        /// </summary>
        private void Darts(GameObject go, JObject s)
        {
            Vector3[] drums = Places(s["drums"]);
            Transform[] all = Split(go, drums.Concat(new[] { V(s["turn"], Vector3.zero), V(s["ring"], Vector3.zero) }).ToArray());
            Far(go, 0.02f);
            var board = new GameObject("darts");
            board.transform.SetParent(Logic, false);
            board.transform.SetPositionAndRotation(Made[(string)s["board"]].transform.position, go.transform.rotation);
            all[drums.Length + 1].SetParent(board.transform, false);
            float face = F(s, "face", 0.0606f), wide = F(s, "wide", 0.227f);
            // Something for them to stick in.
            var wood = board.AddComponent<BoxCollider>();
            wood.center = Vector3.forward * face * 0.5f;
            wood.size = new Vector3(wide * 2, wide * 2, face);
            GameObject[] darts = s["darts"].Select(n => Made[(string)n]).ToArray();
            var homes = darts.Select(d => Mark(d.transform)).ToArray();
            var hands = Hands();
            var voice = Voice(board, 0.6f, 8);
            var game = Udon.Add<Darts>(board, d =>
            {
                d.controls = hands;
                d.darts = darts.Select(o => o.transform).ToArray();
                d.pickups = darts.Select(o => (VRC.SDKBase.VRC_Pickup)o.GetComponent<VRCPickup>()).ToArray();
                d.syncs = darts.Select(o => o.GetComponent<VRCObjectSync>()).ToArray();
                d.homes = homes;
                d.face = face;
                d.ring = all[drums.Length + 1];
                d.drums = all.Take(drums.Length).ToArray();
                d.turn = all[drums.Length];
                d.rowHeight = F(s, "rows", 0.125f);
                d.voice = voice;
                d.thud = Clip("wood_1");
                d.click = Clip("click");
                d.win = Clip("chime_4");
            }, "Throw", 4);
            var hit = new GameObject("hit");
            hit.transform.SetParent(board.transform, false);
            Listen(hit, new JObject { ["size"] = Arr(new Vector3(wide * 2, wide * 2, 0.12f)), ["at_local"] = Arr(Vector3.forward * 0.10f) }, game, "_Touched", null, new[] { "Projectile" });
            Knob(board.transform, V(s["rack"]["at"], Vector3.zero), V(s["rack"]["size"], Vector3.one * 0.2f), "Next", game, "_Collect");
            float middle = (drums[0].y + drums[3].y) * 0.5f, half = F(s, "rows", 0.125f) * 0.5f;
            foreach (int row in new[] { 0, 1 })
                Knob(go.transform, new Vector3(drums[1].x, middle + (row == 0 ? half : -half), drums[1].z + 0.04f), new Vector3(0.24f, half * 1.9f, 0.08f), row == 0 ? "One player" : "Two players", game, row == 0 ? "_One" : "_Two");
        }

        /// <summary>An empty that stays where something is now.</summary>
        private Transform Mark(Transform of)
        {
            var home = new GameObject(of.name + " home").transform;
            home.SetParent(Logic, false);
            home.SetPositionAndRotation(of.position, of.rotation);
            return home;
        }

        /// <summary>
        /// The claw machine's works, on a part that has the bridge, the trolley, the rod, the head and three prongs. Its
        /// origin is the machine's, +z to whoever plays. s: those (where each is; prongs where they are hinged), prizes,
        /// stick, button, deck (at, size), flap, drop.
        /// </summary>
        private void Claw(GameObject go, JObject s)
        {
            Vector3[] prongs = Places(s["prongs"]);
            Vector3 trolley = V(s["trolley"], Vector3.zero), head = V(s["head"], Vector3.zero), rod = V(s["rod"], Vector3.zero);
            var centres = new[] { V(s["bridge"], Vector3.zero), trolley, rod, head }.Concat(Places(s["fingers"])).ToArray();
            Transform[] all = Split(go, centres);
            // They were sorted by where their middles are, and turn about where they are hinged.
            var hinges = new Transform[prongs.Length];
            for (int i = 0; i < prongs.Length; i++)
            {
                var hinge = new GameObject("prong " + i).transform;
                hinge.SetParent(all[3], false);
                hinge.localPosition = prongs[i] - head;
                hinge.localRotation = Quaternion.LookRotation(new Vector3(prongs[i].x - head.x, 0, prongs[i].z - head.z));
                all[4 + i].SetParent(hinge, true);
                hinges[i] = hinge;
            }
            // The rod hangs from the trolley and is as long as it has to be.
            var hangs = new GameObject("rod").transform;
            hangs.SetParent(go.transform, false);
            hangs.localPosition = trolley;
            var length = new GameObject("length").transform;
            length.SetParent(hangs, false);
            length.localScale = new Vector3(1, 1 / (trolley.y - head.y), 1);
            all[2].SetParent(length, false);
            all[2].localPosition = rod - trolley;

            GameObject[] prizes = s["prizes"].Select(n => Made[(string)n]).ToArray();
            var homes = prizes.Select(p => Mark(p.transform)).ToArray();
            var flap = new GameObject("flap").transform;
            flap.SetParent(go.transform, false);
            flap.localPosition = V(s["flap"], Vector3.zero);
            var hands = Hands();
            var voice = Voice(go, 0.5f, 8);
            var deck = go.AddComponent<BoxCollider>();
            deck.isTrigger = true;
            deck.center = V(s["deck"]["at"], Vector3.zero);
            deck.size = V(s["deck"]["size"], Vector3.one);
            var claw = Udon.Add<Claw>(go, c =>
            {
                c.controls = hands;
                c.stick = V(s["stick"], Vector3.zero);
                c.bridge = all[0];
                c.trolley = all[1];
                c.head = all[3];
                c.rod = hangs;
                c.prongs = hinges;
                c.drop = F(s, "drop", 0.42f);
                c.prizes = prizes.Select(p => p.transform).ToArray();
                c.pickups = prizes.Select(p => (VRC.SDKBase.VRC_Pickup)p.GetComponent<VRCPickup>()).ToArray();
                c.syncs = prizes.Select(p => p.GetComponent<VRCObjectSync>()).ToArray();
                c.homes = homes;
                c.flap = flap;
                c.voice = voice;
                c.runs = Clip("creak_0");
                c.grips = Clip("click");
                c.slips = Clip("cloth_0");
                c.wins = Clip("chime_4");
            }, "Play", 2);
            // Picking a prize up tells the claw, which knows whether it came out at the flap.
            foreach (GameObject prize in prizes) Udon.Add<Relay>(prize, r =>
            {
                r.target = claw;
                r.taken = nameof(global::Claw._Taken);
                r.used = "";
            });
            var button = new GameObject("button");
            button.transform.SetParent(go.transform, false);
            button.transform.localPosition = V(s["button"], Vector3.zero);
            Listen(button, new JObject { ["radius"] = 0.055f, ["sounds"] = new JArray("click"), ["volume"] = 0.4f, ["cooldown"] = 0.3f }, claw, null, "_Mine", new[] { "Finger", "Hand" });
        }

        /// <summary>
        /// An arcade machine that plays. Its origin is the middle of the deck, +z to whoever plays. o: game (0 to 4, as in
        /// ArcadeRules), stick, night (behind the game), glass (at, tilt, size, bow: the tube), and what touch takes.
        /// </summary>
        private void Arcade(GameObject go, JObject o)
        {
            JToken glass = o["glass"];
            var tube = new GameObject("tube", typeof(MeshFilter), typeof(MeshRenderer));
            tube.transform.SetParent(go.transform, false);
            tube.transform.localPosition = V(glass["at"], Vector3.zero);
            tube.transform.localRotation = Quaternion.Euler((float)glass["tilt"], 0, 0);
            tube.GetComponent<MeshFilter>().sharedMesh = Tube((float)glass["size"][0], (float)glass["size"][1], (float)glass["bow"]);
            Flat(tube.GetComponent<MeshRenderer>(), "arcade_tube");
            tube.SetActive(false);
            var hands = Hands();
            var speaker = new GameObject("speaker");
            speaker.transform.SetParent(go.transform, false);
            speaker.transform.localPosition = tube.transform.localPosition;
            var voice = Voice(speaker, 0.45f, 6);
            // The whole front of it will do to click on.
            var front = go.AddComponent<BoxCollider>();
            front.isTrigger = true;
            front.center = new Vector3(0, 0.27f, -0.02f);
            front.size = new Vector3(0.62f, 0.80f, 0.30f);
            var arcade = Udon.Add<Arcade>(go, a =>
            {
                a.kind = (int)o["game"];
                a.controls = hands;
                a.stick = V(o["stick"], Vector3.zero);
                a.screen = tube.GetComponent<MeshRenderer>();
                a.dots = AssetDatabase.LoadAssetAtPath<Material>(Materials + "arcade_dots.mat");
                a.night = RigMaterials.Colour(o["night"]);
                a.voice = voice;
                a.start = Clip("chime_2");
                a.tick = Clip("click");
                a.good = Clip("pop");
                a.bad = Clip("spark");
                a.over = Clip("chime_0");
            }, "Play", 2);
            Listen(go, o, arcade, null, "_Mine", new[] { "Finger" });
        }

        /// <summary>A screen that bulges, w by h metres, facing +z. Whoever looks at it has +x on their left.</summary>
        private static Mesh Tube(float w, float h, float bow)
        {
            const string path = "Assets/Udurgh/Shared/Meshes/tube.asset";
            const int n = 6;
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            bool made = mesh == null;
            if (made) mesh = new Mesh { name = "tube" };
            mesh.Clear();
            var uv = Enumerable.Range(0, (n + 1) * (n + 1)).Select(i => new Vector2(i % (n + 1), i / (n + 1)) / n).ToArray();
            mesh.vertices = uv.Select(p => new Vector3((0.5f - p.x) * w, (p.y - 0.5f) * h, bow * (1 - Mathf.Pow(2 * p.x - 1, 2)) * (1 - Mathf.Pow(2 * p.y - 1, 2)))).ToArray();
            mesh.uv = uv;
            mesh.triangles = Enumerable.Range(0, n * n).SelectMany(i =>
            {
                int a = i / n * (n + 1) + i % n;
                return new[] { a, a + n + 1, a + 1, a + 1, a + n + 1, a + n + 2 };
            }).ToArray();
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            System.IO.Directory.CreateDirectory("Assets/Udurgh/Shared/Meshes");
            if (made) AssetDatabase.CreateAsset(mesh, path);
            EditorUtility.SetDirty(mesh);
            return mesh;
        }

        /// <summary>
        /// What comes for people who reach through the glass of the claw machine: the part, standing on its feet and facing
        /// +z. Nobody sees it until then. s: bench (at, yaw: where it leaves people, in the room).
        /// </summary>
        private void Collector(GameObject go, JObject s)
        {
            var keeper = new GameObject(go.name + " keeper");
            keeper.transform.SetParent(Logic, false);
            keeper.transform.SetPositionAndRotation(go.transform.position, go.transform.rotation);
            var body = new GameObject("body").transform;
            body.SetParent(keeper.transform, false);
            go.transform.SetParent(body, true);
            var bench = new GameObject("bench").transform;
            bench.SetParent(Root.transform, false);
            bench.localPosition = V(s["bench"]["at"], Vector3.zero);
            bench.localRotation = Quaternion.Euler(0, (float)s["bench"]["yaw"], 0);
            bench.SetParent(Logic, true);
            var hum = new GameObject("motor");
            // On the figure itself, so that it is only there when that is.
            hum.transform.SetParent(go.transform, false);
            hum.transform.localPosition = Vector3.up;
            var motor = Voice(hum, 0.6f, 14, 1);
            motor.clip = Clip("loop_motor");
            motor.loop = true;
            motor.playOnAwake = true;
            var says = new GameObject("voice");
            says.transform.SetParent(keeper.transform, false);
            var voice = Voice(says, 0.7f, 14, 1);
            // It has to touch people to be noticed by them.
            Send(hum, new JObject { ["tags"] = new JArray("Hand", "Cold"), ["radius"] = 0.35f, ["at_local"] = new JArray(0, 0.1f, 0.25f) });
            Udon.Add<Collector>(keeper, c =>
            {
                c.body = body;
                c.shown = go;
                c.bench = bench;
                c.motor = motor;
                c.voice = voice;
                c.wakes = Clip("collector_wakes");
                c.takes = Clip("collector_takes");
                c.leaves = Clip("creak_1");
            });
        }

        /// <summary>
        /// Shoots pins. s: muzzle (where the point of one lies ready), ready (that one), pin (a loose one to copy, its point
        /// at its origin and its length back along -z). The part's origin is where the hand closes, +z the way it shoots.
        /// </summary>
        private void Launcher(GameObject go, JObject s)
        {
            GameObject pin = Made[(string)s["pin"]], ready = Made[(string)s["ready"]];
            CopyBounds(go, go, out Vector3 centre, out Vector3 size);
            // The pickup's object belongs to its VRCObjectSync, so the brain is on a child of it.
            var works = new GameObject("works");
            works.transform.SetParent(go.transform, false);
            var muzzle = new GameObject("muzzle").transform;
            muzzle.SetParent(works.transform, false);
            muzzle.localPosition = V(s["muzzle"], Vector3.forward * 0.3f);
            var grip = new GameObject("grip").transform;
            grip.SetParent(go.transform, false);
            // VRChat holds a gun with its x forwards and its z up.
            grip.localRotation = Quaternion.LookRotation(Vector3.up, Vector3.right);
            var voice = Voice(works, 0.6f, 12);

            var rack = new GameObject(go.name + " pins").transform;
            rack.SetParent(Logic, false);
            var hit = new GameObject("tick");
            hit.transform.SetParent(rack, false);
            var tick = Voice(hit, 0.5f, 14);
            var pins = new List<Transform>();
            var points = new List<GameObject>();
            for (int i = 0; i < 10; i++)
            {
                var one = UnityEngine.Object.Instantiate(pin, rack);
                one.name = "pin " + i;
                GameObjectUtility.SetStaticEditorFlags(one, 0);
                var point = new GameObject("point");
                point.transform.SetParent(one.transform, false);
                Send(point, new JObject { ["tags"] = new JArray("Projectile", "Weapon", "Damage", "DamageSharp"), ["radius"] = 0.05f });
                point.SetActive(false);
                pins.Add(one.transform);
                points.Add(point);
            }
            pin.SetActive(false);
            var brain = Udon.Add<Launcher>(works, l =>
            {
                l.muzzle = muzzle;
                l.ready = ready;
                l.pins = pins.ToArray();
                l.points = points.ToArray();
                l.tick = tick;
                l.ticks = new[] { Clip("wood_0"), Clip("wood_1") };
                l.voice = voice;
                l.twang = Clip("twang");
            });
            var pickup = MakePickup(go, new Bounds(centre, size), s, brain, "Shoot");
            pickup.orientation = VRC.SDKBase.VRC_Pickup.PickupOrientation.Gun;
            pickup.ExactGun = grip;
        }

        /// <summary>
        /// Shoots light. s: tips (both ends of the string), rest (the middle of it, unpulled), arrow (the part of light that is on it
        /// while it is drawn, its nock at its origin), pull, name. The part's origin is where the hand closes, +z the way it shoots.
        /// </summary>
        private void Bow(GameObject go, JObject s)
        {
            CopyBounds(go, go, out Vector3 centre, out Vector3 size);
            var works = new GameObject("works");
            works.transform.SetParent(go.transform, false);
            var muzzle = new GameObject("muzzle").transform;
            muzzle.SetParent(works.transform, false);
            muzzle.localPosition = V(s["muzzle"], new Vector3(0, 0, 0.12f));
            var grip = new GameObject("grip").transform;
            grip.SetParent(go.transform, false);
            // VRChat holds a gun with its x forwards and its z up.
            grip.localRotation = Quaternion.LookRotation(Vector3.up, Vector3.right);
            Vector3 rest = V(s["rest"], Vector3.back * 0.14f), top = V(s["tips"][0], Vector3.up * 0.5f), low = V(s["tips"][1], Vector3.down * 0.5f);

            var arrow = Made[(string)s["arrow"]];
            GameObjectUtility.SetStaticEditorFlags(arrow, 0);
            arrow.transform.SetParent(works.transform, false);
            arrow.transform.localPosition = rest;
            arrow.transform.localRotation = Quaternion.identity;
            var string_ = new GameObject("string");
            string_.transform.SetParent(works.transform, false);
            var cord = string_.AddComponent<LineRenderer>();
            cord.useWorldSpace = false;
            cord.widthMultiplier = 0.0045f;
            cord.numCornerVertices = 2;
            cord.positionCount = 3;
            cord.SetPositions(new[] { top, rest, low });
            cord.sharedMaterial = Plain("bowstring", "Unlit/Color", m => m.SetColor("_Color", new Color(1, 0.9f, 0.96f)));
            cord.shadowCastingMode = ShadowCastingMode.Off;
            cord.receiveShadows = false;
            cord.lightProbeUsage = LightProbeUsage.Off;

            // What it shoots stays where it was shot, whatever the bow does next.
            var shot = new GameObject(go.name + " shot").transform;
            shot.SetParent(Logic, false);
            var ray = new GameObject("ray", typeof(MeshFilter), typeof(MeshRenderer));
            ray.transform.SetParent(shot, false);
            ray.GetComponent<MeshFilter>().sharedMesh = RayMesh();
            var beam = ray.GetComponent<MeshRenderer>();
            beam.sharedMaterial = Plain("ray", "Udurgh/Ray", null);
            beam.shadowCastingMode = ShadowCastingMode.Off;
            beam.receiveShadows = false;
            beam.lightProbeUsage = LightProbeUsage.Off;
            beam.reflectionProbeUsage = ReflectionProbeUsage.Off;
            const float longish = 1.6f;
            var head = new GameObject("head");
            head.transform.SetParent(shot, false);
            var blow = head.AddComponent<VRCContactSender>();
            blow.shapeType = ContactBase.ShapeType.Capsule;
            blow.radius = 0.12f;
            blow.height = longish;
            blow.collisionTags = new List<string> { "Projectile", "Weapon", "Damage", "DamageBlunt" };
            blow.contentTypes = DynamicsUsageFlags.Everything;
            var ember = new GameObject("ember");
            ember.transform.SetParent(shot, false);
            var fire = ember.AddComponent<VRCContactSender>();
            fire.radius = 0.28f;
            fire.collisionTags = new List<string> { "Fire", "Hot" };
            fire.contentTypes = DynamicsUsageFlags.Everything;
            foreach (var (x, wide, high) in new[] { (-0.05f, 0.20f, 0.20f), (0.05f, 0.26f, 0.30f) })
            {
                var card = new GameObject("flame", typeof(MeshFilter), typeof(MeshRenderer));
                card.transform.SetParent(ember.transform, false);
                card.transform.localPosition = new Vector3(x, -0.03f, x * 0.5f);
                card.transform.localScale = new Vector3(wide, high, 1);
                card.GetComponent<MeshFilter>().sharedMesh = Card();
                Flat(card.GetComponent<MeshRenderer>(), "flame");
            }
            var there = new GameObject("landing");
            there.transform.SetParent(shot, false);
            var far = Voice(there, 0.9f, 22, 1.5f);
            var voice = Voice(works, 0.7f, 18, 0.8f);
            var stars = Burst(shot, "stars", new JValue("#ffd0e6"));
            var petals = Burst(shot, "petals", null);
            var bright = stars.main;
            bright.startSpeed = new ParticleSystem.MinMaxCurve(0.5f, 2.6f);
            bright.startSize = new ParticleSystem.MinMaxCurve(0.02f, 0.07f);
            var glow = Glow(shot.gameObject, Vector3.zero, new JObject { ["colour"] = "#ff9ccc", ["power"] = 7, ["reach"] = 5, ["bulb"] = 0.25f, ["moves"] = true });
            var brain = Udon.Add<global::Bow>(works, b =>
            {
                b.muzzle = muzzle;
                b.arrow = arrow.transform;
                b.cord = cord;
                b.rest = rest;
                b.pull = F(s, "pull", 0.36f);
                b.ray = beam;
                b.head = head.transform;
                b.longish = longish;
                b.stars = stars;
                b.petals = petals;
                b.glow = glow;
                b.ember = ember;
                b.voice = voice;
                b.there = far;
                b.drawn = Clip("bow_draws");
                b.loosed = Clip("bow_looses");
                b.fizzle = Clip("chime_4");
                b.lands = Clip("wall_heavy");
            });
            head.SetActive(false);
            ember.SetActive(false);
            beam.enabled = false;
            arrow.SetActive(false);
            var pickup = MakePickup(go, new Bounds(centre, size), s, brain, "Hold to draw, let go to shoot");
            pickup.orientation = VRC.SDKBase.VRC_Pickup.PickupOrientation.Gun;
            pickup.ExactGun = grip;
            Udon.Add<Relay>(go, l => l.eased = "_Loose");
        }

        /// <summary>
        /// Spinning tops in a bowl that has its lowest place here. s: tops and cords (parts, one cord to each top; a top's origin is its
        /// point, and a cord is pulled along its z), profile (the bowl: [how far from the middle, how high]).
        /// </summary>
        private void Tops(GameObject go, JObject s)
        {
            GameObject[] tops = s["tops"].Select(n => Made[(string)n]).ToArray(), cords = s["cords"].Select(n => Made[(string)n]).ToArray();
            var brain = new GameObject(go.name + " brain");
            brain.transform.SetParent(Logic, false);
            brain.transform.SetPositionAndRotation(go.transform.position, go.transform.rotation);
            var knocks = new GameObject("knocks");
            knocks.transform.SetParent(brain.transform, false);
            var voices = tops.Select(t =>
            {
                GameObjectUtility.SetStaticEditorFlags(t, 0);
                var voice = Voice(t, 0.3f, 11, 0.8f);
                voice.clip = Clip("loop_top");
                voice.loop = true;
                return voice;
            }).ToArray();
            var sparks = Burst(brain.transform, "sparks", null);
            var hot = sparks.main;
            hot.startSize = new ParticleSystem.MinMaxCurve(0.008f, 0.022f);
            hot.startSpeed = new ParticleSystem.MinMaxCurve(1, 3.4f);
            var game = Udon.Add<global::Tops>(brain, t =>
            {
                t.tops = tops.Select(o => o.transform).ToArray();
                t.cords = cords.Select(o => o.transform).ToArray();
                t.far = s["profile"].Select(p => (float)p[0]).ToArray();
                t.high = s["profile"].Select(p => (float)p[1]).ToArray();
                t.wide = F(s, "wide", 0.29f);
                t.voices = voices;
                t.knocks = Voice(knocks, 0.8f, 16, 1.5f);
                t.zip = Clip("top_zip");
                t.clashes = new[] { "top_clash_0", "top_clash_1", "top_clash_2" }.Select(Clip).ToArray();
                t.falls = Clip("top_falls");
                t.sparks = sparks;
                t.seen = tops[0].transform.parent.gameObject;
            });
            for (int i = 0; i < cords.Length; i++)
            {
                GameObjectUtility.SetStaticEditorFlags(cords[i], 0);
                int which = i;
                Udon.Add<Press>(cords[i], p =>
                {
                    p.target = game;
                    p.message = "_Pull" + which;
                }, "Pull", 2.4f);
                Interactable(cords[i], s);
            }
            Room.listeners = (Room.listeners ?? new UdonSharpBehaviour[0]).Append(game).ToArray();
        }

        /// <summary>An instrument. What is clicked and what is struck go with the part it is on, so that a burnt guitar is silent.</summary>
        private void Jam(GameObject go, JObject s)
        {
            if (s["on"] != null) go.transform.SetParent(Made[(string)s["on"]].transform, true);
            var brain = new GameObject(go.name + " brain");
            brain.transform.SetParent(Logic, false);
            brain.transform.position = s["voice_at"] != null ? Visual.TransformPoint(V(s["voice_at"], Vector3.zero)) : go.transform.position;
            var voices = new AudioSource[(int)F(s, "voices", 6)];
            for (int i = 0; i < voices.Length; i++)
            {
                var one = new GameObject("voice " + i);
                one.transform.SetParent(brain.transform, false);
                voices[i] = Voice(one, F(s, "volume", 0.5f), F(s, "reach", 16), 1.2f);
            }
            List<string> names = s["sounds"].Select(n => (string)n).ToList();
            JToken[] tune = s["tune"].OrderBy(n => (float)n[0]).ToArray();
            JObject keys = s["keys"] as JObject;
            const int step = 6;
            int Clip6(int note) => Mathf.Clamp((note + step / 2) / step, 0, names.Count - 1);
            Transform low = null;
            if (keys != null)
            {
                low = new GameObject("lowest key").transform;
                low.SetParent(go.transform, false);
                low.position = Visual.TransformPoint(V(keys["low"], Vector3.zero));
            }
            ParticleSystem bits = Burst(brain.transform, "notes", null);
            var jam = Udon.Add<global::Jam>(brain, j =>
            {
                j.voices = voices;
                j.clips = names.Select(Clip).ToArray();
                j.tempo = F(s, "tempo", 112);
                j.length = F(s, "beats", 32);
                j.rounds = (int)F(s, "rounds", 2);
                j.beats = tune.Select(n => (float)n[0]).ToArray();
                j.louds = tune.Select(n => (float)n[2]).ToArray();
                j.notes = keys == null ? new int[0] : tune.Select(n => (int)n[1]).ToArray();
                j.sounds = tune.Select(n => keys == null ? names.IndexOf((string)n[1]) : Clip6((int)n[1])).ToArray();
                j.pitches = tune.Select(n => keys == null ? 1f : Mathf.Pow(2, ((int)n[1] - Clip6((int)n[1]) * step) / 12f)).ToArray();
                j.chords = s["chords"] == null ? new int[0] : s["chords"].Select(n => names.IndexOf((string)n)).ToArray();
                j.low = low;
                j.step = step;
                if (keys != null)
                {
                    j.wide = F(keys, "wide", 0.0236f);
                    j.whites = (int)F(keys, "whites", 36);
                    j.lit = keys["lit"].Select(n => Made[(string)n].transform).ToArray();
                    foreach (Transform t in j.lit)
                    {
                        GameObjectUtility.SetStaticEditorFlags(t.gameObject, 0);
                        t.gameObject.SetActive(false);
                    }
                }
                j.bits = bits;
            });
            if (s["hand"] is JObject hand)
            {
                var struck = new GameObject(go.name + " touch");
                struck.transform.SetParent(go.transform, false);
                jam.reactor = Listen(struck, hand, jam, "_Touched", null);
                Udon.Apply(jam);
            }
            Udon.Add<Press>(go, p =>
            {
                p.target = jam;
                p.message = "_Play";
            }, (string)s["text"] ?? "Play", 2.4f);
            var box = go.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.size = V(s["size"], Vector3.one * 0.3f);
            Room.listeners = (Room.listeners ?? new UdonSharpBehaviour[0]).Append(jam).ToArray();
        }

        /// <summary>A material that no room asks for by name, made the first time.</summary>
        private static Material Plain(string name, string shader, Action<Material> set)
        {
            string path = Materials + name + ".mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material != null) return material;
            material = new Material(Shader.Find(shader));
            set?.Invoke(material);
            AssetDatabase.CreateAsset(material, path);
            return material;
        }

        /// <summary>For Ray.shader, which makes the shape. x: how far round, y: which part, z: how far along.</summary>
        private static Mesh RayMesh()
        {
            const string path = "Assets/Udurgh/Shared/Meshes/ray.asset";
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (mesh != null) return mesh;
            var points = new List<Vector3>();
            var faces = new List<int>();
            foreach (var (part, round, along) in new[] { (0, 6, 40), (1, 12, 40), (2, 2, 220), (3, 2, 220) })
            {
                int first = points.Count;
                for (int j = 0; j <= along; j++)
                    // Closer together where it begins, which is where somebody is.
                    for (int i = 0; i <= round; i++) points.Add(new Vector3((float)i / round, part, Mathf.Pow((float)j / along, 1.5f)));
                for (int j = 0; j < along; j++)
                    for (int i = 0; i < round; i++)
                    {
                        int a = first + j * (round + 1) + i, b = a + round + 1;
                        faces.AddRange(new[] { a, b, a + 1, a + 1, b, b + 1 });
                    }
            }
            mesh = new Mesh { name = "ray" };
            mesh.SetVertices(points);
            mesh.SetTriangles(faces, 0);
            mesh.bounds = new Bounds(new Vector3(0, 0, 23), new Vector3(1.5f, 1.5f, 48));
            AssetDatabase.CreateAsset(mesh, path);
            return mesh;
        }

        // -- odds and ends ------------------------------------------------------------------------------

        /// <summary>
        /// One of the switches that set how the world treats whoever turns it; see Comforts.cs, which WorldTools wires it to.
        /// s: which, from and step (degrees about z), words (one to a place).
        /// </summary>
        private void Comfort(GameObject go, JObject s)
        {
            var voice = Voice(go, 0.4f, 5);
            string[] words = s["words"].Select(w => (string)w).ToArray();
            var one = Udon.Add<ComfortSwitch>(go, c =>
            {
                c.which = (int)s["which"];
                c.knob = go.transform;
                c.from = F(s, "from", 32);
                c.step = F(s, "step", -64);
                c.words = words;
                c.voice = voice;
                c.click = Clip("click");
            }, words[0], 2);
            Interactable(go, new JObject { ["handle"] = 0.13f });
            var finger = Listen(go, new JObject { ["radius"] = 0.07f, ["cooldown"] = 0.4f }, one, "", "_Mine", new[] { "Finger" });
            Udon.Add<ComfortSwitch>(go, c => c.reactor = finger);
        }

        /// <summary>Who it tells is filled in when the world is put together.</summary>
        private void Press(GameObject go, JObject s)
        {
            var voice = Voice(go, 0.4f, 6);
            Udon.Add<Press>(go, p =>
            {
                p.message = (string)s["message"];
                p.voice = voice;
                p.click = Clip((string)s["sound"] ?? "click");
            }, (string)s["text"] ?? "", 2);
            Interactable(go, s);
        }

        /// <summary>Where it leads is filled in when the world is put together. yaw: the way out of it, in the room.</summary>
        private void Hole(GameObject go, JObject s)
        {
            var voice = Voice(go, 0.5f, 6);
            var arrive = new GameObject("arrive").transform;
            arrive.SetParent(go.transform, false);
            arrive.localRotation = Quaternion.Euler(0, F(s, "yaw", 0), 0);
            arrive.localPosition = arrive.localRotation * Vector3.forward * F(s, "out", 1) + Vector3.up * (0.03f - F(s, "down", 0));
            // A painting: size is its width and height, and that far in front of it is near enough to be on the way in.
            bool painting = s["size"] != null;
            if (painting)
            {
                var front = go.AddComponent<BoxCollider>();
                front.isTrigger = true;
                front.size = new Vector3((float)s["size"][0] - 0.3f, (float)s["size"][1] + F(s, "down", 0) * 0.5f, 0.62f);
                front.center = new Vector3(0, -F(s, "down", 0) * 0.25f, 0.31f);
                voice.volume = 0.7f;
            }
            Reactor touched = null;
            var hole = Udon.Add<Hole>(go, h =>
            {
                h.way = (string)s["way"];
                h.arrive = arrive;
                h.voice = voice;
                h.voice.clip = Clip(painting ? "splash_1" : "rustle_1");
                if (!painting) return;
                h.paint = go.GetComponent<Renderer>();
                h.size = new Vector2((float)s["size"][0], (float)s["size"][1]);
                h.down = F(s, "down", 0);
            }, (string)s["text"] ?? (painting ? "Jump in" : "Squeeze through"), 3);
            if (painting)
            {
                var zone = new JObject { ["size"] = Arr(new Vector3((float)s["size"][0], (float)s["size"][1], 0.06f)), ["at_local"] = Arr(Vector3.zero), ["sounds"] = new JArray("drip_0", "drip_1", "drip_2"), ["volume"] = 0.35f };
                touched = Listen(go, zone, hole, "_Touched", null);
                Udon.Add<Hole>(go, h => h.reactor = touched);
            }
            Interactable(go, s);
        }

        /// <summary>One end of a ball that is walked into. What is on it is photographed when the world is baked.</summary>
        private void Wormhole(GameObject go, JObject s)
        {
            float radius = F(s, "radius", 1);
            go.transform.localScale = Vector3.one * radius;
            go.AddComponent<MeshFilter>().sharedMesh = RoomTools.Globe();
            var seen = go.AddComponent<MeshRenderer>();
            seen.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            seen.receiveShadows = false;
            seen.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
            seen.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
            const string path = "Assets/Udurgh/Shared/Materials/wormhole.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null) AssetDatabase.CreateAsset(material = new Material(Shader.Find("Udurgh/Wormhole")), path);
            seen.sharedMaterial = material;
            var arrive = new GameObject("arrive").transform;
            arrive.SetParent(go.transform, false);
            var voice = Voice(go, 0.35f, 6);
            voice.clip = Clip((string)s["sound"] ?? "rustle_1");
            Udon.Add<Wormhole>(go, w =>
            {
                w.way = (string)s["way"];
                w.ball = seen;
                w.radius = radius;
                w.rest = F(s, "over", 1.5f);
                w.arrive = arrive;
                w.voice = voice;
            });
        }

        private static void Interactable(GameObject go, JObject s)
        {
            if (go.GetComponent<Collider>() != null) return;
            CopyBounds(go, go, out Vector3 centre, out Vector3 size);
            var box = go.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.center = centre;
            box.size = Vector3.Max(size, Vector3.one * F(s, "handle", 0.12f));
        }

        public static AudioSource Voice(GameObject go, float volume, float reach, float near = 0.4f)
        {
            var a = go.GetComponent<AudioSource>();
            if (a != null) return a;
            a = go.AddComponent<AudioSource>();
            a.playOnAwake = false;
            a.spatialBlend = 1;
            a.dopplerLevel = 0;
            a.volume = volume;
            a.minDistance = near;
            a.maxDistance = reach;
            a.rolloffMode = AudioRolloffMode.Custom;
            // Full as far as near, a fifth half way from there, or half way in all if that is further.
            float full = Mathf.Clamp(near / reach, 0, 0.9f);
            a.SetCustomCurve(AudioSourceCurveType.CustomRolloff, new AnimationCurve(
                new Keyframe(0, 1, 0, 0), new Keyframe(full, 1, 0, -2), new Keyframe(Mathf.Max(0.5f, (1 + full) / 2), 0.22f), new Keyframe(1, 0, 0, 0)));
            var spatial = go.AddComponent<VRCSpatialAudioSource>();
            spatial.EnableSpatialization = true;
            spatial.UseAudioSourceVolumeCurve = true;
            spatial.Gain = 0;
            spatial.Near = 0;
            spatial.Far = reach;
            return a;
        }

        /// <summary>A shared sound, or with "Id/name" one from that room's own Audio folder.</summary>
        /// <summary>A room that asks for two of these does not mind which, and gets every take there is. One alone is a choice.</summary>
        private static List<string> Takes(List<string> names)
        {
            foreach (string kind in new[] { "cloth_", "wood_", "tink_", "metal_", "rustle_" })
            {
                if (names.Count(n => n.StartsWith(kind)) < 2) continue;
                for (int i = 0; System.IO.File.Exists(Audio + kind + i + ".ogg"); i++)
                    if (!names.Contains(kind + i)) names.Add(kind + i);
            }
            return names;
        }

        public static AudioClip Clip(string name)
        {
            string path = name.Contains("/") ? RoomTools.Rooms + name.Replace("/", "/Audio/") : Audio + name;
            var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(path + ".ogg");
            if (clip == null) Debug.LogWarning("[Udurgh] no sound called " + name);
            return clip;
        }

        public static void Flat(Renderer r, string material)
        {
            r.sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>(Materials + material + ".mat");
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
            r.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
        }

        /// <summary>As wide and high as Unity's quad, facing the same way, and round.</summary>
        private static Mesh Disc()
        {
            const string path = "Assets/Udurgh/Shared/Meshes/disc.asset";
            const int n = 64;
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (mesh != null) return mesh;
            var rim = Enumerable.Range(0, n).Select(i => new Vector3(Mathf.Sin(i * 2 * Mathf.PI / n), Mathf.Cos(i * 2 * Mathf.PI / n), 0) * 0.5f).ToArray();
            mesh = new Mesh
            {
                name = "disc",
                vertices = rim,
                normals = rim.Select(_ => Vector3.back).ToArray(),
                uv = rim.Select(p => new Vector2(p.x + 0.5f, p.y + 0.5f)).ToArray(),
                triangles = Enumerable.Range(1, n - 2).SelectMany(i => new[] { 0, i, i + 1 }).ToArray(),
            };
            mesh.RecalculateBounds();
            System.IO.Directory.CreateDirectory("Assets/Udurgh/Shared/Meshes");
            AssetDatabase.CreateAsset(mesh, path);
            return mesh;
        }

        /// <summary>A unit card standing on its bottom edge.</summary>
        private static Mesh Card()
        {
            const string path = "Assets/Udurgh/Shared/Meshes/card.asset";
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (mesh != null) return mesh;
            mesh = new Mesh
            {
                name = "card",
                vertices = new[] { new Vector3(-.5f, 0), new Vector3(.5f, 0), new Vector3(.5f, 1), new Vector3(-.5f, 1) },
                uv = new[] { Vector2.zero, Vector2.right, Vector2.one, Vector2.up },
                triangles = new[] { 0, 2, 1, 0, 3, 2 },
            };
            mesh.bounds = new Bounds(new Vector3(0, .5f, 0), new Vector3(1.2f, 1.2f, 1.2f));
            System.IO.Directory.CreateDirectory("Assets/Udurgh/Shared/Meshes");
            AssetDatabase.CreateAsset(mesh, path);
            return mesh;
        }

        public static float F(JObject o, string key, float otherwise) => o[key] == null || o[key].Type == JTokenType.Boolean ? otherwise : (float)o[key];

        public static Vector3 V(JToken t, Vector3 otherwise) => t == null ? otherwise : new Vector3((float)t[0], (float)t[1], t.Count() > 2 ? (float)t[2] : 0);

        // -- particles ------------------------------------------------------------------------------------

        private static ParticleSystem Particles(Transform parent, string name, string material, out ParticleSystemRenderer r)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var p = go.AddComponent<ParticleSystem>();
            r = go.GetComponent<ParticleSystemRenderer>();
            Flat(r, material);
            var main = p.main;
            main.playOnAwake = false;
            main.loop = false;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            var e = p.emission;
            e.enabled = false;
            return p;
        }

        /// <summary>A handful, let go by Reactor.Emit where something was touched.</summary>
        public static ParticleSystem Burst(Transform parent, string kind, JToken colour)
        {
            string material = "bit_dot";
            float speed = 1.5f, size = 0.02f, life = 0.7f, gravity = 1, spin = 0, cone = 60;
            var tint = new Color(1, 1, 1, 0.9f);
            switch (kind)
            {
                case "shards": material = "bit_shard"; speed = 2.6f; size = 0.045f; life = 1.4f; spin = 9; tint = new Color(0.8f, 0.95f, 1, 0.8f); break;
                case "splinters": material = "bit_shard"; speed = 2.2f; size = 0.05f; life = 1.3f; spin = 7; tint = new Color(0.62f, 0.42f, 0.24f); break;
                case "drops": material = "bit_dot"; speed = 1.6f; size = 0.018f; life = 0.6f; cone = 25; tint = new Color(0.8f, 0.92f, 1, 0.8f); break;
                case "stream": material = "bit_dot"; speed = 0.25f; size = 0.022f; life = 0.55f; cone = 2; tint = new Color(0.8f, 0.92f, 1, 0.75f); break;
                case "steam": speed = 0.25f; size = 0.07f; life = 1.5f; gravity = -0.06f; cone = 10; tint = new Color(1, 1, 1, 0.16f); break;
                case "sparks": material = "bit_spark"; speed = 2.4f; size = 0.012f; life = 0.5f; tint = new Color(1, 0.8f, 0.45f); break;
                case "dust": speed = 0.35f; size = 0.12f; life = 1.4f; gravity = -0.02f; tint = new Color(0.8f, 0.75f, 0.65f, 0.25f); break;
                case "leaves": material = "bit_petal"; speed = 0.8f; size = 0.05f; life = 2.2f; gravity = 0.12f; spin = 4; tint = new Color(0.35f, 0.55f, 0.22f); break;
                case "petals": material = "bit_petal"; speed = 0.7f; size = 0.035f; life = 3; gravity = 0.06f; spin = 3; tint = new Color(1, 0.72f, 0.82f); break;
                case "crumbs": speed = 0.8f; size = 0.014f; life = 0.6f; tint = new Color(0.85f, 0.65f, 0.4f); break;
                case "smoke": speed = 0.22f; size = 0.05f; life = 1.6f; gravity = -0.05f; cone = 8; tint = new Color(0.75f, 0.75f, 0.8f, 0.22f); break;
                case "notes": material = "bit_note"; speed = 0.5f; size = 0.09f; life = 2; gravity = -0.06f; tint = new Color(0.45f, 1, 0.95f); break;
                case "bubbles": material = "bit_bubble"; speed = 0.4f; size = 0.05f; life = 2.6f; gravity = -0.05f; break;
                case "stars": material = "bit_spark"; speed = 0.6f; size = 0.03f; life = 1.4f; gravity = 0.05f; tint = new Color(1, 0.9f, 0.7f); break;
                case "snow": speed = 0.5f; size = 0.025f; life = 1.4f; gravity = 0.25f; break;
            }
            if (colour != null) { float a = tint.a; tint = RigMaterials.Colour(colour); tint.a = a; }
            var p = Particles(parent, kind, material, out var r);
            var main = p.main;
            main.startLifetime = new ParticleSystem.MinMaxCurve(life * 0.6f, life);
            main.startSpeed = new ParticleSystem.MinMaxCurve(speed * 0.4f, speed);
            main.startSize = new ParticleSystem.MinMaxCurve(size * 0.5f, size);
            main.startRotation = new ParticleSystem.MinMaxCurve(0, 6.28f);
            main.gravityModifier = gravity;
            main.startColor = tint;
            main.maxParticles = 80;
            var shape = p.shape;
            shape.shapeType = ParticleSystemShapeType.Cone;
            shape.angle = cone;
            shape.radius = 0.02f;
            shape.rotation = new Vector3(-90, 0, 0);
            Fade(p);
            if (spin > 0)
            {
                var rot = p.rotationOverLifetime;
                rot.enabled = true;
                rot.z = new ParticleSystem.MinMaxCurve(-spin, spin);
            }
            return p;
        }

        private static void Fade(ParticleSystem p)
        {
            var c = p.colorOverLifetime;
            c.enabled = true;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0) },
                new[] { new GradientAlphaKey(0, 0), new GradientAlphaKey(1, 0.12f), new GradientAlphaKey(1, 0.6f), new GradientAlphaKey(0, 1) });
            c.color = g;
        }

        /// <summary>Air with something in it. s: of, size (the box it fills), rate, colour.</summary>
        private static void Bits(GameObject go, JObject s)
        {
            string of = (string)s["of"];
            Vector3 box = V(s["size"], new Vector3(6, 3, 6));
            string material = "bit_dot";
            float rate = 10, life = 6, size = 0.015f, fall = 0, drift = 0.06f, noise = 0.1f, spin = 0;
            var tint = new Color(1, 1, 1, 0.5f);
            bool top = false, stretch = false;
            switch (of)
            {
                case "rain": material = "bit_streak"; rate = 260; life = box.y / 8.5f; size = 0.014f; fall = 8.5f; drift = 0; noise = 0; top = stretch = true; tint.a = 0.35f; break;
                case "snow": rate = 60; life = box.y / 0.6f; size = 0.028f; fall = 0.6f; noise = 0.25f; top = true; tint.a = 0.9f; break;
                case "embers": material = "bit_spark"; rate = 9; life = 3; size = 0.016f; fall = -0.7f; noise = 0.4f; tint = new Color(1, 0.55f, 0.2f); break;
                case "smoke": rate = 14; life = 3.4f; size = 0.3f; fall = -0.7f; noise = 0.35f; tint = new Color(0.16f, 0.15f, 0.15f, 0.3f); break;
                case "motes": rate = 9; life = 9; size = 0.012f; tint = new Color(1, 0.93f, 0.8f, 0.4f); break;
                case "leaves": material = "bit_petal"; rate = 3; life = box.y / 0.5f; size = 0.055f; fall = 0.5f; noise = 0.35f; spin = 2; top = true; tint = new Color(0.62f, 0.5f, 0.2f); break;
                case "petals": material = "bit_petal"; rate = 8; life = box.y / 0.45f; size = 0.04f; fall = 0.45f; noise = 0.35f; spin = 2; top = true; tint = new Color(1, 0.75f, 0.85f); break;
                case "bubbles": material = "bit_bubble"; rate = 4; life = 8; size = 0.09f; fall = -0.35f; noise = 0.15f; tint.a = 0.6f; break;
                case "fireflies": material = "bit_spark"; rate = 5; life = 7; size = 0.03f; noise = 0.5f; tint = new Color(0.8f, 1, 0.35f); break;
                case "stars": material = "bit_spark"; rate = 10; life = 5; size = 0.02f; tint = new Color(1, 0.9f, 1); break;
                case "steam": rate = 7; life = 2.2f; size = 0.14f; fall = -0.25f; noise = 0.12f; tint.a = 0.10f; break;
            }
            if (s["colour"] != null) { float a = tint.a; tint = RigMaterials.Colour(s["colour"]); tint.a = a; }
            var p = Particles(go.transform, of, material, out var r);
            var main = p.main;
            main.playOnAwake = main.loop = main.prewarm = true;
            main.startLifetime = new ParticleSystem.MinMaxCurve(life * 0.8f, life);
            main.startSpeed = 0;
            main.startSize = new ParticleSystem.MinMaxCurve(size * 0.6f, size * F(s, "scale", 1.2f));
            main.startColor = tint;
            main.startRotation = stretch ? 0 : new ParticleSystem.MinMaxCurve(0, 6.28f);
            rate = F(s, "rate", rate);
            main.maxParticles = Mathf.CeilToInt(rate * life * 1.2f) + 4;
            var e = p.emission;
            e.enabled = true;
            e.rateOverTime = rate;
            var shape = p.shape;
            shape.shapeType = ParticleSystemShapeType.Box;
            shape.scale = top ? new Vector3(box.x, 0.1f, box.z) : box;
            shape.position = top ? new Vector3(0, box.y * 0.5f, 0) : Vector3.zero;
            var v = p.velocityOverLifetime;
            v.enabled = true;
            v.space = ParticleSystemSimulationSpace.World;
            v.x = new ParticleSystem.MinMaxCurve(-drift, drift);
            v.y = new ParticleSystem.MinMaxCurve(-fall * 1.1f, -fall * 0.9f);
            v.z = new ParticleSystem.MinMaxCurve(-drift, drift);
            if (noise > 0)
            {
                var n = p.noise;
                n.enabled = true;
                n.strength = noise;
                n.frequency = 0.4f;
                n.quality = ParticleSystemNoiseQuality.Low;
            }
            if (spin > 0)
            {
                var rot = p.rotationOverLifetime;
                rot.enabled = true;
                rot.z = new ParticleSystem.MinMaxCurve(-spin, spin);
            }
            if (stretch)
            {
                r.renderMode = ParticleSystemRenderMode.Stretch;
                r.velocityScale = 0.045f;
                r.lengthScale = 1;
            }
            else Fade(p);
        }
    }
}
