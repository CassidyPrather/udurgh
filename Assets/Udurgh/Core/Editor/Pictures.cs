using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// Hangs whatever is in Assets/Udurgh/Pictures on the walls that a room set aside for it: r.spot("pictures", …).
    /// A room's own are in the folder with its name; the rest go in the commons.
    /// Each is framed at its own shape and they are spaced to fill the wall. Git ignores the folder, so a picture is
    /// in the world and not in the repository.
    /// </summary>
    public static class Pictures
    {
        public const string Folder = "Assets/Udurgh/Pictures";
        private const float Gap = 0.20f, Mount = 0.022f, Tallest = 1.25f;
        // Across the frame from the edge of the picture, and out from the wall.
        private static readonly Vector2[] Moulding = { new Vector2(0, 0.012f), new Vector2(0, 0.020f), new Vector2(0.008f, 0.026f), new Vector2(0.030f, 0.030f), new Vector2(0.040f, 0.024f), new Vector2(0.042f, 0) };

        public static void Hang(IEnumerable<Transform> walls)
        {
            foreach (var room in walls.GroupBy(w => w.GetComponentInParent<Room>(true)))
            {
                string own = room.Key == null ? "Commons" : room.Key.name;
                Hang(room, own == "Commons" ? Folder : Folder + "/" + own, own);
            }
        }

        private static void Hang(IEnumerable<Transform> walls, string folder, string where)
        {
            var on = walls.OrderBy(w => w.name, System.StringComparer.Ordinal).ToArray();
            string[] files = !Directory.Exists(folder) ? new string[0] : Directory.GetFiles(folder)
                .Where(f => new[] { ".jpg", ".jpeg", ".png", ".tga", ".psd", ".tif", ".tiff" }.Contains(Path.GetExtension(f).ToLowerInvariant()))
                .Select(f => f.Replace('\\', '/')).OrderBy(f => f, System.StringComparer.OrdinalIgnoreCase).ToArray();
            if (files.Length == 0 || on.Length == 0) return;
            // One wall until it is full, then the next, and evenly over as many as that takes.
            int used = Mathf.Clamp(Mathf.CeilToInt(files.Length / 8f), 1, on.Length), next = 0;
            for (int w = 0; w < used; w++)
            {
                int many = (files.Length - next + used - w - 1) / (used - w);
                Fill(on[w], files.Skip(next).Take(many).ToArray());
                next += many;
            }
            Debug.Log($"[Udurgh] {where}: {files.Length} pictures on {used} walls");
        }

        private static void Fill(Transform wall, string[] files)
        {
            // The size of the wall is the scale of the spot.
            Vector2 room = wall.localScale;
            wall.localScale = Vector3.one;
            float[] shapes = files.Select(Shape).ToArray();
            List<(int from, int to, float high)> best = null;
            float most = 0;
            for (int rows = 1; rows <= Mathf.Min(5, files.Length); rows++)
            {
                var tried = Rows(shapes, rows, room);
                float area = tried.Sum(r => r.high * r.high * shapes.Skip(r.from).Take(r.to - r.from).Sum());
                if (area > most) (best, most) = (tried, area);
            }
            float y = (best.Sum(r => r.high) + Gap * (best.Count - 1)) / 2;
            foreach (var (from, to, high) in best)
            {
                // From the left, as one looks at it, which is from the wall's right.
                float x = (shapes.Skip(from).Take(to - from).Sum() * high + Gap * (to - from - 1)) / 2;
                for (int i = from; i < to; i++)
                {
                    float wide = shapes[i] * high;
                    One(wall, files[i], new Vector2(x - wide / 2, y - high / 2), new Vector2(wide, high));
                    x -= wide + Gap;
                }
                y -= high + Gap;
            }
        }

        private static List<(int from, int to, float high)> Rows(float[] shapes, int rows, Vector2 room)
        {
            var made = new List<(int from, int to, float high)>();
            float all = shapes.Sum(), before = 0;
            int at = 0;
            for (int r = 0; r < rows; r++)
            {
                int end = at + 1;
                float sum = shapes[at];
                while (end < shapes.Length - (rows - r - 1) && (r == rows - 1 || before + sum + shapes[end] / 2 < all * (r + 1) / rows)) sum += shapes[end++];
                made.Add((at, end, Mathf.Min(Tallest, (room.x - Gap * (end - at - 1)) / sum)));
                before += sum;
                at = end;
            }
            float shrink = Mathf.Min(1, (room.y - Gap * (rows - 1)) / made.Sum(r => r.high));
            return made.Select(r => (r.from, r.to, r.high * shrink)).ToList();
        }

        private static void One(Transform wall, string file, Vector2 at, Vector2 size)
        {
            var points = new List<Vector3>();
            var normals = new List<Vector3>();
            var uvs = new List<Vector2>();
            var parts = new[] { new List<int>(), new List<int>(), new List<int>() };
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
            Vector2 half = size / 2;
            Vector3 P(float x, float y, float z) => new Vector3(x, y, z);
            var corners = new[] { new Vector2(0, 0), new Vector2(0, 1), new Vector2(1, 1), new Vector2(1, 0) };
            Quad(0, P(half.x, -half.y, 0.0125f), P(half.x, half.y, 0.0125f), P(-half.x, half.y, 0.0125f), P(-half.x, -half.y, 0.0125f), corners);
            float rim = Mount;
            Vector2 mount = half + Vector2.one * rim;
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
            // Not what the file is called: the finished scene is published with its light, and the pictures are not.
            var mesh = new Mesh { name = "picture " + (wall.childCount + 1), subMeshCount = 3 };
            mesh.SetVertices(points);
            mesh.SetNormals(normals);
            mesh.SetUVs(0, uvs);
            for (int k = 0; k < 3; k++) mesh.SetTriangles(parts[k], k);
            mesh.RecalculateTangents();
            // How far each picture is worth fetching in full depends on this.
            mesh.RecalculateUVDistributionMetrics();
            var go = new GameObject(mesh.name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(wall, false);
            go.transform.localPosition = at;
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            var print = new Material(AssetDatabase.LoadAssetAtPath<Material>("Assets/Udurgh/Rooms/Commons/Generated/Materials/group_art.mat")) { name = mesh.name, mainTexture = AssetDatabase.LoadAssetAtPath<Texture2D>(file) };
            Material Shared(string name) => AssetDatabase.LoadAssetAtPath<Material>("Assets/Udurgh/Shared/Materials/" + name + ".mat");
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterials = new[] { print, Shared("ivory"), Shared("brass_dull") };
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        private static float Shape(string file)
        {
            ((TextureImporter)AssetImporter.GetAtPath(file)).GetSourceTextureWidthAndHeight(out int wide, out int high);
            return Mathf.Clamp((float)wide / high, 0.3f, 4);
        }
    }
}
