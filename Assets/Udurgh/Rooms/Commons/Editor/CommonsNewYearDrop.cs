using System;
using UdonSharpEditor;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Udurgh.Editor
{
    /// <summary>The ball that comes down at midnight, and what the metal and glass round it are made of.</summary>
    public static partial class CommonsNewYear
    {
        // Heights are from the centerpiece's own foot, 0.4475 m up in the world.
        private const float RimRadius = 1.13f, RimHeight = 2.17f;
        private const float BallRadius = .55f, BallTop = 12.3f, BallBottom = 4.4f;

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
