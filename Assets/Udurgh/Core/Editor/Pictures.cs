using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using VRC.SDKBase;

namespace Udurgh.Editor
{
    /// <summary>
    /// Makes the places that a room sets aside for pictures, with r.spot("art", …), and tells Gallery about them. What hangs
    /// there is on the server and is fetched while the world runs (server/art.py), so that no picture is in the repository or
    /// in the download, and that another can be hung without an upload. dist/art-places.json is for scripts/art.py places.
    /// </summary>
    public static class Pictures
    {
        private const float Mount = 0.022f;
        // A page is fetched in one go, and more than this many pictures in one are a wait.
        private const int Most = 6;
        // Across the frame from the edge of the picture, and out from the wall.
        private static readonly Vector2[] Moulding = { new Vector2(0, 0.012f), new Vector2(0, 0.020f), new Vector2(0.008f, 0.026f), new Vector2(0.030f, 0.030f), new Vector2(0.040f, 0.024f), new Vector2(0.042f, 0) };

        private class Place
        {
            public string Name, Page, Title, Author;
            public int Room;
            public Vector2 Size;
            public bool Framed;
            public Transform At;
        }

        public static void Hang(RoomDirector director, JObject settings)
        {
            string address = ((string)settings["board"] ?? "").TrimEnd('?');
            var places = new List<Place>();
            for (int n = 0; n < director.rooms.Length; n++)
            {
                Room room = director.rooms[n];
                string rig = RoomTools.Rooms + room.id + "/Generated/" + room.id + ".rig.json";
                if (!File.Exists(rig)) continue;
                var spots = room.GetComponentsInChildren<Transform>(true);
                foreach (JObject o in (JObject.Parse(File.ReadAllText(rig))["spots"] ?? new JArray()).OfType<JObject>().Where(o => (string)o["kind"] == "art"))
                {
                    string name = (string)o["name"];
                    Transform at = spots.FirstOrDefault(t => t.name == "art " + name);
                    if (at == null)
                    {
                        Debug.LogWarning($"[Udurgh] {room.id}: build it again, it has no place for pictures called {name}");
                        continue;
                    }
                    Match wall = Regex.Match(name, @"^wall (\d+)");
                    places.Add(new Place
                    {
                        Name = room.id + "/" + name,
                        Page = room.id.ToLowerInvariant() + (wall.Success ? "-w" + wall.Groups[1].Value : ""),
                        Room = n,
                        Size = new Vector2((float)o["size"][0], (float)o["size"][1]),
                        Framed = (bool?)o["framed"] ?? true,
                        Title = (string)o["title"] ?? "",
                        Author = (string)o["by"] ?? "",
                        At = at,
                    });
                }
            }
            foreach (var full in places.GroupBy(p => p.Page).Where(g => g.Count() > Most).ToArray())
            {
                int i = 0;
                foreach (Place place in full) place.Page += "-" + (1 + i++ / Most);
            }
            Directory.CreateDirectory("dist");
            File.WriteAllText("dist/art-places.json", new JObject(places.Select(p => new JProperty(p.Name, new JObject
            {
                ["page"] = p.Page, ["wide"] = System.Math.Round(p.Size.x, 3), ["high"] = System.Math.Round(p.Size.y, 3),
            }))).ToString());
            if (places.Count == 0 || address == "") return;

            var pages = places.GroupBy(p => p.Page).ToArray();
            Place[] all = pages.SelectMany(p => p).ToArray();
            var card = Card(out Text title, out Text author);
            Udon.Add<Gallery>(new GameObject("Gallery"), g =>
            {
                g.director = director;
                g.index = new VRCUrl(address + "art/index.txt");
                g.names = pages.Select(p => p.Key).ToArray();
                g.pages = pages.Select(p => new VRCUrl($"{address}art/{p.Key}.{(Phones.Here ? "quest" : "pc")}.txt")).ToArray();
                g.rooms = pages.Select(p => p.First().Room).ToArray();
                g.middles = pages.Select(p => p.Aggregate(Vector3.zero, (sum, one) => sum + one.At.position) / p.Count()).ToArray();
                g.firsts = pages.Select(p => System.Array.IndexOf(all, p.First())).ToArray();
                g.places = all.Select(p => p.Name).ToArray();
                g.prints = all.Select(p => One(p.At, p.Size, p.Framed)).ToArray();
                g.sizes = all.Select(p => p.Size).ToArray();
                g.framed = all.Select(p => p.Framed).ToArray();
                g.titles = all.Select(p => p.Title).ToArray();
                g.authors = all.Select(p => p.Author).ToArray();
                g.card = card;
                g.title = title;
                g.author = author;
            });
            Debug.Log($"[Udurgh] {all.Length} places for pictures on {pages.Length} pages");
        }

        /// <summary>What is held up beside a picture that somebody has a hand on, such as museums have.</summary>
        private static Transform Card(out Text title, out Text author)
        {
            var root = new GameObject("Card").transform;
            RectTransform canvas = Boards.Canvas(root, "words", Vector3.zero, new Vector2(0.34f, 0.10f), false);
            var paper = new GameObject("paper", typeof(RectTransform)).AddComponent<Image>();
            paper.transform.SetParent(canvas, false);
            paper.rectTransform.anchorMin = Vector2.zero;
            paper.rectTransform.anchorMax = Vector2.one;
            paper.rectTransform.offsetMin = paper.rectTransform.offsetMax = Vector2.zero;
            paper.raycastTarget = false;
            ColorUtility.TryParseHtmlString("#1b2027", out Color dark);
            // Nothing lights it, and a white one would be a lamp in a dark room.
            paper.color = dark;
            Text Line(string name, float height, string colour, float low, float high)
            {
                Text line = Boards.Say(canvas, name, height, TextAnchor.MiddleCenter, colour);
                var rect = (RectTransform)line.transform;
                rect.anchorMin = new Vector2(0, low);
                rect.anchorMax = new Vector2(1, high);
                rect.offsetMin = new Vector2(12, 0);
                rect.offsetMax = new Vector2(-12, 0);
                line.horizontalOverflow = HorizontalWrapMode.Wrap;
                line.verticalOverflow = VerticalWrapMode.Truncate;
                line.resizeTextForBestFit = true;
                line.resizeTextMinSize = 10;
                line.resizeTextMaxSize = line.fontSize;
                return line;
            }
            title = Line("title", 0.030f, "#efe6d2", 0.40f, 0.96f);
            author = Line("author", 0.021f, "#b9a988", 0.06f, 0.42f);
            root.gameObject.SetActive(false);
            return root;
        }

        private static MeshRenderer One(Transform wall, Vector2 size, bool framed)
        {
            var points = new List<Vector3>();
            var normals = new List<Vector3>();
            var uvs = new List<Vector2>();
            var parts = framed ? new[] { new List<int>(), new List<int>(), new List<int>() } : new[] { new List<int>() };
            void Quad(int part, Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector2[] uv)
            {
                int n = points.Count;
                Vector3 face = Vector3.Cross(b - a, c - a).normalized;
                points.AddRange(new[] { a, b, c, d });
                for (int k = 0; k < 4; k++) normals.Add(face);
                uvs.AddRange(uv);
                parts[part].AddRange(new[] { n, n + 1, n + 2, n, n + 2, n + 3 });
            }
            // Facing out of the wall, +z, so its left is +x.
            // The room's own picture is right behind it if the frame is the room's.
            float front = framed ? 0.0125f : 0.002f;
            Vector2 half = size / 2;
            Vector3 P(float x, float y, float z) => new Vector3(x, y, z);
            var corners = new[] { new Vector2(0, 0), new Vector2(0, 1), new Vector2(1, 1), new Vector2(1, 0) };
            Quad(0, P(half.x, -half.y, front), P(half.x, half.y, front), P(-half.x, half.y, front), P(-half.x, -half.y, front), corners);
            if (framed)
            {
                Vector2 mount = half + Vector2.one * Mount;
                Quad(1, P(mount.x, -mount.y, 0.0095f), P(mount.x, mount.y, 0.0095f), P(-mount.x, mount.y, 0.0095f), P(-mount.x, -mount.y, 0.0095f), corners);
                for (int side = 0; side < 4; side++)
                {
                    Quaternion round = Quaternion.Euler(0, 0, 90 * side);
                    Vector2 edge = side % 2 == 0 ? mount : new Vector2(mount.y, mount.x);
                    for (int k = 0; k + 1 < Moulding.Length; k++)
                    {
                        Vector2 p = Moulding[k], q = Moulding[k + 1];
                        Quad(2, round * P(edge.x + p.x, edge.y + p.x, p.y), round * P(edge.x + q.x, edge.y + q.x, q.y), round * P(-edge.x - q.x, edge.y + q.x, q.y), round * P(-edge.x - p.x, edge.y + p.x, p.y),
                            new[] { new Vector2(edge.x * 2, p.x), new Vector2(edge.x * 2, q.x), new Vector2(0, q.x), new Vector2(0, p.x) });
                    }
                }
            }
            var mesh = new Mesh { name = "print", subMeshCount = parts.Length };
            mesh.SetVertices(points);
            mesh.SetNormals(normals);
            mesh.SetUVs(0, uvs);
            for (int k = 0; k < parts.Length; k++) mesh.SetTriangles(parts[k], k);
            mesh.RecalculateTangents();
            var go = new GameObject("print", typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(wall, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            Material Shared(string name) => AssetDatabase.LoadAssetAtPath<Material>("Assets/Udurgh/Shared/Materials/" + name + ".mat");
            // Its own picture is never seen: Gallery puts another in its place before it shows this.
            var print = AssetDatabase.LoadAssetAtPath<Material>("Assets/Udurgh/Rooms/Commons/Generated/Materials/group_art.mat");
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterials = framed ? new[] { print, Shared("ivory"), Shared("brass_dull") } : new[] { print };
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            go.SetActive(false);
            return r;
        }

        /// <summary>
        /// Puts the secret part of the pictures' address in, on the way into the world that is uploaded and not in the scene, since
        /// that is published with its light. Among the pictures are photographs of people. scripts/art.py key fetches it.
        /// </summary>
        public class Key : IProcessSceneWithReport
        {
            public int callbackOrder => -3000;

            public void OnProcessScene(Scene scene, BuildReport report)
            {
                var gallery = scene.GetRootGameObjects().SelectMany(r => r.GetComponentsInChildren<Gallery>(true)).FirstOrDefault();
                if (gallery == null) return;
                const string path = "UserSettings/art.key";
                string key = File.Exists(path) ? File.ReadAllText(path).Trim() : "";
                if (!Regex.IsMatch(key, "^[0-9a-f]{8,64}$"))
                {
                    Debug.LogWarning("[Udurgh] no pictures will hang in this one: UserSettings/art.key is missing; see scripts/art.py key");
                    return;
                }
                string kind = Phones.Here ? ".quest.txt" : ".pc.txt";
                gallery.pages = gallery.pages.Select(p => new VRCUrl(Regex.Replace(p.Get(), @"/art/([^/]+)\.(pc|quest)\.txt$", m => $"/art/{key}/{m.Groups[1].Value}{kind}"))).ToArray();
                gallery.index = new VRCUrl(Regex.Replace(gallery.index.Get(), @"/art/index\.txt$", $"/art/{key}/index.txt"));
                Udon.Apply(gallery);
            }
        }
    }
}
