using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Udurgh.Editor
{
    /// <summary>What goes off at midnight: twelve seconds, the same for everybody, between the pedestal and the dome.
    /// Nothing reaches the galleries, 6.7 m out, and nothing big opens lower than about 5 m.</summary>
    public static partial class CommonsNewYear
    {
        private const float ShowLength = 8;

        /// <summary>When each shell leaves the pedestal, how long it climbs at <see cref="Climb"/> m/s, and its colour.</summary>
        private static readonly (float at, float climbs, string color)[] Shells =
        {
            (.25f, .95f, "#FFB226"), (1.2f, 1.2f, "#12D69B"), (2.1f, 1, "#FF3D7F"), (3, 1.4f, "#2F7BFF"),
            (3.9f, 1.05f, "#FFB226"), (4.6f, 1.3f, "#B04DFF"), (5.3f, .95f, "#12D69B"), (5.9f, 1.4f, "#FF3D7F"),
        };
        private const float Climb = 6;

        /// <summary>Only what the countdown has to start. The sparks that others throw are set off by those.</summary>
        private static ParticleSystem[] Fireworks(Transform visual)
        {
            Material sparks = Finish("Midnight sparks", "Udurgh/Bits", "#FFFFFF", 0, 0);
            sparks.SetFloat("_Shape", 1);
            // The dome behind them is nearly white, and light added to white is not seen. These cover it instead.
            sparks.SetFloat("_Blend", 10);
            sparks.SetColor("_Color", new Color(1.5f, 1.5f, 1.5f, 1));
            EditorUtility.SetDirty(sparks);

            return new[]
            {
                Ring(visual, sparks), Fountains(visual, sparks), Rockets(visual, sparks), Willow(visual, sparks), Glitter(visual, sparks),
            };
        }

        /// <summary>A whoosh as each shell leaves and a bang as it opens; then the willow, and its crackle.</summary>
        private static void Bangs(Transform visual, CommonsNewYearCountdown timer)
        {
            var score = new System.Collections.Generic.List<(float at, string clip, float loud)> { (0, "firework_burst_0", .55f) };
            for (int i = 0; i < Shells.Length; i++)
            {
                score.Add((Shells[i].at, "firework_rise_" + i % 2, .35f));
                score.Add((Shells[i].at + Shells[i].climbs, "firework_burst_" + (i + 1) % 4, .6f + .05f * (i % 3)));
            }
            score.Add((8.3f, "firework_burst_1", 1));
            score.Add((9.2f, "firework_crackle_0", .6f));
            score.Add((10.3f, "firework_crackle_1", .7f));
            score.Sort((a, b) => a.at.CompareTo(b.at));
            timer.voice = RoomRig.Voice(Child(visual, "Midnight sound", new Vector3(0, 9, 0)).gameObject, .9f, 45, 12);
            timer.bangs = score.Select(s => RoomRig.Clip(s.clip)).ToArray();
            timer.bangAt = score.Select(s => s.at).ToArray();
            timer.bangLoud = score.Select(s => s.loud).ToArray();
        }

        /// <summary>The stroke of midnight: a ring that opens around whatever came down the pole.</summary>
        private static ParticleSystem Ring(Transform visual, Material sparks)
        {
            var ring = Sparks(visual, "Midnight ring", new Vector3(0, 4.4f, 0), sparks, 1, 28);
            var main = ring.main;
            main.duration = 1;
            main.startLifetime = Between(.9f, 1.3f);
            main.startSpeed = Between(6.4f, 7);
            main.startSize = Between(.16f, .24f);
            main.startColor = Either("#FFD27A", "#FFB226");
            main.gravityModifier = .05f;
            Burst(ring, 0, 28);
            Flat(ring, 1.35f);
            Slow(ring, .1f, .4f);
            Fade(ring, 1, .8f);
            Streaks(ring, 1.8f, .09f);
            return ring;
        }

        /// <summary>Six gold fountains on the rim, strong at midnight and again at the end.</summary>
        private static ParticleSystem Fountains(Transform visual, Material sparks)
        {
            var fountains = Sparks(visual, "Midnight fountains", new Vector3(0, RimHeight + .1f, 0), sparks, 2, 100);
            var main = fountains.main;
            main.duration = 10;
            main.startLifetime = Between(.75f, 1.15f);
            main.startSpeed = Between(.15f, .75f);
            main.startSize = Between(.06f, .11f);
            main.startColor = Either("#FFB226", "#FFE0A0");
            main.gravityModifier = .62f;
            var emission = fountains.emission;
            emission.rateOverTime = new ParticleSystem.MinMaxCurve(85, new AnimationCurve(
                new Keyframe(0, 1), new Keyframe(.25f, .8f), new Keyframe(.42f, .35f), new Keyframe(.7f, .35f), new Keyframe(.8f, 1), new Keyframe(1, 0)));
            var shape = Flat(fountains, RimRadius - .05f);
            shape.arcMode = ParticleSystemShapeMultiModeValue.Random;
            shape.arcSpread = 1 / 6f;
            Rise(fountains, 3.1f, 4.1f);
            Fade(fountains, 1, .7f);
            Streaks(fountains, 1.5f, .05f);
            return fountains;
        }

        /// <summary>One shell at a time from around the rim, leaning out past the statue, and what each opens into.</summary>
        private static ParticleSystem Rockets(Transform visual, Material sparks)
        {
            var rockets = Sparks(visual, "Midnight rockets", new Vector3(0, RimHeight + .15f, 0), sparks, 3, Shells.Length);
            var main = rockets.main;
            main.duration = ShowLength;
            // Both are read off at the moment of launch, so each shell gets its own height and colour.
            main.startLifetime = new ParticleSystem.MinMaxCurve(2, new AnimationCurve(Shells.Select(shell => new Keyframe(shell.at / ShowLength, shell.climbs / 2)).ToArray()));
            var colors = new Gradient { mode = GradientMode.Fixed };
            colors.SetKeys(Shells.Select((shell, i) => new GradientColorKey(ColorOf(shell.color), i == Shells.Length - 1 ? 1 : (shell.at + .4f) / ShowLength)).ToArray(),
                new[] { new GradientAlphaKey(1, 0), new GradientAlphaKey(1, 1) });
            main.startColor = new ParticleSystem.MinMaxGradient(colors);
            main.startSpeed = .55f;
            main.startSize = .22f;
            var emission = rockets.emission;
            emission.rateOverTime = 0;
            emission.SetBursts(Shells.Select(shell => new ParticleSystem.Burst(shell.at, 1)).ToArray());
            var shape = Flat(rockets, RimRadius);
            shape.arcMode = ParticleSystemShapeMultiModeValue.Loop;
            shape.arcSpeed = .38f;
            Rise(rockets, Climb, Climb);
            Streaks(rockets, 1.5f, .05f);

            var tails = Thrown(rockets, "Tails", sparks, 4, 40);
            main = tails.main;
            main.startLifetime = Between(.3f, .65f);
            main.startSpeed = Between(.05f, .3f);
            main.startSize = Between(.08f, .14f);
            main.startColor = Either("#FFC257", "#FF8A2B");
            main.gravityModifier = .12f;
            var trailing = tails.emission;
            trailing.rateOverTime = 24;
            Round(tails, .02f);
            Fade(tails, .9f, .3f);
            Streaks(tails, 1, .02f);

            var opens = Thrown(rockets, "Shells", sparks, 5, 140);
            main = opens.main;
            main.startLifetime = Between(1.25f, 1.9f);
            main.startSpeed = Between(8.2f, 9);
            main.startSize = Between(.17f, .26f);
            main.startColor = Either("#FFFFFF", "#D8D8D8");
            main.gravityModifier = .1f;
            Burst(opens, 0, 44);
            Round(opens, .05f);
            Slow(opens, .1f, .5f);
            Fade(opens, 1, .75f);
            Trails(opens, Streaks(opens, 1.3f, .06f), 1, .3f);

            var hearts = Thrown(rockets, "Hearts", sparks, 6, 24);
            main = hearts.main;
            main.startLifetime = Between(.7f, 1.15f);
            main.startSpeed = Between(3, 4);
            main.startSize = Between(.14f, .22f);
            main.startColor = Either("#FFF3DA", "#FFDFA0");
            main.gravityModifier = .06f;
            Burst(hearts, 0, 10);
            Round(hearts, .03f);
            Slow(hearts, .1f, .3f);
            Fade(hearts, 1, .6f);
            Streaks(hearts, 1.2f, .05f);

            var thrown = rockets.subEmitters;
            thrown.enabled = true;
            thrown.AddSubEmitter(tails, ParticleSystemSubEmitterType.Birth, ParticleSystemSubEmitterProperties.InheritNothing);
            thrown.AddSubEmitter(opens, ParticleSystemSubEmitterType.Death, ParticleSystemSubEmitterProperties.InheritColor);
            thrown.AddSubEmitter(hearts, ParticleSystemSubEmitterType.Death, ParticleSystemSubEmitterProperties.InheritNothing);
            return rockets;
        }

        /// <summary>The last one, high under the glass: long gold branches that hang, fall and crackle out.</summary>
        private static ParticleSystem Willow(Transform visual, Material sparks)
        {
            var willow = Sparks(visual, "Midnight willow", new Vector3(0, 12.2f, 0), sparks, 7, 56);
            var main = willow.main;
            main.duration = 1;
            main.startDelay = 8.3f;
            main.startLifetime = Between(1.9f, 2.7f);
            main.startSpeed = Between(8, 11);
            main.startSize = Between(.16f, .24f);
            main.startColor = Either("#FFB226", "#FFD27A");
            main.gravityModifier = .3f;
            Burst(willow, 0, 56);
            Round(willow, .08f);
            Slow(willow, .1f, 1.3f);
            Fade(willow, 1, .85f);
            Trails(willow, Streaks(willow, 1.3f, .05f), 1, .38f);

            var crackle = Thrown(willow, "Crackle", sparks, 8, 90);
            main = crackle.main;
            main.startLifetime = Between(.12f, .4f);
            main.startSpeed = Between(.6f, 1.8f);
            main.startSize = Between(.12f, .22f);
            main.startColor = Either("#FFE9B8", "#FFB226");
            Burst(crackle, 0, 2);
            Round(crackle, .06f);
            Fade(crackle, 1, .5f);
            Streaks(crackle, 1, .03f);
            var thrown = willow.subEmitters;
            thrown.enabled = true;
            // The branches have faded by then, so their colour is not passed on.
            thrown.AddSubEmitter(crackle, ParticleSystemSubEmitterType.Death, ParticleSystemSubEmitterProperties.InheritNothing);
            return willow;
        }

        /// <summary>Gold dust that comes slowly down through the hall, twinkling, and is gone well above anyone's head.</summary>
        private static ParticleSystem Glitter(Transform visual, Material sparks)
        {
            var glitter = Sparks(visual, "Midnight glitter", new Vector3(0, 12.5f, 0), sparks, 9, 80);
            var main = glitter.main;
            main.duration = 4.5f;
            main.startDelay = 4;
            main.startLifetime = Between(2.8f, 3.8f);
            main.startSpeed = 0;
            main.startSize = Between(.07f, .13f);
            main.startColor = Either("#FFB226", "#FFE0A0");
            var emission = glitter.emission;
            emission.rateOverTime = 20;
            var shape = Flat(glitter, 4.6f);
            shape.radiusThickness = 1;
            Rise(glitter, -1.7f, -.9f, .18f);
            var twinkle = glitter.colorOverLifetime;
            twinkle.enabled = true;
            var blink = new Gradient();
            blink.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
                new[] { 0f, 1, .25f, .95f, .2f, .85f, .2f, 0 }.Select((alpha, i) => new GradientAlphaKey(alpha, i / 7f)).ToArray());
            twinkle.color = blink;
            glitter.GetComponent<ParticleSystemRenderer>().renderMode = ParticleSystemRenderMode.Billboard;
            return glitter;
        }

        private static ParticleSystem Sparks(Transform parent, string name, Vector3 at, Material material, uint seed, int most)
        {
            var particle = Child(parent, name, at).gameObject.AddComponent<ParticleSystem>();
            particle.Stop(false, ParticleSystemStopBehavior.StopEmittingAndClear);
            particle.useAutoRandomSeed = false;
            particle.randomSeed = 2027 + seed;
            var main = particle.main;
            main.loop = false;
            main.playOnAwake = false;
            main.maxParticles = most;
            // Looking away must not leave a part of the show behind the rest.
            main.cullingMode = ParticleSystemCullingMode.AlwaysSimulate;
            var renderer = particle.GetComponent<ParticleSystemRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            renderer.lightProbeUsage = LightProbeUsage.Off;
            renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
            return particle;
        }

        /// <summary>Set off by another system's sparks: under it, so that it is not played by itself.</summary>
        private static ParticleSystem Thrown(ParticleSystem by, string name, Material material, uint seed, int most)
        {
            var particle = Sparks(by.transform, by.name + " " + name.ToLowerInvariant(), Vector3.zero, material, seed, most);
            var main = particle.main;
            main.duration = 3;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            return particle;
        }

        private static ParticleSystem.MinMaxCurve Between(float least, float most) => new ParticleSystem.MinMaxCurve(least, most);

        private static ParticleSystem.MinMaxGradient Either(string one, string other) =>
            new ParticleSystem.MinMaxGradient(ColorOf(one), ColorOf(other));

        private static void Burst(ParticleSystem particle, float at, short count)
        {
            var emission = particle.emission;
            emission.rateOverTime = 0;
            emission.SetBursts(new[] { new ParticleSystem.Burst(at, count) });
        }

        /// <summary>From a level ring, outwards.</summary>
        private static ParticleSystem.ShapeModule Flat(ParticleSystem particle, float radius)
        {
            var shape = particle.shape;
            shape.enabled = true;
            shape.shapeType = ParticleSystemShapeType.Circle;
            shape.rotation = new Vector3(-90, 0, 0);
            shape.radius = radius;
            shape.radiusThickness = 0;
            return shape;
        }

        private static void Round(ParticleSystem particle, float radius)
        {
            var shape = particle.shape;
            shape.enabled = true;
            shape.shapeType = ParticleSystemShapeType.Sphere;
            shape.radius = radius;
        }

        /// <summary>Upwards on top of the speed it has. The three axes have to be curves of one kind.</summary>
        private static void Rise(ParticleSystem particle, float least, float most, float drift = 0)
        {
            var velocity = particle.velocityOverLifetime;
            velocity.enabled = true;
            velocity.space = ParticleSystemSimulationSpace.World;
            velocity.x = Between(-drift, drift);
            velocity.y = Between(least, most);
            velocity.z = Between(-drift, drift);
        }

        private static void Slow(ParticleSystem particle, float dampen, float to)
        {
            var limit = particle.limitVelocityOverLifetime;
            limit.enabled = true;
            limit.limit = to;
            limit.dampen = dampen;
        }

        private static void Fade(ParticleSystem particle, float bright, float until)
        {
            var fade = particle.colorOverLifetime;
            fade.enabled = true;
            var gradient = new Gradient();
            gradient.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
                new[] { new GradientAlphaKey(bright, 0), new GradientAlphaKey(bright * .97f, until * .7f), new GradientAlphaKey(bright * .75f, until), new GradientAlphaKey(0, 1) });
            fade.color = gradient;
        }

        /// <summary>For every other spark, a tail that narrows. Tails and sparks are see-through and overlap, so few and fat is cheaper than many.</summary>
        private static void Trails(ParticleSystem particle, ParticleSystemRenderer renderer, float width, float length)
        {
            var trails = particle.trails;
            trails.enabled = true;
            trails.ratio = .5f;
            trails.lifetime = length;
            trails.minVertexDistance = .5f;
            trails.dieWithParticles = true;
            trails.inheritParticleColor = true;
            trails.sizeAffectsWidth = true;
            trails.widthOverTrail = new ParticleSystem.MinMaxCurve(width, AnimationCurve.Linear(0, 1, 1, .15f));
            trails.colorOverTrail = new Color(1, 1, 1, .85f);
            renderer.trailMaterial = renderer.sharedMaterial;
        }

        private static ParticleSystemRenderer Streaks(ParticleSystem particle, float length, float bySpeed)
        {
            var renderer = particle.GetComponent<ParticleSystemRenderer>();
            renderer.renderMode = ParticleSystemRenderMode.Stretch;
            renderer.lengthScale = length;
            renderer.velocityScale = bySpeed;
            return renderer;
        }
    }
}
