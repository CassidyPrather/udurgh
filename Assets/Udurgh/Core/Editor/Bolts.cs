using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// A bolt for every room, and what goes with one that is shot: the closed door on both sides, and the box that hides
    /// the room from everybody else. The commons has the bolt itself, as the parts lock_plate, lock_bolt and lock_flag, and
    /// lock_reset, the button under it that puts that one room back.
    /// </summary>
    public static class Bolts
    {
        // Metres on every side of a room's bounds.
        private const float Round = 12;

        public static void Hang(RoomDirector director, HomeKeeper keeper, Dictionary<Room, GameObject> shut)
        {
            Room commons = director.rooms[0];
            var made = new[] { "lock_plate", "lock_bolt", "lock_flag", "lock_reset" }.Select(n => commons.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == n)).ToArray();
            if (made.Any(m => m == null)) return;
            var root = new GameObject("Locks");
            int count = director.rooms.Length;
            Bolt[] bolts = new Bolt[count];
            GameObject[] shrouds = new GameObject[count], outside = new GameObject[count], inside = new GameObject[count];
            var portal = Object.FindObjectOfType<Portal>(true);
            var locks = Udon.Add<Locks>(root, l =>
            {
                l.director = director;
                l.homes = keeper;
            });
            Physics.SyncTransforms();
            for (int i = 1; i < count; i++)
            {
                Room room = director.rooms[i];
                if (room.alone) continue;
                Transform own = room.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "lock place");
                if (own == null && portal.ins[i] == null)
                {
                    Debug.LogWarning($"[Udurgh] {room.id} has neither a door nor a spot \"lock\", so it cannot be bolted");
                    continue;
                }
                var go = new GameObject("Bolt " + room.id);
                go.transform.SetParent(root.transform, false);
                if (own != null) go.transform.SetPositionAndRotation(own.position, own.rotation);
                else go.transform.SetPositionAndRotation(room.transform.TransformPoint(Beside(room)), room.transform.rotation);
                Transform Copy(Transform part)
                {
                    var copy = Loose(Object.Instantiate(part.gameObject, go.transform));
                    copy.name = part.name;
                    copy.transform.localPosition = Vector3.zero;
                    copy.transform.localRotation = Quaternion.identity;
                    copy.SetActive(true);
                    return copy.transform;
                }
                Copy(made[0]);
                Transform slide = Copy(made[1]), flag = Copy(made[2]);
                var box = go.AddComponent<BoxCollider>();
                box.isTrigger = true;
                box.size = new Vector3(0.24f, 0.16f, 0.12f);
                box.center = new Vector3(0, 0, 0.04f);
                var voice = RoomRig.Voice(go, 0.7f, 7);
                var reset = new GameObject("reset");
                reset.transform.SetParent(go.transform, false);
                reset.transform.localPosition = new Vector3(0, -0.115f, 0);
                var button = Copy(made[3]);
                button.SetParent(reset.transform, false);
                button.localPosition = Vector3.zero;
                var press = reset.AddComponent<BoxCollider>();
                press.isTrigger = true;
                press.size = new Vector3(0.08f, 0.06f, 0.08f);
                press.center = new Vector3(0, 0, 0.02f);
                var ding = RoomRig.Voice(reset, 0.4f, 6);
                Udon.Add<Press>(reset, p =>
                {
                    p.message = nameof(Restorer._Restore);
                    p.voice = ding;
                    p.click = RoomRig.Clip("ding");
                }, "Put this room back", 1.8f);
                int index = i;
                bolts[i] = Udon.Add<Bolt>(go, b =>
                {
                    b.locks = locks;
                    b.room = index;
                    b.slide = slide;
                    b.flag = flag;
                    b.voice = voice;
                    b.shoots = RoomRig.Clip("bolt_shoots");
                    b.draws = RoomRig.Clip("bolt_draws");
                }, "Bolt the door", 1.8f);

                shrouds[i] = Shroud(room, root.transform);
                if (!shut.TryGetValue(room, out GameObject door)) continue;
                outside[i] = Loose(door);
                // The same door from in here: its good side faces the room.
                Transform way = portal.ins[i].transform;
                var copyOf = Loose(Object.Instantiate(door, root.transform));
                copyOf.name = "shut " + room.id;
                Quaternion turn = room.transform.rotation * Quaternion.Euler(0, 180, 0) * Quaternion.Inverse(way.rotation);
                copyOf.transform.SetPositionAndRotation(room.transform.position + turn * (door.transform.position - way.position), turn * door.transform.rotation);
                copyOf.SetActive(false);
                inside[i] = copyOf;
            }
            foreach (Transform one in made) one.gameObject.SetActive(false);
            Udon.Add<Locks>(root, l =>
            {
                l.bolts = bolts;
                l.shrouds = shrouds;
                l.outside = outside;
                l.inside = inside;
                l.missing = Enumerable.Range(1, count - 1).Where(i => Lesser.Rooms().Contains(director.rooms[i].id)).ToArray();
            });

            Udon.Add<RoomDirector>(director.gameObject, d => d.locks = locks);
            Udon.Add<Portal>(portal.gameObject, p => p.locks = locks);
            Udon.Add<HomeKeeper>(keeper.gameObject, k => k.locks = locks);
            for (int i = 1; i < count; i++)
                foreach (Doorway side in new[] { portal.ins[i], portal.outs[i] }.Where(d => d != null))
                {
                    side.locks = locks;
                    side.room = i;
                    Udon.Apply(side);
                }
            foreach (Hole hole in Object.FindObjectsOfType<Hole>(true))
            {
                hole.locks = locks;
                hole.from = System.Array.IndexOf(director.rooms, hole.GetComponentInParent<Room>(true));
                Udon.Apply(hole);
            }
            foreach (Wormhole ball in Object.FindObjectsOfType<Wormhole>(true))
            {
                ball.locks = locks;
                Udon.Apply(ball);
            }
            // A room without a door lies under every room with one that has a hole into it.
            var cellars = Enumerable.Repeat(-1, count).ToArray();
            foreach (var pair in Object.FindObjectsOfType<Hole>(true).GroupBy(h => h.way).Select(g => g.ToArray()).Where(g => g.Length == 2))
                foreach (var (up, down) in new[] { (pair[0].from, pair[1].from), (pair[1].from, pair[0].from) })
                    if (up > 0 && down > 0 && portal.ins[up] != null && portal.ins[down] == null) cellars[up] = down;
            Udon.Add<Locks>(root, l => l.cellars = cellars);
            foreach (Intercom intercom in Object.FindObjectsOfType<Intercom>(true)) Udon.Add<Intercom>(intercom.gameObject, c => c.locks = locks);
        }

        /// <summary>By the door, on the right of whoever is about to leave, on whatever wall there is.</summary>
        private static Vector3 Beside(Room room)
        {
            var at = new Vector3(-1.06f, 1.18f, 0.02f);
            Vector3 from = room.transform.TransformPoint(new Vector3(at.x, at.y, 1.1f));
            foreach (var hit in Physics.RaycastAll(from, -room.transform.forward, 1.6f, ~0, QueryTriggerInteraction.Ignore).OrderBy(h => h.distance))
            {
                float z = room.transform.InverseTransformPoint(hit.point).z;
                if (z > 0.6f) continue;
                at.z = z + 0.002f;
                break;
            }
            return at;
        }

        /// <summary>Something that is there only at times, so nothing was baked about it.</summary>
        private static GameObject Loose(GameObject go)
        {
            foreach (Transform t in go.GetComponentsInChildren<Transform>(true))
            {
                GameObjectUtility.SetStaticEditorFlags(t.gameObject, 0);
                if (t.TryGetComponent(out MeshRenderer r)) r.receiveGI = ReceiveGI.LightProbes;
            }
            return go;
        }

        private static GameObject Shroud(Room room, Transform parent)
        {
            const string path = "Assets/Udurgh/Shared/Materials/shroud.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null) AssetDatabase.CreateAsset(material = new Material(Shader.Find("Udurgh/Shroud")), path);
            var go = new GameObject("shroud " + room.id);
            go.transform.SetParent(parent, false);
            go.transform.SetPositionAndRotation(room.transform.TransformPoint(room.boundsCenter), room.transform.rotation);
            // A camera can be told to leave out a layer. Two of them, then: the one that people are on is the one that matters.
            foreach (string layer in new[] { "Default", "Player" })
            {
                var side = new GameObject(layer, typeof(MeshFilter), typeof(MeshRenderer)) { layer = LayerMask.NameToLayer(layer) };
                side.transform.SetParent(go.transform, false);
                side.transform.localScale = room.boundsSize + Vector3.one * Round * 2;
                side.GetComponent<MeshFilter>().sharedMesh = Resources.GetBuiltinResource<Mesh>("Cube.fbx");
                var r = side.GetComponent<MeshRenderer>();
                r.sharedMaterial = material;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                r.receiveShadows = false;
                r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
                r.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
            }
            go.SetActive(false);
            return go;
        }
    }
}
