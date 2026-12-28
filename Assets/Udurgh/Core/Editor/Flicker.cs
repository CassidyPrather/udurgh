using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// Finds surfaces that fight over the same place. Every view is drawn twice with the eye moved by a hair: a proper
    /// surface stays as it was, and two in one place change hands in patches. Then a ray says whose they are. Works on
    /// the world as put together, so it also finds what two rooms or a room and the hall do to each other.
    /// </summary>
    public static class Flicker
    {
        private const int Size = 512;
        private const string Out = "dist/flicker";

        [MenuItem("Udurgh/Checks/Look for surfaces that flicker", priority = 60)]
        private static void Menu() => Debug.Log("[Udurgh] " + Look(null));

        /// <summary>only: one room's id, or nothing for all. Pictures and a list go to dist/flicker.</summary>
        public static string Look(string only)
        {
            Directory.CreateDirectory(Out);
            var said = new StringBuilder();
            var go = new GameObject("flicker") { hideFlags = HideFlags.HideAndDontSave };
            var eye = go.AddComponent<Camera>();
            eye.enabled = false;
            eye.nearClipPlane = 0.05f;
            eye.farClipPlane = 1000;
            eye.fieldOfView = 75;
            eye.aspect = 1;
            var target = new RenderTexture(Size, Size, 32);
            var read = new Texture2D(Size, Size, TextureFormat.RGB24, false);
            eye.targetTexture = target;
            try
            {
                foreach (Room room in Object.FindObjectsOfType<Room>(true).OrderBy(r => r.id))
                {
                    if (only != null && room.id != only) continue;
                    room.Air();
                    var found = new Dictionary<string, (int size, Vector3 at, string shot)>();
                    var solid = Solid(room);
                    int views = 0;
                    foreach (var (at, way) in Views(room))
                    {
                        views++;
                        go.transform.SetPositionAndRotation(at, Quaternion.LookRotation(way));
                        Color32[] a = Shot(eye, read);
                        go.transform.position = at + go.transform.right * 0.0004f + go.transform.up * 0.0003f;
                        Color32[] b = Shot(eye, read);
                        go.transform.position = at;
                        foreach (var (size, pixel) in Patches(a, b))
                        {
                            Ray ray = eye.ViewportPointToRay(new Vector3((pixel.x + 0.5f) / Size, (pixel.y + 0.5f) / Size));
                            string who = Whose(ray, solid, out Vector3 where);
                            if (who == null || (found.TryGetValue(who, out var old) && old.size >= size)) continue;
                            string shot = $"{Out}/{room.id}_{found.Count}.png";
                            if (found.ContainsKey(who)) shot = found[who].shot;
                            Save(a, b, shot);
                            found[who] = (size, room.transform.InverseTransformPoint(where), shot);
                        }
                    }
                    said.AppendLine($"{room.id}: {views} views, {found.Count} places");
                    foreach (var f in found.OrderByDescending(f => f.Value.size).Take(25))
                        said.AppendLine($"  {f.Value.size,6} px  {f.Key}  at {f.Value.at:F2}  {Path.GetFileName(f.Value.shot)}");
                }
            }
            finally
            {
                eye.targetTexture = null;
                Object.DestroyImmediate(go);
                Object.DestroyImmediate(read);
                target.Release();
            }
            File.WriteAllText(Out + "/" + (only ?? "all") + ".txt", said.ToString());
            return said.ToString();
        }

        // Eyes at standing height over whatever can be stood on, on a grid, and one before every doorway.
        private static IEnumerable<(Vector3, Vector3)> Views(Room room)
        {
            var eyes = new List<Vector3>();
            foreach (Doorway door in room.GetComponentsInChildren<Doorway>(true)) eyes.Add(door.transform.position - door.transform.forward * 2.5f + Vector3.up * 1.6f);
            if (room.id == "Commons")
                foreach (Doorway door in Object.FindObjectsOfType<Doorway>(true).Where(d => d.transform.parent != null && d.transform.parent.name == "Doors"))
                    eyes.Add(door.transform.position - door.transform.forward * 2.5f + Vector3.up * 1.6f);
            var floors = room.GetComponentsInChildren<Collider>(true).Where(c => !c.isTrigger && c.enabled && c.gameObject.activeInHierarchy && c.gameObject.layer != 17).ToArray();
            if (floors.Length > 0)
            {
                Bounds all = floors[0].bounds;
                foreach (Collider c in floors) all.Encapsulate(c.bounds);
                float step = Mathf.Max(2.5f, Mathf.Sqrt(all.size.x * all.size.z / 24));
                Physics.SyncTransforms();
                for (float x = all.min.x + step / 2; x < all.max.x; x += step)
                    for (float z = all.min.z + step / 2; z < all.max.z; z += step)
                    {
                        // Down through one floor after another. RaycastAll gives a whole building one hit.
                        var from = new Vector3(x, all.max.y + 1, z);
                        for (int i = 0; i < 12 && Physics.Raycast(from, Vector3.down, out RaycastHit hit, all.size.y + 2, ~0, QueryTriggerInteraction.Ignore); i++)
                        {
                            from = hit.point + Vector3.down * 0.05f;
                            Vector3 head = hit.point + Vector3.up * 1.6f;
                            if (hit.normal.y > 0.7f && hit.transform.IsChildOf(room.transform) && !Physics.CheckSphere(head, 0.15f, ~0, QueryTriggerInteraction.Ignore)) eyes.Add(head);
                        }
                    }
            }
            int each = Mathf.Max(1, Mathf.CeilToInt(eyes.Count / 70f));
            foreach (Vector3 at in eyes.Where((_, i) => i < 20 || i % each == 0))
                for (int i = 0; i < 6; i++)
                {
                    yield return (at, Quaternion.Euler(12, i * 60, 0) * Vector3.forward);
                    if (i % 2 == 0) yield return (at, Quaternion.Euler(-48, i * 60 + 20, 0) * Vector3.forward);
                }
        }

        private static Color32[] Shot(Camera eye, Texture2D read)
        {
            eye.Render();
            RenderTexture.active = eye.targetTexture;
            read.ReadPixels(new Rect(0, 0, Size, Size), 0, 0);
            RenderTexture.active = null;
            return read.GetPixels32();
        }

        // Edges change by single pixels. What fights changes by the patch.
        private static IEnumerable<(int, Vector2Int)> Patches(Color32[] a, Color32[] b)
        {
            const int Cell = 16;
            var flips = new int[Size / Cell * (Size / Cell)];
            for (int i = 0; i < a.Length; i++)
                if (Mathf.Abs(a[i].r - b[i].r) + Mathf.Abs(a[i].g - b[i].g) + Mathf.Abs(a[i].b - b[i].b) > 18)
                    flips[i / Size / Cell * (Size / Cell) + i % Size / Cell]++;
            for (int c = 0; c < flips.Length; c++)
            {
                if (flips[c] < 26) continue;
                int x0 = c % (Size / Cell) * Cell, y0 = c / (Size / Cell) * Cell, most = -1, dense = 0;
                var best = new Vector2Int(x0 + Cell / 2, y0 + Cell / 2);
                for (int y = Mathf.Max(1, y0); y < Mathf.Min(Size - 1, y0 + Cell); y++)
                    for (int x = Mathf.Max(1, x0); x < Mathf.Min(Size - 1, x0 + Cell); x++)
                    {
                        int n = 0;
                        for (int k = 0; k < 9; k++)
                        {
                            int i = (y + k / 3 - 1) * Size + x + k % 3 - 1;
                            if (Mathf.Abs(a[i].r - b[i].r) + Mathf.Abs(a[i].g - b[i].g) + Mathf.Abs(a[i].b - b[i].b) > 18) n++;
                        }
                        if (n >= 5) dense++;
                        if (n <= most) continue;
                        most = n;
                        best = new Vector2Int(x, y);
                    }
                if (dense >= 9) yield return (flips[c], best);
            }
        }

        private static List<(Renderer, Mesh)> Solid(Room room)
        {
            var all = Object.FindObjectsOfType<MeshRenderer>().Where(r => r.enabled && r.GetComponent<MeshFilter>()?.sharedMesh != null);
            if (room.id != "Commons") all = all.Where(r => r.transform.IsChildOf(room.transform));
            else all = all.Where(r => r.GetComponentInParent<Room>() == null || r.GetComponentInParent<Room>() == room);
            return all.Select(r => ((Renderer)r, r.GetComponent<MeshFilter>().sharedMesh)).ToList();
        }

        private static string Whose(Ray ray, List<(Renderer, Mesh)> solid, out Vector3 where)
        {
            var hits = new List<(float away, string who)>();
            foreach (var (r, mesh) in solid)
            {
                if (!r.bounds.IntersectRay(ray)) continue;
                Matrix4x4 to = r.transform.worldToLocalMatrix;
                Vector3 o = to.MultiplyPoint3x4(ray.origin), d = to.MultiplyVector(ray.direction);
                Vector3[] v = mesh.vertices;
                for (int s = 0; s < mesh.subMeshCount; s++)
                {
                    int[] t = mesh.GetTriangles(s);
                    Material m = s < r.sharedMaterials.Length ? r.sharedMaterials[s] : null;
                    bool both = m != null && m.HasProperty("_Cull") && m.GetFloat("_Cull") < 1;
                    for (int i = 0; i < t.Length; i += 3)
                    {
                        Vector3 e1 = v[t[i + 1]] - v[t[i]], e2 = v[t[i + 2]] - v[t[i]], p = Vector3.Cross(d, e2);
                        float det = Vector3.Dot(e1, p);
                        if (both ? Mathf.Abs(det) < 1e-12f : det < 1e-12f) continue;
                        Vector3 q = o - v[t[i]];
                        float u = Vector3.Dot(q, p) / det;
                        if (u < 0 || u > 1) continue;
                        Vector3 k = Vector3.Cross(q, e1);
                        float w = Vector3.Dot(d, k) / det;
                        if (w < 0 || u + w > 1) continue;
                        float away = Vector3.Dot(e2, k) / det;
                        if (away > 0) hits.Add((away, r.name + ":" + (m == null ? "?" : m.name)));
                    }
                }
            }
            where = Vector3.zero;
            hits.Sort((x, y) => x.away.CompareTo(y.away));
            if (hits.Count < 2 || hits[1].away - hits[0].away > 0.0012f + hits[0].away * 0.0002f) return null;
            where = ray.GetPoint(hits[0].away);
            return string.Join(" | ", hits.Take(2).Select(h => h.who).OrderBy(n => n));
        }

        private static void Save(Color32[] a, Color32[] b, string file)
        {
            var mark = new Color32[a.Length];
            for (int i = 0; i < a.Length; i++)
                mark[i] = Mathf.Abs(a[i].r - b[i].r) + Mathf.Abs(a[i].g - b[i].g) + Mathf.Abs(a[i].b - b[i].b) > 18 ? new Color32(255, 0, 255, 255) : a[i];
            var picture = new Texture2D(Size, Size, TextureFormat.RGB24, false);
            picture.SetPixels32(mark);
            picture.Apply();
            File.WriteAllBytes(file, picture.EncodeToPNG());
            Object.DestroyImmediate(picture);
        }
    }
}
