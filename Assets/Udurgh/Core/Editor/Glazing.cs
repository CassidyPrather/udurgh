using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// The galleries' windows. Pixel's building has each run of them as one sheet of glass, which can neither be opened nor
    /// broken. The commons' rig says under "panes" where every pane is and which sash it is in; this puts glass there, and
    /// takes the sheets away.
    /// </summary>
    public static class Glazing
    {
        public static Panes Hang(Room commons, List<GameObject> also)
        {
            var rig = JObject.Parse(File.ReadAllText(RoomTools.Rooms + "Commons/Generated/Commons.rig.json"));
            if (!(rig["panes"] is JArray list) || list.Count == 0) return null;
            var parts = commons.GetComponentsInChildren<Transform>(true);
            Transform Part(string name) => parts.FirstOrDefault(t => t.name == name) ?? throw new System.Exception("the commons has no part called " + name);
            Transform crack = Part("pane_crack"), jag = Part("pane_jag");
            var material = AssetDatabase.LoadAssetAtPath<Material>("Assets/Udurgh/Shared/Materials/glass_gallery.mat");
            Mesh sheet = Sheet();

            var root = new GameObject("Panes");
            var seen = new GameObject("Panes seen");
            also.Add(seen);
            var at = new List<Transform>();
            var size = new List<Vector2>();
            var glass = new List<GameObject>();
            var cracked = new List<GameObject>();
            var broken = new List<GameObject>();
            var stops = new List<Collider>();
            foreach (JObject o in list.OfType<JObject>())
            {
                Vector3 middle = RoomRig.V(o["at"], Vector3.zero);
                var wide = new Vector2((float)o["size"][0], (float)o["size"][1]);
                Quaternion facing = Quaternion.Euler(0, (float)o["yaw"], 0);
                string on = (string)o["on"];
                Transform sash = string.IsNullOrEmpty(on) ? null : Part(on);
                var pane = new GameObject("pane " + at.Count);
                pane.transform.SetPositionAndRotation(middle, facing);
                pane.transform.SetParent(sash != null ? sash : root.transform, true);
                var stop = pane.AddComponent<BoxCollider>();
                stop.size = new Vector3(wide.x, wide.y, 0.02f);
                // What is seen of one that does not open sleeps with the commons.
                Transform under = pane.transform;
                if (sash == null)
                {
                    under = new GameObject(pane.name).transform;
                    under.SetPositionAndRotation(middle, facing);
                    under.SetParent(seen.transform, true);
                }
                GameObject Show(string name, Mesh mesh, Material[] wears, bool shown)
                {
                    var go = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
                    go.transform.SetParent(under, false);
                    go.transform.localScale = new Vector3(wide.x, wide.y, 1);
                    go.GetComponent<MeshFilter>().sharedMesh = mesh;
                    var r = go.GetComponent<MeshRenderer>();
                    r.sharedMaterials = wears;
                    r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    r.receiveShadows = false;
                    r.receiveGI = ReceiveGI.LightProbes;
                    // The shader asks the light volumes. With a probe each, a hundred equal panes are a hundred draws instead of ten.
                    r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
                    go.SetActive(shown);
                    return go;
                }
                at.Add(pane.transform);
                size.Add(wide);
                stops.Add(stop);
                glass.Add(Show("glass", sheet, new[] { material }, true));
                cracked.Add(Show("cracked", crack.GetComponent<MeshFilter>().sharedMesh, crack.GetComponent<MeshRenderer>().sharedMaterials, false));
                broken.Add(Show("broken", jag.GetComponent<MeshFilter>().sharedMesh, jag.GetComponent<MeshRenderer>().sharedMaterials, false));
            }
            // The building's dome and drum lie in the plane of the roof's own edge and flicker against it. A finger's width out.
            foreach (Renderer round in parts.Where(t => t.name.StartsWith("Glazing_Dome") || t.name.StartsWith("Glazing_Drum")).Select(t => t.GetComponent<Renderer>()).Where(r => r != null))
            {
                Bounds b = round.bounds;
                var foot = new Vector3(b.center.x, b.min.y, b.center.z);
                float by = 1 + 0.03f / b.extents.x;
                round.transform.position = foot + (round.transform.position - foot) * by;
                round.transform.localScale *= by;
            }
            crack.gameObject.SetActive(false);
            jag.gameObject.SetActive(false);
            foreach (Transform old in parts.Where(t => t != null && t.name.EndsWith(" glass") && (t.name.StartsWith("first ") || t.name.StartsWith("second "))))
                old.gameObject.SetActive(false);

            var voiceAt = new GameObject("voice");
            voiceAt.transform.SetParent(root.transform, false);
            var voice = RoomRig.Voice(voiceAt, 1, 26, 2);
            var shards = RoomRig.Burst(root.transform, "shards", null);
            var main = shards.main;
            main.maxParticles = 200;
            var panes = Udon.Add<Panes>(root, p =>
            {
                p.at = at.ToArray();
                p.size = size.ToArray();
                p.glass = glass.ToArray();
                p.cracked = cracked.ToArray();
                p.broken = broken.ToArray();
                p.stops = stops.ToArray();
                p.shards = shards;
                p.voice = voice;
                p.crackSound = RoomRig.Clip("glass_2");
                p.breakSounds = new[] { RoomRig.Clip("pane_smash"), RoomRig.Clip("glass_smash") };
            });
            var ears = Enumerable.Range(0, 4).Select(i =>
            {
                var ear = new GameObject("ear " + i);
                ear.transform.SetParent(root.transform, false);
                ear.transform.localPosition = Vector3.down * 20;
                return RoomRig.Hear(ear, new Vector3(2.5f, 2.3f, 0.14f), new[] { "tink_0", "tink_1", "tink_2" }, 0.25f, panes, "_Struck" + i);
            }).ToArray();
            Udon.Add<Panes>(root, p => p.ears = ears);
            return panes;
        }

        /// <summary>A metre square, and seen from either side.</summary>
        private static Mesh Sheet()
        {
            const string path = "Assets/Udurgh/Shared/Meshes/sheet.asset";
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (mesh != null) return mesh;
            var corners = new[] { new Vector3(-0.5f, -0.5f), new Vector3(0.5f, -0.5f), new Vector3(0.5f, 0.5f), new Vector3(-0.5f, 0.5f) };
            mesh = new Mesh
            {
                name = "sheet",
                vertices = corners.Concat(corners).ToArray(),
                normals = Enumerable.Repeat(Vector3.back, 4).Concat(Enumerable.Repeat(Vector3.forward, 4)).ToArray(),
                uv = corners.Concat(corners).Select(c => new Vector2(c.x + 0.5f, c.y + 0.5f)).ToArray(),
                triangles = new[] { 0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7 },
            };
            mesh.RecalculateBounds();
            Directory.CreateDirectory("Assets/Udurgh/Shared/Meshes");
            AssetDatabase.CreateAsset(mesh, path);
            return mesh;
        }
    }
}
