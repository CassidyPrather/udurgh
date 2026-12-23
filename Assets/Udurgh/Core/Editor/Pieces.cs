using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// Furniture that a room's script makes in better detail stands where a brought-in building already
    /// had some. Building/ours.json has boxes around each such place, by the name of the mesh:
    /// [min x, y, z, max x, y, z]. Any loose piece wholly inside a box goes.
    /// </summary>
    public static class Pieces
    {
        /// <param name="corners">Three to a triangle, in the room's metres.</param>
        /// <returns>For each triangle, whether it goes.</returns>
        public static bool[] Replaced(string folder, string name, IList<Vector3> corners)
        {
            var gone = new bool[corners.Count / 3];
            string file = folder + "/ours.json";
            var boxes = File.Exists(file) ? JObject.Parse(File.ReadAllText(file))[name]?.Select(b => b.Select(v => (float)v).ToArray()).ToArray() : null;
            if (boxes == null) return gone;

            var leader = new Dictionary<Vector3Int, Vector3Int>();
            Vector3Int Find(Vector3Int a)
            {
                if (!leader.TryGetValue(a, out Vector3Int b)) return leader[a] = a;
                while (b != leader[b]) b = leader[b] = leader[leader[b]];
                return leader[a] = b;
            }
            Vector3Int Key(int i) => Vector3Int.RoundToInt(corners[i] * 1000);
            for (int i = 0; i < corners.Count; i += 3)
            {
                leader[Find(Key(i + 1))] = Find(Key(i));
                leader[Find(Key(i + 2))] = Find(Key(i));
            }
            var sizes = new Dictionary<Vector3Int, Bounds>();
            for (int i = 0; i < corners.Count; i++)
            {
                Vector3Int piece = Find(Key(i));
                if (!sizes.TryGetValue(piece, out Bounds size)) size = new Bounds(corners[i], Vector3.zero);
                size.Encapsulate(corners[i]);
                sizes[piece] = size;
            }
            var inside = new HashSet<Vector3Int>(sizes.Where(s => boxes.Any(b => Within(s.Value.min, s.Value.max, b))).Select(s => s.Key));
            for (int i = 0; i < gone.Length; i++) gone[i] = inside.Contains(Find(Key(i * 3)));
            Debug.Log($"[Udurgh] {name}: {inside.Count} of {sizes.Count} pieces replaced with our own");
            return gone;
        }

        /// <summary>
        /// Writes a mesh over the last one of that name. It has to be loaded again: copied over in place, what
        /// is on the graphics card stays the old one, and so does what the lightmapper sees.
        /// </summary>
        public static Mesh Save(Mesh mesh, string path)
        {
            var old = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (old == null)
            {
                AssetDatabase.CreateAsset(mesh, path);
                return mesh;
            }
            EditorUtility.CopySerialized(mesh, old);
            EditorUtility.SetDirty(old);
            AssetDatabase.SaveAssetIfDirty(old);
            Resources.UnloadAsset(old);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
            return AssetDatabase.LoadAssetAtPath<Mesh>(path);
        }

        private static bool Within(Vector3 min, Vector3 max, float[] b) =>
            min.x >= b[0] && min.y >= b[1] && min.z >= b[2] && max.x <= b[3] && max.y <= b[4] && max.z <= b[5];
    }
}
