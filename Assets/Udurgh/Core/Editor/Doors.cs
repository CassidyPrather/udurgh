using System.Collections.Generic;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// Where the twenty-four front doors are. L1-01 to L1-12 are on the first gallery and L2-01 to L2-12
    /// on the second, clockwise from the south-west, with the numbers Pixel gave them.
    /// </summary>
    public static class Doors
    {
        public const float First = 4.9475f, Second = 9.4475f;
        private static readonly Vector2[] Lower =
        {
            new Vector2(-5.20f, -15.10f), new Vector2(-7.91f, -7.91f), new Vector2(-15.10f, -5.20f), new Vector2(15.10f, -5.20f),
            new Vector2(7.91f, -7.91f), new Vector2(5.20f, -15.10f), new Vector2(5.20f, 15.10f), new Vector2(7.91f, 7.91f),
            new Vector2(15.10f, 5.20f), new Vector2(-15.10f, 5.20f), new Vector2(-7.91f, 7.91f), new Vector2(-5.20f, 15.10f),
        };
        private static readonly Vector2[] Upper =
        {
            new Vector2(-4.40f, -14.70f), new Vector2(-7.11f, -7.11f), new Vector2(-14.70f, -4.40f), new Vector2(14.70f, -4.40f),
            new Vector2(7.11f, -7.11f), new Vector2(4.40f, -14.70f), new Vector2(4.40f, 14.70f), new Vector2(7.11f, 7.11f),
            new Vector2(14.70f, 4.40f), new Vector2(-14.70f, 4.40f), new Vector2(-7.11f, 7.11f), new Vector2(-4.40f, 14.70f),
        };
        private static readonly Vector2[] Into =
        {
            Vector2.left, new Vector2(-1, -1), Vector2.down, Vector2.down, new Vector2(1, -1), Vector2.right,
            Vector2.right, new Vector2(1, 1), Vector2.up, Vector2.up, new Vector2(-1, 1), Vector2.left,
        };

        public static IEnumerable<string> All()
        {
            foreach (string floor in new[] { "L1", "L2" })
                for (int i = 1; i <= 12; i++) yield return $"{floor}-{i:00}";
        }

        /// <summary>The middle of a door at floor height, and the way you walk to go in.</summary>
        public static bool Find(string door, out Vector3 at, out Vector3 inward)
        {
            at = inward = Vector3.zero;
            if (door == null || door.Length != 5 || !int.TryParse(door.Substring(3), out int n) || n < 1 || n > 12) return false;
            bool upper = door[1] == '2';
            Vector2 p = (upper ? Upper : Lower)[n - 1], d = Into[n - 1].normalized;
            at = new Vector3(p.x, upper ? Second : First, p.y);
            inward = new Vector3(d.x, 0, d.y);
            return true;
        }
    }
}
