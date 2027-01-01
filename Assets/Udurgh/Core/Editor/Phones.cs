using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using Unity.Collections;
using Unity.Collections.LowLevel.Unsafe;
using UnityEditor;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// What a build for headsets and phones does that one for a PC does not, or does with finer numbers. Each has a switch: write
    /// false, and no build does it. Lesser.cs and Slim.cs do the work, on the copy of the scene that is being built.
    /// Textures and sounds are smaller there too, which is up to RoomImport.cs.
    /// </summary>
    public static class Phones
    {
        /// <summary>Fewer triangles, where nobody could tell. Lighter.cs says how far that goes.</summary>
        public static bool FewerTriangles = true;
        /// <summary>Meshes that stand alone, in plain rounded numbers and without what no shader reads.</summary>
        public static bool PlainMeshes = true;
        /// <summary>The same for those that Unity joined.</summary>
        public static bool PlainJoined = true;
        /// <summary>Fewer triangles in what is solid.</summary>
        public static bool FewerSolid = true;
        /// <summary>The light of what moves, in steps of a thousandth.</summary>
        public static bool RoundLight = true;
        public static bool RoundProbes = true;
        /// <summary>The part of a doorway's picture that is behind whoever looks.</summary>
        public static bool BlankDoorways = true;
        /// <summary>No normal map where the bumps are too slight to be seen.</summary>
        public static bool FlatRelief = true;

        /// <summary>Whether the project is set to build for one. Any thread may ask.</summary>
        public static bool Here { get; private set; }

        // Another platform loads the scripts again. A build asks once more, to be sure.
        [InitializeOnLoadMethod]
        public static void Look() => Here = EditorUserBuildSettings.activeBuildTarget == BuildTarget.Android || EditorUserBuildSettings.activeBuildTarget == BuildTarget.iOS;

        private static readonly List<string> Rows = new List<string>();

        private static readonly List<string> Lines = new List<string>();

        public static void Begin() { Rows.Clear(); Lines.Clear(); }

        /// <summary>Lines for under the table.</summary>
        public static void Say(IEnumerable<string> more) => Lines.AddRange(more);

        /// <summary>A row of the table: megabytes in memory, and about what is left of them in a download.</summary>
        public static void Tell(string what, int count, double memoryBefore, double memoryAfter, double packedBefore, double packedAfter, string more = "") =>
            Rows.Add($"{what,-30}{count,6}  {memoryBefore / 1e6,7:0.0} -> {memoryAfter / 1e6,6:0.0}  {packedBefore / 1e6,7:0.0} -> {packedAfter / 1e6,6:0.0}  {more}".TrimEnd());

        public static void End()
        {
            if (Rows.Count == 0) return;
            Debug.Log($"[Udurgh] smaller, in MB\n{"",-30}{"many",6}  {"in memory",-17}  {"to download, about",-17}\n" + string.Join("\n", Rows.Concat(Lines)));
            Rows.Clear();
            Lines.Clear();
        }

        /// <summary>About what is left of this in a download. That uses something better, so it is less in the end.</summary>
        public static long Packed(byte[] all)
        {
            using (var to = new MemoryStream())
            {
                using (var zip = new DeflateStream(to, System.IO.Compression.CompressionLevel.Fastest, true)) zip.Write(all, 0, all.Length);
                return to.Length;
            }
        }

        public static byte[] Bytes(float[] all) { var to = new byte[all.Length * 4]; System.Buffer.BlockCopy(all, 0, to, 0, to.Length); return to; }

        public static long Packed<T>(NativeArray<T> all) where T : struct => Packed(all.Reinterpret<byte>(UnsafeUtility.SizeOf<T>()).ToArray());
    }
}
