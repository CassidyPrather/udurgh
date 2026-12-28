using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using VRC.SDK3.Components;

namespace Udurgh.Editor
{
    public static partial class CommonsNewYear
    {
        private static void Sculpt(List<(Mesh, Matrix4x4, Material)> parts, Material brass, Material enamel, Material inlay, Mesh box)
        {
            var two = Path(-.26f, .31f, -.235f, .425f, -.13f, .515f, .065f, .53f, .205f, .46f, .26f, .335f,
                .23f, .215f, .13f, .085f, -.185f, -.27f, -.255f, -.45f, .26f, -.45f);
            var zero = Path(-.165f, .47f, .165f, .47f, .265f, .34f, .265f, -.32f, .165f, -.45f,
                -.165f, -.45f, -.265f, -.32f, -.265f, .34f);
            var seven = Path(-.27f, .47f, .26f, .47f, .11f, .22f, -.125f, -.45f);
            Vector2[][] figures = { two, zero, two, seven };
            for (int i = 0; i < figures.Length; i++)
            {
                var at = new Vector3((i - 1.5f) * .76f, 0, 0);
                void Layer(Material surface, float width, float depth, float bevel, float z) =>
                    parts.Add((BeveledStroke(figures[i], i == 1, width, depth, bevel),
                        Matrix4x4.Translate(at + new Vector3(0, 0, z)), surface));
                Layer(brass, .203f, .232f, .036f, 0);
                Layer(enamel, .127f, .036f, .012f, -.116f);
                Layer(enamel, .127f, .036f, .012f, .116f);
                Layer(inlay, .025f, .018f, .005f, -.134f);
                Layer(inlay, .025f, .018f, .005f, .134f);
            }
            parts.Add((box, Matrix4x4.TRS(new Vector3(0, -.552f, 0), Quaternion.identity, new Vector3(3.05f, .055f, .27f)), brass));
            parts.Add((box, Matrix4x4.TRS(new Vector3(0, -.588f, 0), Quaternion.identity, new Vector3(2.85f, .027f, .24f)), enamel));

            // The outline, ears, eyes and nose come from Commons.py's arcade rabbit sign.
            var head = Enumerable.Range(0, 25).Select(i =>
            {
                float angle = (128 + 284 * i / 24f) * Mathf.Deg2Rad;
                return new Vector2(.34f * Mathf.Cos(angle), .28f * Mathf.Sin(angle) - .1f);
            }).ToArray();
            Vector2[] ear = Path(.20f, .12f, .30f, .45f, .22f, .72f, .10f, .66f, .06f, .30f, .045f, .17f);
            foreach (int side in new[] { -1, 1 })
            {
                var position = new Vector3(-.38f, -.09f, side * .138f);
                void Crest(Vector2[] line, float width = .016f)
                {
                    var scaled = line.Select(point => point * .43f).ToArray();
                    parts.Add((BeveledStroke(scaled, false, width, .034f, .005f), Matrix4x4.Translate(position), inlay));
                }
                Crest(head);
                Crest(ear);
                Crest(ear.Select(point => new Vector2(-point.x, point.y)).ToArray());
                Crest(Path(-.05f, -.16f, -.025f, -.19f, 0, -.16f, .025f, -.19f, .05f, -.16f), .011f);
                foreach (float x in new[] { -.056f, .056f })
                    parts.Add((box, Matrix4x4.TRS(position + new Vector3(x, -.025f, 0), Quaternion.Euler(0, 0, 45),
                        new Vector3(.016f, .022f, .027f)), inlay));
            }
            var badge = Path(-.155f, -.13f, .155f, -.13f, .155f, .31f, .105f, .35f, -.105f, .35f, -.155f, .31f);
            parts.Add((BeveledStroke(badge, true, .02f, .19f, .007f), Matrix4x4.Translate(new Vector3(-.38f, -.08f, 0)), brass));
            // Fanned supports fasten the rabbit badge to the zero without filling the opening.
            parts.Add((box, Matrix4x4.TRS(new Vector3(-.38f, -.208f, 0), Quaternion.identity, new Vector3(.48f, .023f, .086f)), brass));
            parts.Add((box, Matrix4x4.TRS(new Vector3(-.38f, -.074f, 0), Quaternion.identity, new Vector3(.29f, .345f, .07f)), enamel));
        }

        private static Vector2[] Path(params float[] xy) => Enumerable.Range(0, xy.Length / 2)
            .Select(i => new Vector2(xy[2 * i], xy[2 * i + 1])).ToArray();

        private static Mesh BeveledStroke(Vector2[] path, bool closed, float width, float depth, float bevel)
        {
            float half = width * .5f, z = depth * .5f;
            Vector2[] section = Path(-half + bevel, z, half - bevel, z, half, z - bevel, half, -z + bevel,
                half - bevel, -z, -half + bevel, -z, -half, -z + bevel, -half, z - bevel);
            var points = new Vector3[path.Length, section.Length];
            for (int i = 0; i < path.Length; i++)
            {
                Vector2 before = i > 0 ? path[i - 1] : closed ? path[path.Length - 1] : 2 * path[0] - path[1];
                Vector2 after = i + 1 < path.Length ? path[i + 1] : closed ? path[0] : 2 * path[i] - path[i - 1];
                Vector2 incoming = (path[i] - before).normalized, outgoing = (after - path[i]).normalized;
                var right = new Vector2(-outgoing.y, outgoing.x);
                Vector2 miter = (new Vector2(-incoming.y, incoming.x) + right).normalized;
                miter /= Mathf.Max(.54f, Vector2.Dot(miter, right));
                for (int side = 0; side < section.Length; side++)
                {
                    Vector2 xy = path[i] + miter * section[side].x;
                    points[i, side] = new Vector3(xy.x, xy.y, section[side].y);
                }
            }

            var vertices = new List<Vector3>();
            var indices = new List<int>();
            void Triangle(int a, int b, int c) { indices.Add(a); indices.Add(b); indices.Add(c); }
            for (int side = 0; side < section.Length; side++)
            {
                int start = vertices.Count, next = (side + 1) % section.Length;
                for (int i = 0; i < path.Length; i++)
                {
                    vertices.Add(points[i, side]);
                    vertices.Add(points[i, next]);
                }
                for (int i = 0; i < path.Length - (closed ? 0 : 1); i++)
                {
                    int a = start + i * 2, b = start + ((i + 1) % path.Length) * 2;
                    Triangle(a, b, a + 1);
                    Triangle(a + 1, b, b + 1);
                }
            }
            if (!closed)
            {
                foreach (int end in new[] { 0, path.Length - 1 })
                {
                    int start = vertices.Count;
                    for (int side = 0; side < section.Length; side++) vertices.Add(points[end, side]);
                    for (int i = 1; i < section.Length - 1; i++)
                        if (end == 0) Triangle(start, start + i, start + i + 1);
                        else Triangle(start, start + i + 1, start + i);
                }
            }
            var mesh = new Mesh { vertices = vertices.ToArray(), triangles = indices.ToArray() };
            mesh.uv = vertices.Select(point => new Vector2(point.x, point.y)).ToArray();
            mesh.RecalculateNormals();
            mesh.RecalculateTangents();
            return mesh;
        }

        private static void FestivalLights(List<(Mesh, Matrix4x4, Material)> stand, Material brass, Material inlay, Mesh box)
        {
            Material jade = Finish("Jade glass bulbs", "Udurgh/Surface", "#66C9AE", .67f, 0, "#48A496");
            Mesh bulb = BeveledStroke(Path(-.018f, 0, .018f, 0), false, .055f, .049f, .011f);
            for (int index = 0; index < 24; index++)
            {
                var turn = Quaternion.Euler(0, 15 * index, 0);
                var socket = turn * new Vector3(0, 2.205f, 1.004f);
                stand.Add((box, Matrix4x4.TRS(socket, turn, new Vector3(.075f, .092f, .06f)), brass));
                Material tint = index % 4 == 0 || index % 4 == 3 ? jade : inlay;
                stand.Add((bulb, Matrix4x4.TRS(socket + turn * Vector3.forward * .048f, turn, Vector3.one * 1.4f), tint));
                var floor = turn * new Vector3(0, .041f, 2.13f);
                stand.Add((bulb, Matrix4x4.TRS(floor, turn * Quaternion.Euler(90, 0, 45), new Vector3(1.04f, 1.04f, .25f)), tint));
            }
        }

        private static void RestoreBenches(Transform root, Transform visual)
        {
            GameObject winter = AssetDatabase.LoadAssetAtPath<GameObject>(WinterPrefab);
            var benches = Child(visual, "Restored curved benches", Vector3.zero);
            var solids = Child(root, "Bench colliders", Vector3.zero);
            var originalMeshes = winter.GetComponentsInChildren<MeshFilter>(true);
            foreach (string name in new[] { "bench", "bench_2", "bench_3", "bench_4" })
            {
                var original = originalMeshes.Single(mesh => mesh.name == name);
                Transform bench = Child(benches, name, winter.transform.InverseTransformPoint(original.transform.position));
                bench.localRotation = Quaternion.Inverse(winter.transform.rotation) * original.transform.rotation;
                bench.localScale = original.transform.lossyScale;
                bench.gameObject.AddComponent<MeshFilter>().sharedMesh = original.sharedMesh;
                var renderer = bench.gameObject.AddComponent<MeshRenderer>();
                renderer.sharedMaterials = original.GetComponent<MeshRenderer>().sharedMaterials;
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                var solid = Child(solids, name, bench.localPosition);
                solid.localRotation = bench.localRotation;
                solid.localScale = bench.localScale;
                solid.gameObject.layer = LayerMask.NameToLayer("Walkthrough");
                solid.gameObject.AddComponent<MeshCollider>().sharedMesh = original.sharedMesh;
            }

            int index = 0;
            foreach (Seat old in winter.GetComponentsInChildren<Seat>(true))
            {
                Transform seat = Child(benches, $"Bench seat {++index}", winter.transform.InverseTransformPoint(old.transform.position));
                seat.localRotation = Quaternion.Inverse(winter.transform.rotation) * old.transform.rotation;
                var collider = seat.gameObject.AddComponent<BoxCollider>();
                EditorUtility.CopySerialized(old.GetComponent<BoxCollider>(), collider);
                collider.enabled = false;
                var oldStation = old.GetComponent<VRCStation>();
                var sit = Child(seat, "Sit", old.transform.InverseTransformPoint(oldStation.stationEnterPlayerLocation.position));
                sit.localRotation = Quaternion.Inverse(old.transform.rotation) * oldStation.stationEnterPlayerLocation.rotation;
                var station = seat.gameObject.AddComponent<VRCStation>();
                station.PlayerMobility = oldStation.PlayerMobility;
                station.canUseStationFromStation = oldStation.canUseStationFromStation;
                station.seated = oldStation.seated;
                station.stationEnterPlayerLocation = sit;
                station.stationExitPlayerLocation = sit;
                Udon.Add<Seat>(seat.gameObject, interact: "Sit", reach: 2);
            }
        }

        private static ParticleSystem[] Fireworks(Transform visual)
        {
            Material sparks = Finish("Midnight sparks", "Udurgh/Bits", "#FFFFFF", 0, 0);
            sparks.SetFloat("_Shape", 1);
            sparks.SetFloat("_Blend", 1);
            EditorUtility.SetDirty(sparks);
            var bursts = new ParticleSystem[3];
            for (int index = 0; index < bursts.Length; index++)
            {
                var at = Quaternion.Euler(0, index * 120, 0) * new Vector3(0, 3.9f + .23f * index, 1.24f);
                var particle = Child(visual, "Midnight burst " + (index + 1), at).gameObject.AddComponent<ParticleSystem>();
                particle.Stop(false, ParticleSystemStopBehavior.StopEmittingAndClear);
                var main = particle.main;
                main.loop = false;
                main.playOnAwake = false;
                main.duration = 1.9f;
                main.startDelay = index * .35f;
                main.startLifetime = new ParticleSystem.MinMaxCurve(.8f, 1.5f);
                main.startSpeed = new ParticleSystem.MinMaxCurve(.51f, 1.0f);
                main.startSize = new ParticleSystem.MinMaxCurve(.055f, .10f);
                main.startColor = new ParticleSystem.MinMaxGradient(ColorOf("#F1CB8A"), ColorOf(index == 1 ? "#7ED8C5" : "#FFE7B9"));
                main.gravityModifier = .08f;
                main.maxParticles = 30;
                var emission = particle.emission;
                emission.rateOverTime = 0;
                emission.SetBursts(new[] { new ParticleSystem.Burst(0, 26), new ParticleSystem.Burst(.22f, 4) });
                var shape = particle.shape;
                shape.enabled = true;
                shape.shapeType = ParticleSystemShapeType.Sphere;
                shape.radius = .022f;
                var fade = particle.colorOverLifetime;
                fade.enabled = true;
                var gradient = new Gradient();
                gradient.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
                    new[] { new GradientAlphaKey(0, 0), new GradientAlphaKey(1, .075f), new GradientAlphaKey(.75f, .56f), new GradientAlphaKey(0, 1) });
                fade.color = gradient;
                var renderer = particle.GetComponent<ParticleSystemRenderer>();
                renderer.sharedMaterial = sparks;
                renderer.renderMode = ParticleSystemRenderMode.Stretch;
                renderer.lengthScale = 1.55f;
                renderer.velocityScale = .55f;
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                bursts[index] = particle;
            }
            return bursts;
        }
    }
}
