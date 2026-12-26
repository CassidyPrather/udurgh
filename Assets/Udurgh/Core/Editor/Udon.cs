using System;
using System.Collections.Generic;
using UdonSharp;
using UdonSharp.Compiler;
using UdonSharpEditor;
using UnityEditor;
using UnityEngine;
using VRC.Udon;

namespace Udurgh.Editor
{
    /// <summary>What the room builder needs from UdonSharp: programs for scripts, and scripts on objects.</summary>
    public static class Udon
    {
        /// <summary>Makes the program asset beside every UdonSharp script that has none.</summary>
        [MenuItem("Udurgh/Advanced/Make missing Udon programs")]
        public static void MakePrograms()
        {
            bool made = false;
            foreach (string guid in AssetDatabase.FindAssets("t:MonoScript", new[] { "Assets/Udurgh" }))
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                var script = AssetDatabase.LoadAssetAtPath<MonoScript>(path);
                Type type = script == null ? null : script.GetClass();
                if (type == null || type.IsAbstract || !typeof(UdonSharpBehaviour).IsAssignableFrom(type)) continue;
                string programPath = path.Substring(0, path.Length - 3) + ".asset";
                if (AssetDatabase.LoadAssetAtPath<UdonSharpProgramAsset>(programPath) != null) continue;
                var program = ScriptableObject.CreateInstance<UdonSharpProgramAsset>();
                program.sourceCsScript = script;
                AssetDatabase.CreateAsset(program, programPath);
                program.ScriptVersion = UdonSharpProgramVersion.CurrentVersion;
                EditorUtility.SetDirty(program);
                made = true;
            }
            // With nobody at the editor nothing else compiles them before the rooms are built.
            if (!made && !Application.isBatchMode) return;
            AssetDatabase.SaveAssets();
            UdonSharpEditorUtility.ResetAssemblyCaches();
            UdonSharpCompilerV1.CompileSync(new UdonSharpCompileOptions { IsEditorBuild = true });
        }

        public static T Add<T>(GameObject target, Action<T> set = null, string interact = null, float reach = 2f) where T : UdonSharpBehaviour
        {
            T behaviour = target.GetComponent<T>();
            if (behaviour == null) behaviour = target.AddUdonSharpComponent<T>();
            set?.Invoke(behaviour);
            Apply(behaviour, interact, reach);
            return behaviour;
        }

        /// <summary>Copies the fields into the UdonBehaviour, which is what the world runs on.</summary>
        public static void Apply(UdonSharpBehaviour behaviour, string interact = null, float reach = 2f)
        {
            UdonSharpEditorUtility.CopyProxyToUdon(behaviour);
            UdonBehaviour backing = UdonSharpEditorUtility.GetBackingUdonBehaviour(behaviour);
            if (interact != null)
            {
                backing.InteractionText = interact;
                backing.proximity = reach;
            }
            if (backing.programSource is UdonSharpProgramAsset program)
            {
                if (program.behaviourSyncMode == BehaviourSyncMode.Manual) backing.SyncMethod = VRC.SDKBase.Networking.SyncType.Manual;
                else if (program.behaviourSyncMode == BehaviourSyncMode.None) backing.SyncMethod = VRC.SDKBase.Networking.SyncType.None;
            }
            EditorUtility.SetDirty(behaviour);
            EditorUtility.SetDirty(backing);
        }

        public static bool Synced(Type type)
        {
            var mode = (UdonBehaviourSyncModeAttribute)Attribute.GetCustomAttribute(type, typeof(UdonBehaviourSyncModeAttribute));
            return mode != null && mode.behaviourSyncMode != BehaviourSyncMode.None;
        }
    }
}
