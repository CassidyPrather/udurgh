using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Udurgh.Editor
{
    /// <summary>
    /// Puts a camera everywhere a head can go in the open world and looks every way, for three things that
    /// a picture taken from the doorway does not show: backs, which are not drawn, so that one sees through the
    /// thing; places where there is nothing at all, not even a window; and two surfaces in one place, which flicker. Results go to dist/faults/&lt;Id&gt;.json.
    /// </summary>
    public static class RoomFaults
    {
        private static readonly float[] Heads = { .22f, .6f, 1.05f, 1.4f, 1.75f };
        private static readonly Quaternion[] Ways =
        {
            Quaternion.identity, Quaternion.Euler(0, 90, 0), Quaternion.Euler(0, 180, 0), Quaternion.Euler(0, 270, 0),
            Quaternion.Euler(-90, 0, 0), Quaternion.Euler(90, 0, 0)
        };

        private class Seen { public int looks, now, most; public Vector3 worst; public Vector3 at, eye; public string who, with; public float near = 99; }

        [MenuItem("Udurgh/Look for gaps and flicker in the selected room", priority = 42)]
        private static void Selected()
        {
            var room = Selection.activeGameObject == null ? null : Selection.activeGameObject.GetComponentInParent<Room>();
            if (room == null) { Debug.LogWarning("[Udurgh] select something in a room of the world first"); return; }
            bool hub = room.name == "Commons";
            var roots = room.gameObject.scene.GetRootGameObjects().Where(g => g == room.gameObject || hub && (g.name == "Winter" || g.name == "Porches" || g.name == "Doors"));
            Vector3 at = room.transform.position;
            Debug.Log("[Udurgh] " + Look(room.name, roots, at + (hub ? new Vector3(0, 0, -9) : new Vector3(0, 0.02f, 1.4f)),
                hub ? new Bounds(at + Vector3.up * 8, new Vector3(50, 20, 50)) : new Bounds(at + new Vector3(0, 3, 7), new Vector3(34, 9, 34)), hub ? 0.6f : 0.4f, 192, 900));
        }

        public static string Look(string id, IEnumerable<GameObject> roots, Vector3 feet, Bounds within, float step = .4f, int size = 192, int most = 6000)
        {
            // Everything opaque in the room, as one mesh that knows whose each triangle is.
            var points = new List<Vector3>(); var normals = new List<Vector3>(); var ids = new List<Vector2>();
            var veil = new List<Vector3>();
            var owner = new List<int>(); var names = new List<string>(); var made = new List<string>();
            foreach (var r in roots.SelectMany(g => g.GetComponentsInChildren<MeshRenderer>()).Distinct())
            {
                if (!r.enabled || !r.gameObject.activeInHierarchy) continue;
                var filter = r.GetComponent<MeshFilter>();
                if (filter == null || filter.sharedMesh == null) continue;
                var mesh = filter.sharedMesh;
                var to = r.transform.localToWorldMatrix;
                bool mirror = to.determinant < 0;
                using var data = MeshUtility.AcquireReadOnlyMeshData(mesh);
                using var spots = new Unity.Collections.NativeArray<Vector3>(data[0].vertexCount, Unity.Collections.Allocator.TempJob);
                data[0].GetVertices(spots);
                var world = spots.ToArray();
                for (int i = 0; i < world.Length; i++) world[i] = to.MultiplyPoint3x4(world[i]);
                for (int s = 0; s < data[0].subMeshCount; s++)
                {
                    var m = r.sharedMaterials.Length == 0 ? null : r.sharedMaterials[Mathf.Min(s, r.sharedMaterials.Length - 1)];
                    if (m == null || data[0].GetSubMesh(s).topology != MeshTopology.Triangles) continue;
                    string shader = m.shader.name;
                    bool way = shader.Contains("Portal") || shader.Contains("Doorway");
                    if (!way && (m.renderQueue > 2500 || shader.Contains("Sky")))
                    {
                        // Glass or the sky: something to look at, if not to look for faults in.
                        using var panes = new Unity.Collections.NativeArray<int>(data[0].GetSubMesh(s).indexCount, Unity.Collections.Allocator.TempJob);
                        data[0].GetIndices(panes, s);
                        foreach (int k in panes) veil.Add(world[k]);
                        continue;
                    }
                    bool cut = m.renderQueue > 2400;
                    bool two = cut || way || (m.HasProperty("_Cull") && m.GetFloat("_Cull") < .5f);
                    int who = names.Count;
                    names.Add(r.name); made.Add(m.name + (cut ? " (cut out)" : ""));
                    using var corners = new Unity.Collections.NativeArray<int>(data[0].GetSubMesh(s).indexCount, Unity.Collections.Allocator.TempJob);
                    data[0].GetIndices(corners, s);
                    var c = corners.ToArray();
                    for (int k = 0; k + 2 < c.Length; k += 3)
                    {
                        Vector3 a = world[c[k]], b = world[c[k + (mirror ? 2 : 1)]], d = world[c[k + (mirror ? 1 : 2)]];
                        var n = Vector3.Cross(b - a, d - a);
                        if (n.sqrMagnitude < 1e-16f) continue;
                        n.Normalize();
                        var tag = new Vector2(owner.Count, two ? 1 : 0);
                        owner.Add(who);
                        points.Add(a); points.Add(b); points.Add(d);
                        normals.Add(n); normals.Add(n); normals.Add(n);
                        ids.Add(tag); ids.Add(tag); ids.Add(tag);
                    }
                }
            }
            var whole = new Mesh { indexFormat = IndexFormat.UInt32, hideFlags = HideFlags.HideAndDontSave };
            whole.SetVertices(points); whole.SetNormals(normals); whole.SetUVs(0, ids);
            whole.SetTriangles(Enumerable.Range(0, points.Count).ToArray(), 0);
            whole.UploadMeshData(false);
            var other = new Mesh { indexFormat = IndexFormat.UInt32, hideFlags = HideFlags.HideAndDontSave };
            other.SetVertices(veil); other.SetNormals(veil); other.SetUVs(0, veil.Select(_ => new Vector2(1, 1)).ToList());
            other.SetTriangles(Enumerable.Range(0, veil.Count).ToArray(), 0);
            other.UploadMeshData(false);

            // Where feet get to, by the colliders that people bump into; then heads, by what they would see.
            var holder = new GameObject("__faults") { hideFlags = HideFlags.HideAndDontSave, layer = 31 };
            var skin = holder.AddComponent<MeshCollider>();
            skin.sharedMesh = whole;
            bool backs = Physics.queriesHitBackfaces;
            var eyes = new List<Vector3>();
            const int solid = 1 | 1 << 11;
            try
            {
                Physics.queriesHitBackfaces = true;
                Physics.SyncTransforms();
                var been = new HashSet<Vector3Int>();
                var next = new Queue<Vector3>();
                next.Enqueue(feet);
                while (next.Count > 0 && been.Count < 60000)
                {
                    var p = next.Dequeue();
                    for (int k = 0; k < 4; k++)
                    {
                        var way = Ways[k] * Vector3.forward * step;
                        var from = p + Vector3.up * .75f;
                        if (Physics.SphereCast(from, .17f, way.normalized, out _, step, solid, QueryTriggerInteraction.Ignore)) continue;
                        if (!Physics.Raycast(from + way, Vector3.down, out var floor, 1.6f, solid, QueryTriggerInteraction.Ignore)) continue;
                        if (!within.Contains(floor.point + Vector3.up * .1f)) continue;
                        var cell = Vector3Int.RoundToInt(new Vector3(floor.point.x / step, floor.point.y / .5f, floor.point.z / step));
                        if (!been.Add(cell)) continue;
                        next.Enqueue(floor.point);
                        var chest = floor.point + Vector3.up * 1f;
                        foreach (float h in Heads)
                        {
                            var eye = floor.point + new Vector3(((cell.x * 7 + cell.z * 3) % 5 - 2) * .03f, h, ((cell.x * 5 + cell.z * 11) % 5 - 2) * .03f);
                            if (Physics.CheckSphere(eye, .07f, 1 << 31) || Physics.Linecast(chest, eye, 1 << 31)) continue;
                            eyes.Add(eye);
                        }
                    }
                }
            }
            finally
            {
                Physics.queriesHitBackfaces = backs;
                UnityEngine.Object.DestroyImmediate(holder);
            }
            int all = eyes.Count;
            if (all > most) eyes = eyes.Where((e, i) => (long)i * most / all != (long)(i + 1) * most / all).ToList();

            var paint = new Material(Shader.Find("Hidden/Udurgh/Faults")) { hideFlags = HideFlags.HideAndDontSave };
            var target = new RenderTexture(size, size, 32, RenderTextureFormat.ARGBFloat, RenderTextureReadWrite.Linear) { filterMode = FilterMode.Point };
            target.depth = 32;
            var sheet = new Texture2D(size, size, TextureFormat.RGBAFloat, false, true);
            var holes = new Dictionary<(int, Vector3Int), Seen>();
            var fights = new Dictionary<(int, int, Vector3Int), Seen>();
            var voids = new Dictionary<(int, Vector3Int), Seen>();
            float[] nears = { .05f, .0613f, .0871f };
            var shot = new Vector4[5][];
            var inside = new List<Vector3>();
            var fresh = new Dictionary<(int, Vector3Int), Seen>();
            var parts = new Dictionary<int, Seen>();
            int half = size / 2;
            try
            {
                foreach (var eye in eyes)
                {
                    fresh.Clear();
                    int backsSeen = 0;
                    for (int w = 0; w < 6; w++)
                    {
                        var view = Matrix4x4.Scale(new Vector3(1, 1, -1)) * Matrix4x4.TRS(eye, Ways[w], Vector3.one).inverse;
                        for (int n = 0; n < 5; n++)
                        {
                            if (n == 4 && shot[3].All(p => p.x > 0)) { shot[4] = shot[3]; break; }
                            using var buffer = new CommandBuffer();
                            buffer.SetRenderTarget(target);
                            buffer.ClearRenderTarget(true, true, Color.clear);
                            buffer.SetViewProjectionMatrices(view, Matrix4x4.Perspective(90, 1, n >= 3 ? .02f : nears[n], n >= 3 ? 1000 : 300));
                            buffer.SetGlobalVector("_Eye", eye);
                            buffer.SetGlobalFloat("_Honest", n >= 3 ? 0 : 1);
                            buffer.DrawMesh(n == 4 ? other : whole, Matrix4x4.identity, paint);
                            Graphics.ExecuteCommandBuffer(buffer);
                            RenderTexture.active = target;
                            sheet.ReadPixels(new Rect(0, 0, size, size), 0, 0, false);
                            shot[n] = sheet.GetPixelData<Vector4>(0).ToArray();
                        }
                        Vector4[] a = shot[0], b = shot[1], c = shot[2], d = shot[3];
                        for (int i = 0; i < a.Length; i++)
                        {
                            int x = i % size, y = i / size;
                            Vector3 Where(float far) => eye + Ways[w] * new Vector3((x + .5f - half) / half, (y + .5f - half) / half, 1).normalized * far;
                            if (d[i].x <= 0 && shot[4][i].x <= 0)
                            {
                                // Nothing there. What it is beside says where.
                                int by = new[] { x > 0 ? i - 1 : i, x < size - 1 ? i + 1 : i, y > 0 ? i - size : i, y < size - 1 ? i + size : i }.FirstOrDefault(j => d[j].x > 0);
                                if (d[by].x <= 0) continue;
                                int beside = owner[(int)d[by].x - 1];
                                var edge = Where(d[by].w);
                                var key = (beside, Vector3Int.RoundToInt(edge / .5f));
                                if (!voids.TryGetValue(key, out var s)) voids[key] = s = new Seen { who = names[beside] + " / " + made[beside], at = edge, eye = eye, near = d[by].w };
                                s.looks++;
                                continue;
                            }
                            // Unless what is drawn there is in the very same place, as where two boards meet.
                            if (d[i].x > 0 && d[i].y < .5f && d[i].z < .5f && (a[i].x <= 0 || a[i].w > d[i].w + .0025f))
                            {
                                int who = owner[(int)d[i].x - 1];
                                var at = Where(d[i].w);
                                var key = (who, Vector3Int.RoundToInt(at / .2f));
                                backsSeen++;
                                if (!fresh.TryGetValue(key, out var s)) fresh[key] = s = new Seen { who = names[who] + " / " + made[who], at = at, eye = eye, near = d[i].w };
                                s.looks++;
                            }
                            if (a[i].x > 0 && (a[i].x != b[i].x || a[i].x != c[i].x))
                            {
                                var o = a[i].x != b[i].x ? b[i] : c[i];
                                if (o.x <= 0 || Mathf.Abs(o.w - a[i].w) > .003f) continue;
                                int one = owner[(int)a[i].x - 1], two = owner[(int)o.x - 1];
                                if (one == two) continue;
                                if (one > two) (one, two) = (two, one);
                                var at = Where(a[i].w);
                                var key = (one, two, Vector3Int.RoundToInt(at / .5f));
                                if (!fights.TryGetValue(key, out var s)) fights[key] = s = new Seen { who = names[one] + " / " + made[one], with = names[two] + " / " + made[two], at = at, eye = eye };
                                s.looks++;
                                if (a[i].w < s.near && a[i].w > .5f) { s.near = a[i].w; s.at = at; s.eye = eye; }
                            }
                        }
                    }
                    // Backs all round: this eye is inside of something, which is another matter.
                    if (backsSeen > size * size) { inside.Add(eye); continue; }
                    foreach (var (key, one) in fresh.Select(f => (f.Key, f.Value)))
                    {
                        if (!holes.TryGetValue(key, out var s)) holes[key] = s = new Seen { who = one.who, at = one.at, eye = one.eye, near = one.near };
                        s.looks += one.looks;
                        if (one.looks > s.most) { s.most = one.looks; s.at = one.at; s.eye = one.eye; s.near = one.near; }
                        if (!parts.TryGetValue(key.Item1, out var p)) parts[key.Item1] = p = new Seen { who = one.who };
                        p.looks += one.looks;
                        p.now += one.looks;
                    }
                    foreach (var p in parts.Values)
                    {
                        if (p.now > p.most) { p.most = p.now; p.eye = eye; p.near = 0; }
                        p.now = 0;
                    }
                }
            }
            finally
            {
                RenderTexture.active = null;
                UnityEngine.Object.DestroyImmediate(target);
                UnityEngine.Object.DestroyImmediate(sheet);
                UnityEngine.Object.DestroyImmediate(paint);
                UnityEngine.Object.DestroyImmediate(whole);
                UnityEngine.Object.DestroyImmediate(other);
            }
            JArray V(Vector3 v) => new JArray(Math.Round(v.x, 3), Math.Round(v.y, 3), Math.Round(v.z, 3));
            JObject Say(Seen s) => new JObject { ["who"] = s.who, ["with"] = s.with, ["looks"] = s.looks, ["most"] = s.most, ["at"] = V(s.at), ["eye"] = V(s.eye), ["near"] = Math.Round(s.near, 2) };
            var told = new JObject
            {
                ["room"] = id, ["eyes"] = eyes.Count, ["of"] = all, ["triangles"] = owner.Count,
                ["inside"] = new JArray(inside.Select(V)),
                ["parts"] = new JArray(parts.Values.OrderByDescending(s => s.most).Select(Say)),
                ["holes"] = new JArray(holes.Values.OrderByDescending(s => s.looks).Select(Say)),
                ["voids"] = new JArray(voids.Values.OrderByDescending(s => s.looks).Select(Say)),
                ["fights"] = new JArray(fights.Values.OrderByDescending(s => s.looks).Select(Say))
            };
            Directory.CreateDirectory("dist/faults");
            File.WriteAllText($"dist/faults/{id}.json", told.ToString());
            return $"{id}: {eyes.Count} of {all} eyes, {owner.Count} triangles, {holes.Count} places with undrawn backs, {voids.Count} with nothing there, {fights.Count} that flicker";
        }
    }
}
