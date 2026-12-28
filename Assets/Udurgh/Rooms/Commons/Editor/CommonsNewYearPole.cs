using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Udurgh.Editor
{
    /// <summary>What the drop runs on. The pole stands in the pedestal and is the spindle the numerals turn on; at the
    /// top a crown of eight arms carries it from the brass ring round the eye of the dome, so nothing hangs on glass.</summary>
    public static partial class CommonsNewYear
    {
        private const float PoleRadius = .026f, PoleFoot = 2.42f, PoleHead = 20.6f;
        /// <summary>The dome's own ring, and how many arms reach it. Its ribs are every 15 degrees, so 8 arms meet ribs.</summary>
        private const float EyeRadius = 1.045f, EyeHeight = 21.735f;
        private const int Arms = 8;

        private static void Pole(Transform visual, List<(Mesh, Matrix4x4, Material)> stand, Material glass, Material glow)
        {
            Material gold = Mochie("Drop gold", "#C9AB50", .7f, .68f, "#3B290A");
            var parts = new List<(Mesh, Matrix4x4, Material)>();
            void Add(Mesh mesh, Quaternion? turn = null) => parts.Add((mesh, Matrix4x4.Rotate(turn ?? Quaternion.identity), gold));

            Add(Lathe(16, true, PoleRadius, PoleFoot, PoleRadius, PoleHead));
            // A cup on top of the numerals, for them to turn under and the drop to end on.
            Add(Lathe(24, false, PoleRadius, 3.55f, .05f, 3.62f, .062f, 3.67f, .13f, 3.70f, .14f, 3.715f, .13f, 3.73f, .075f, 3.745f,
                .06f, 3.775f, .042f, 3.785f, PoleRadius, 3.81f));

            // The hub: a drop, a shade of the pedestal's glass between two gold rims, and a spear that stops short of the pane.
            Add(Lathe(24, false, PoleRadius, 19.86f, .05f, 19.90f, .062f, 19.95f, .045f, 20.0f, .034f, 20.06f, .034f, 20.14f, .085f, 20.19f,
                .095f, 20.225f, .08f, 20.26f));
            // Glass and bulbs join the pedestal's, so that the pole is one thing more to draw and no others.
            stand.Add((Lathe(32, true, .075f, 20.25f, .19f, 20.32f, .285f, 20.44f, .335f, 20.60f), Matrix4x4.identity, glass));
            Add(Lathe(32, false, .335f, 20.585f, .362f, 20.60f, .362f, 20.625f, .335f, 20.64f, .13f, 20.70f, .10f, 20.80f, .06f, 20.88f,
                .075f, 20.93f, .045f, 20.98f, .03f, 21.12f, .042f, 21.16f, .002f, 21.44f));

            Vector2[] arm = Curve(new Vector2(.09f, 20.78f), new Vector2(.30f, 20.86f), new Vector2(.58f, 20.92f), new Vector2(.84f, 21.12f),
                new Vector2(1.0f, 21.42f), new Vector2(EyeRadius, EyeHeight));
            Vector2[] scroll = Enumerable.Range(0, 19).Select(i =>
            {
                float t = i / 18f, angle = Mathf.Lerp(65, -430, t) * Mathf.Deg2Rad, wide = Mathf.Lerp(.155f, .03f, t);
                return new Vector2(.60f + wide * Mathf.Cos(angle), 20.79f + wide * Mathf.Sin(angle));
            }).ToArray();
            Mesh armMesh = Tube(arm, .030f, .036f, 6), scrollMesh = Tube(scroll, .021f, .012f, 5);
            Mesh foot = Lathe(10, false, .002f, -.05f, .055f, -.02f, .06f, .03f, .045f, .055f);
            Mesh bulb = Lathe(8, true, .002f, -.062f, .034f, -.035f, .042f, 0, .03f, .03f, .012f, .045f);
            for (int i = 0; i < Arms; i++)
            {
                Quaternion turn = Quaternion.Euler(0, 360f / Arms * i, 0);
                Add(armMesh, turn);
                Add(scrollMesh, turn);
                parts.Add((foot, Matrix4x4.TRS(turn * new Vector3(0, EyeHeight, EyeRadius), turn, Vector3.one), gold));
                stand.Add((bulb, Matrix4x4.TRS(turn * new Vector3(0, 20.565f, .36f), turn, Vector3.one), glow));
            }
            Add(Ring(EyeRadius, EyeHeight, .024f, 48));
            SaveGeometry(visual, "Drop pole", parts);
            foreach (Mesh mesh in parts.Select(part => part.Item1).Distinct()) Object.DestroyImmediate(mesh);
        }

        /// <summary>Petrol enamel as deep, polished glass. The boards behind the clocks keep the enamel.</summary>
        private static Material PetrolGlass()
        {
            Material glass = Mochie("Petrol glass", "#1D5870", .965f, .42f, "#04141C");
            glass.SetFloat("_ReflectionStrength", 2.2f);
            glass.SetFloat("_FresnelStrength", 1.6f);
            EditorUtility.SetDirty(glass);
            return glass;
        }

        /// <summary>The pedestal's glass in one piece, with rounded edges for the light to run along.</summary>
        private static Mesh GlassBody() => Lathe(48, false,
            1.10f, .245f, 1.145f, .255f, 1.16f, .275f, 1.16f, .365f, 1.145f, .385f, 1.10f, .395f, .80f, .395f,
            .80f, .47f, .775f, .50f, .765f, .56f, .765f, 2.14f, .93f, 2.165f, .975f, 2.17f, .99f, 2.185f, .99f, 2.255f, .975f, 2.275f, .93f, 2.28f);

        private static Vector2[] Curve(params Vector2[] through)
        {
            const int each = 4;
            var line = new List<Vector2>();
            for (int i = 0; i + 1 < through.Length; i++)
            {
                Vector2 a = through[Mathf.Max(i - 1, 0)], b = through[i], c = through[i + 1], d = through[Mathf.Min(i + 2, through.Length - 1)];
                for (int step = 0; step < each; step++)
                {
                    float t = step / (float)each;
                    line.Add(.5f * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * (t * t) + (3 * b - a - 3 * c + d) * (t * t * t)));
                }
            }
            line.Add(through[through.Length - 1]);
            return line.ToArray();
        }

        /// <summary>Turns a line of (away, up) pairs, drawn from the bottom, round the pole.</summary>
        private static Mesh Lathe(int sides, bool soft, params float[] awayUp)
        {
            Vector2[] line = Path(awayUp);
            Vector2 Out(int i)
            {
                Vector2 way = line[i + 1] - line[i];
                return new Vector2(way.y, -way.x).normalized;
            }
            var vertices = new List<Vector3>();
            var normals = new List<Vector3>();
            var indices = new List<int>();
            for (int i = 0; i + 1 < line.Length; i++)
            {
                Vector2 low = soft && i > 0 ? (Out(i - 1) + Out(i)).normalized : Out(i);
                Vector2 high = soft && i + 2 < line.Length ? (Out(i) + Out(i + 1)).normalized : Out(i);
                int start = vertices.Count;
                for (int side = 0; side <= sides; side++)
                {
                    Quaternion turn = Quaternion.Euler(0, 360f * side / sides, 0);
                    vertices.Add(turn * new Vector3(0, line[i].y, line[i].x));
                    normals.Add(turn * new Vector3(0, low.y, low.x));
                    vertices.Add(turn * new Vector3(0, line[i + 1].y, line[i + 1].x));
                    normals.Add(turn * new Vector3(0, high.y, high.x));
                }
                for (int at = start; at < start + sides * 2; at += 2) Quad(vertices, normals, indices, at, at + 1, at + 3, at + 2);
            }
            return Finished(vertices, normals, indices);
        }

        /// <summary>A round bar along a line of (away, up), in the plane that faces the pole.</summary>
        private static Mesh Tube(Vector2[] line, float from, float to, int sides)
        {
            var vertices = new List<Vector3>();
            var normals = new List<Vector3>();
            var indices = new List<int>();
            for (int i = 0; i < line.Length; i++)
            {
                Vector2 way = (line[Mathf.Min(i + 1, line.Length - 1)] - line[Mathf.Max(i - 1, 0)]).normalized;
                var up = new Vector3(0, way.x, -way.y);
                for (int side = 0; side < sides; side++)
                {
                    float angle = 2 * Mathf.PI * side / sides;
                    Vector3 away = Mathf.Cos(angle) * up + Mathf.Sin(angle) * Vector3.right;
                    vertices.Add(new Vector3(0, line[i].y, line[i].x) + away * Mathf.Lerp(from, to, i / (line.Length - 1f)));
                    normals.Add(away);
                    if (i == 0) continue;
                    int here = i * sides;
                    if (side == sides - 1)
                        for (int s = 0; s < sides; s++)
                            Quad(vertices, normals, indices, here - sides + s, here + s, here + (s + 1) % sides, here - sides + (s + 1) % sides);
                }
            }
            return Finished(vertices, normals, indices);
        }

        private static Mesh Ring(float away, float up, float thick, int sides)
        {
            const int round = 6;
            var line = new float[(round + 1) * 2];
            for (int i = 0; i <= round; i++)
            {
                float angle = 2 * Mathf.PI * i / round - Mathf.PI / 2;
                line[i * 2] = away + thick * Mathf.Cos(angle);
                line[i * 2 + 1] = up + thick * Mathf.Sin(angle);
            }
            return Lathe(sides, true, line);
        }

        /// <summary>Four corners in order round the edge, turned to face the way their normals do.</summary>
        private static void Quad(List<Vector3> vertices, List<Vector3> normals, List<int> indices, int a, int b, int c, int d)
        {
            Vector3 facing = Vector3.Cross(vertices[b] - vertices[a], vertices[c] - vertices[a]) + Vector3.Cross(vertices[c] - vertices[a], vertices[d] - vertices[a]);
            indices.AddRange(Vector3.Dot(facing, normals[a] + normals[c]) > 0 ? new[] { a, b, c, a, c, d } : new[] { a, c, b, a, d, c });
        }
    }
}
