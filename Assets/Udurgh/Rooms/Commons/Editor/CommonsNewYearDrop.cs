using System;
using UdonSharpEditor;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Udurgh.Editor
{
    /// <summary>The balls that come down, one at each midnight, and what the metal and glass round them are made of.</summary>
    public static partial class CommonsNewYear
    {
        // Heights are from the centerpiece's own foot, 0.4475 m up in the world.
        private const float RimRadius = 1.13f, RimHeight = 2.17f;
        private const float BallTop = 12.3f, BallBottom = 4.42f;

        /// <summary>Round the pedestal in the order in which it gets late. The part of each ball, and the colour of its words, which is the ball's.</summary>
        private static readonly (string name, string word, int after, string ball, string color)[] Zones =
        {
            ("EASTERN", "MIDNIGHT EST", 5, "ball_eastern", "#F1CA92"),
            ("CENTRAL", "MIDNIGHT CST", 6, "ball_central", "#93E6CC"),
            ("PACIFIC", "MIDNIGHT PST", 8, "ball_pacific", "#FFA391"),
        };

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

        /// <summary>Petrol enamel as deep, polished glass. The boards behind the clocks keep the enamel.</summary>
        private static Material PetrolGlass()
        {
            Material glass = Mochie("Petrol glass", "#1D5870", .965f, .42f, "#04141C");
            glass.SetFloat("_ReflectionStrength", 2.2f);
            glass.SetFloat("_FresnelStrength", 1.6f);
            EditorUtility.SetDirty(glass);
            return glass;
        }

        /// <summary>Only the running copies are told other midnights. What is saved keeps the real ones.</summary>
        [MenuItem("Udurgh/Advanced/Preview the New Year ball drop (in Play Mode)")]
        public static void PreviewDrop()
        {
            var timers = Object.FindObjectsOfType<CommonsNewYearCountdown>(true);
            if (timers.Length == 0) throw new InvalidOperationException("There is no New Year centerpiece in this scene.");
            foreach (var timer in timers)
            {
                var running = UdonSharpEditorUtility.GetBackingUdonBehaviour(timer);
                running.SetProgramVariable("_midnightUtc", DateTime.UtcNow.AddSeconds(70 + 25 * Array.FindIndex(Zones, zone => zone.after == timer.hoursAfterUtc)));
                running.SetProgramVariable("_lastSecondsLeft", -1);
                running.SetProgramVariable("_celebrated", false);
                running.SetProgramVariable("_nextTextUpdate", 0f);
            }
            Debug.Log("[Udurgh] The first ball starts down in ten seconds. Its midnight is in seventy, and the others' 25 seconds after each other.");
        }

        [MenuItem("Udurgh/Advanced/Preview the New Year ball drop (in Play Mode)", true)]
        private static bool CanPreviewDrop() => Application.isPlaying;
    }
}
