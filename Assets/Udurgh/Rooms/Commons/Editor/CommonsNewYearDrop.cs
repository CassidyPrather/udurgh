using System;
using System.Collections.Generic;
using System.Linq;
using UdonSharpEditor;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Udurgh.Editor
{
    /// <summary>Fairy lights from the galleries down to the centerpiece, and the ball that comes down at midnight.</summary>
    public static partial class CommonsNewYear
    {
        // Heights are from the centerpiece's own foot, 0.4475 m up in the world.
        private const float RimRadius = 1.13f, RimHeight = 2.17f;
        private const float BallRadius = .55f, BallTop = 12.3f, BallBottom = 4.4f, DomeApex = 21.88f;

        /// <summary>How far each gallery's posts are from the middle, where the strings leave them and how much they hang.</summary>
        private static readonly (float away, float height, float sag, float[] along)[] Galleries =
        {
            (7.88f, 5.5f, .6f, new[] { -2.05f, 2.05f }),
            (6.75f, 10f, 1.5f, new[] { -4.115f, 0, 4.115f }),
        };

        private static void FairyLights(Transform visual, Material brass, Mesh box)
        {
            Material wire = Mochie("Fairy wire", "#2A2119", .45f, .6f);
            Material warm = Mochie("Fairy champagne", "#FFE2AE", .2f, 0, "#FFDCA0");
            Material jade = Mochie("Fairy jade", "#9BE8D0", .2f, 0, "#8FE6CB");
            Mesh bulb = Icosphere(0, false);
            var parts = new List<(Mesh, Matrix4x4, Material)>();
            int count = 0;
            for (int corner = 0; corner < 4; corner++)
            {
                Quaternion facing = Quaternion.Euler(0, 45 + 90 * corner, 0);
                foreach (var gallery in Galleries)
                    foreach (float along in gallery.along)
                    {
                        Vector3 top = facing * new Vector3(along, gallery.height, gallery.away);
                        Vector3 foot = new Vector3(top.x, 0, top.z).normalized * RimRadius + Vector3.up * RimHeight;
                        Vector3[] line = Enumerable.Range(0, 25).Select(i =>
                        {
                            float t = i / 24f;
                            return Vector3.Lerp(top, foot, t) + Vector3.down * (4 * gallery.sag * t * (1 - t));
                        }).ToArray();
                        parts.Add((Wire(line, .007f), Matrix4x4.identity, wire));
                        parts.Add((box, Matrix4x4.TRS(top, facing, new Vector3(.06f, .09f, .06f)), brass));
                        float next = .3f, gone = 0;
                        int light = count++;
                        for (int i = 1; i < line.Length; i++)
                        {
                            float step = Vector3.Distance(line[i - 1], line[i]);
                            for (; next <= gone + step; next += .32f)
                            {
                                Vector3 at = Vector3.Lerp(line[i - 1], line[i], (next - gone) / step) + Vector3.down * .034f;
                                parts.Add((bulb, Matrix4x4.TRS(at, Quaternion.identity, new Vector3(.028f, .036f, .028f)), light++ % 5 == 4 ? jade : warm));
                            }
                            gone += step;
                        }
                    }
            }
            SaveGeometry(visual, "Fairy lights", parts);
        }

        /// <summary>The ball is a stand-in for a proper one: replace what is under "Ball" and the drop stays as it is.</summary>
        private static Transform BallDrop(Transform visual, Material brass)
        {
            Mesh cylinder = Primitive(PrimitiveType.Cylinder);
            float foot = BallBottom - BallRadius - .06f;
            SaveGeometry(visual, "Ball pole", new List<(Mesh, Matrix4x4, Material)>
            {
                (cylinder, Matrix4x4.TRS(new Vector3(0, (DomeApex + foot) / 2, 0), Quaternion.identity, new Vector3(.06f, (DomeApex - foot) / 2, .06f)), brass),
                (cylinder, Matrix4x4.TRS(new Vector3(0, foot, 0), Quaternion.identity, new Vector3(.14f, .025f, .14f)), brass),
            });
            Transform ball = Child(visual, "Ball", new Vector3(0, BallTop, 0));
            SaveGeometry(ball, "Placeholder ball", new List<(Mesh, Matrix4x4, Material)>
            {
                (Icosphere(2, true), Matrix4x4.Scale(Vector3.one * BallRadius), Mochie("Placeholder ball", "#E9D3A6", .8f, .85f, "#5E4C30")),
            });
            return ball;
        }

        private static Material Mochie(string name, string color, float smooth, float metal, string emission = null)
        {
            Material material = Finish(name, "Mochie/Standard Lite", color, smooth, metal);
            if (emission == null) return material;
            material.SetColor("_EmissionColor", ColorOf(emission));
            material.SetFloat("_EmissionStrength", 1);
            material.EnableKeyword("_EMISSION_ON");
            EditorUtility.SetDirty(material);
            return material;
        }

        private static Mesh Wire(Vector3[] line, float radius)
        {
            const int sides = 4;
            var vertices = new List<Vector3>();
            var normals = new List<Vector3>();
            var indices = new List<int>();
            for (int i = 0; i < line.Length; i++)
            {
                Vector3 way = line[Mathf.Min(i + 1, line.Length - 1)] - line[Mathf.Max(i - 1, 0)];
                Quaternion turn = Quaternion.LookRotation(way);
                for (int side = 0; side < sides; side++)
                {
                    Vector3 out_ = turn * Quaternion.Euler(0, 0, 360f * side / sides) * Vector3.up;
                    vertices.Add(line[i] + out_ * radius);
                    normals.Add(out_);
                    if (i == 0) continue;
                    int a = (i - 1) * sides + side, b = (i - 1) * sides + (side + 1) % sides;
                    indices.AddRange(new[] { a, b, a + sides, b, b + sides, a + sides });
                }
            }
            return Finished(vertices, normals, indices);
        }

        /// <summary>A ball of radius 1 out of triangles, each split into four as often as asked.</summary>
        private static Mesh Icosphere(int splits, bool faceted)
        {
            float g = (1 + Mathf.Sqrt(5)) / 2;
            var points = new[]
            {
                new Vector3(-1, g, 0), new Vector3(1, g, 0), new Vector3(-1, -g, 0), new Vector3(1, -g, 0),
                new Vector3(0, -1, g), new Vector3(0, 1, g), new Vector3(0, -1, -g), new Vector3(0, 1, -g),
                new Vector3(g, 0, -1), new Vector3(g, 0, 1), new Vector3(-g, 0, -1), new Vector3(-g, 0, 1),
            }.Select(point => point.normalized).ToArray();
            int[] faces =
            {
                0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8,
                3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1,
            };
            List<Vector3> corners = faces.Select(i => points[i]).ToList();
            for (int split = 0; split < splits; split++)
            {
                var finer = new List<Vector3>();
                for (int i = 0; i < corners.Count; i += 3)
                {
                    Vector3 a = corners[i], b = corners[i + 1], c = corners[i + 2];
                    Vector3 ab = (a + b).normalized, bc = (b + c).normalized, ca = (c + a).normalized;
                    finer.AddRange(new[] { a, ab, ca, b, bc, ab, c, ca, bc, ab, bc, ca });
                }
                corners = finer;
            }
            if (!faceted && splits == 0) return Finished(points.ToList(), points.ToList(), faces.ToList());
            var normals = new List<Vector3>();
            for (int i = 0; i < corners.Count; i += 3)
            {
                Vector3 flat = Vector3.Cross(corners[i + 1] - corners[i], corners[i + 2] - corners[i]).normalized;
                for (int k = 0; k < 3; k++) normals.Add(faceted ? flat : corners[i + k]);
            }
            return Finished(corners, normals, Enumerable.Range(0, corners.Count).ToList());
        }

        private static Mesh Finished(List<Vector3> vertices, List<Vector3> normals, List<int> indices)
        {
            var mesh = new Mesh();
            mesh.SetVertices(vertices);
            mesh.SetNormals(normals);
            mesh.SetUVs(0, vertices.Select(point => new Vector2(point.x + point.z, point.y)).ToList());
            mesh.SetTriangles(indices, 0);
            mesh.RecalculateTangents();
            return mesh;
        }

        /// <summary>Only the running copy is told another midnight. What is saved keeps the real one.</summary>
        [MenuItem("Udurgh/Advanced/Preview the New Year ball drop (in Play Mode)")]
        public static void PreviewDrop()
        {
            var timer = Object.FindObjectOfType<CommonsNewYearCountdown>(true);
            if (timer == null) throw new InvalidOperationException("There is no New Year centerpiece in this scene.");
            var running = UdonSharpEditorUtility.GetBackingUdonBehaviour(timer);
            running.SetProgramVariable("_midnightUtc", DateTime.UtcNow.AddSeconds(70));
            running.SetProgramVariable("_lastSecondsLeft", -1);
            running.SetProgramVariable("_celebrated", false);
            running.SetProgramVariable("_nextTextUpdate", 0f);
            Debug.Log("[Udurgh] The ball starts down in ten seconds and midnight is in seventy.");
        }

        [MenuItem("Udurgh/Advanced/Preview the New Year ball drop (in Play Mode)", true)]
        private static bool CanPreviewDrop() => Application.isPlaying;
    }
}
