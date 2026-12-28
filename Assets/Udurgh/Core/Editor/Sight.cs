using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// Where eyes can get to, worked out from what is solid: from every place where people arrive or sit, over whatever a
    /// step or a jump takes them to. It says how near a thing can be seen from.
    /// </summary>
    public class Sight
    {
        // How large a cell of floor is, how high a jump takes somebody, and how wide a gap.
        private const float Cell = 0.25f, Jump = 0.6f;
        private const int Leap = 3;
        // Heads over feet, from somebody very small to somebody tall. And how far apart the rooms stand, less a room.
        private const float Low = 0.1f, High = 2.1f, Island = 130;

        private readonly Vector3[] _feet;
        private readonly ConcurrentDictionary<Vector3Int, float> _near = new ConcurrentDictionary<Vector3Int, float>();
        private readonly ConcurrentDictionary<Vector3Int, Vector3[]> _islands = new ConcurrentDictionary<Vector3Int, Vector3[]>();

        public int Feet => _feet.Length;
        public Vector3[] All => _feet;

        /// <param name="p">Corners of what is solid, in the world.</param>
        /// <param name="t">Its triangles.</param>
        /// <param name="starts">Where people arrive or sit.</param>
        public Sight(Vector3[] p, int[] t, Vector3[] starts)
        {
            var floor = new Dictionary<(int, int), List<float>>();
            for (int i = 0; i < t.Length; i += 3)
            {
                Vector3 a = p[t[i]], b = p[t[i + 1]], c = p[t[i + 2]], n = Vector3.Cross(b - a, c - a);
                if (n.y <= 0.6f * n.magnitude || n.y < 1e-9f) continue;
                int x0 = Mathf.CeilToInt(Math.Min(a.x, Math.Min(b.x, c.x)) / Cell), x1 = Mathf.FloorToInt(Math.Max(a.x, Math.Max(b.x, c.x)) / Cell);
                int z0 = Mathf.CeilToInt(Math.Min(a.z, Math.Min(b.z, c.z)) / Cell), z1 = Mathf.FloorToInt(Math.Max(a.z, Math.Max(b.z, c.z)) / Cell);
                if ((long)(x1 - x0) * (z1 - z0) > 4000000) continue;
                for (int x = x0; x <= x1; x++)
                    for (int z = z0; z <= z1; z++)
                    {
                        float px = x * Cell, pz = z * Cell;
                        float u = (b.z - a.z) * (px - a.x) - (b.x - a.x) * (pz - a.z), v = (c.z - b.z) * (px - b.x) - (c.x - b.x) * (pz - b.z), w = (a.z - c.z) * (px - c.x) - (a.x - c.x) * (pz - c.z);
                        if (u < -1e-5f || v < -1e-5f || w < -1e-5f) continue;
                        if (!floor.TryGetValue((x, z), out var column)) floor[(x, z)] = column = new List<float>(2);
                        column.Add(a.y - (n.x * (px - a.x) + n.z * (pz - a.z)) / n.y);
                    }
            }
            foreach (var column in floor.Values) column.Sort();
            var been = new HashSet<(int, int, int)>();
            var next = new Queue<(int, int, float)>();
            // Down to what would catch somebody: the highest that is not over their knees.
            bool Land(int x, int z, float from)
            {
                if (!floor.TryGetValue((x, z), out var column)) return false;
                int k = column.Count - 1;
                while (k >= 0 && column[k] > from + Jump) k--;
                if (k < 0) return false;
                if (been.Add((x, z, k))) next.Enqueue((x, z, column[k]));
                return true;
            }
            foreach (Vector3 s in starts)
                for (int dx = -4; dx <= 4; dx++) for (int dz = -4; dz <= 4; dz++) Land(Mathf.RoundToInt(s.x / Cell) + dx, Mathf.RoundToInt(s.z / Cell) + dz, s.y);
            while (next.Count > 0)
            {
                var (x, z, y) = next.Dequeue();
                for (int side = 0; side < 4; side++)
                    for (int far = 1; far <= Leap; far++)
                        if (Land(x + (side == 0 ? far : side == 1 ? -far : 0), z + (side == 2 ? far : side == 3 ? -far : 0), y)) break;
            }
            var feet = new HashSet<Vector3Int>();
            foreach (var (x, z, k) in been) feet.Add(new Vector3Int(Mathf.RoundToInt(x * Cell / 0.5f), Mathf.RoundToInt(floor[(x, z)][k] / 0.25f), Mathf.RoundToInt(z * Cell / 0.5f)));
            _feet = feet.Select(f => new Vector3(f.x * 0.5f, f.y * 0.25f, f.z * 0.5f)).ToArray();
        }

        private static Vector3Int Round(Vector3 p, float cell) => new Vector3Int(Mathf.RoundToInt(p.x / cell), Mathf.RoundToInt(p.y / cell), Mathf.RoundToInt(p.z / cell));

        // The feet that are in the same room as this, or near enough to be.
        private Vector3[] Around(Vector3Int at) => _islands.GetOrAdd(at, a =>
        {
            var middle = new Vector3(a.x * 40f, a.y * 40f, a.z * 40f);
            return _feet.Where(f => (f - middle).sqrMagnitude < Island * Island).ToArray();
        });

        /// <summary>How near eyes can come to a point, or what would be nearer: it does not say less than there is by more than a step.</summary>
        public float Distance(Vector3 p)
        {
            return _near.GetOrAdd(Round(p, 0.5f), c =>
            {
                Vector3 q = new Vector3(c.x * 0.5f, c.y * 0.5f, c.z * 0.5f);
                float least = float.MaxValue;
                foreach (Vector3 f in Around(Round(q, 40)))
                {
                    float x = q.x - f.x, z = q.z - f.z, y = q.y < f.y + Low ? f.y + Low - q.y : q.y > f.y + High ? q.y - f.y - High : 0;
                    float d = x * x + y * y + z * z;
                    if (d < least) { least = d; if (d < 1) break; }
                }
                // No floor anywhere near: nothing is known.
                return least == float.MaxValue ? 0 : Math.Max(0, (float)Math.Sqrt(least) - 0.6f);
            });
        }
    }
}
