using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEngine;
using VRCLightVolumes;

namespace Udurgh.Editor
{
    /// <summary>
    /// The light in the air of a room takes a quarter of a final bake and half of a quick one. The rooms stand too far apart
    /// for one to light another, so a room that is as it was at the last final bake keeps the air it was given then. The
    /// commons is baked each time: what stands in it and at its doors comes from elsewhere.
    /// </summary>
    public static class KeptAir
    {
        private const string Folder = "Assets/Udurgh/World/LosPetitUsagi/VRCLightVolumes/";
        private const string Book = Folder + "kept.json";

        private static JObject Read() => File.Exists(Book) ? JObject.Parse(File.ReadAllText(Book)) : new JObject();

        private static IEnumerable<(Room, LightVolumeInstance)> Rooms()
        {
            foreach (var volume in Object.FindObjectsOfType<LightVolumeInstance>(true))
            {
                Room room = Object.FindObjectsOfType<Room>(true).FirstOrDefault(r => volume.name == "Light volume " + r.id);
                if (room != null) yield return (room, volume);
            }
        }

        /// <summary>Before a bake: gives every room that has not changed its old air, and bakes the rest. Returns how many kept it.</summary>
        public static int Reuse()
        {
            JObject book = Read();
            int kept = 0;
            foreach (var (room, volume) in Rooms())
            {
                var air = Enumerable.Range(0, 3).Select(i => AssetDatabase.LoadAssetAtPath<Texture3D>($"{Folder}Temp/{volume.name}_{i}.asset")).ToArray();
                bool same = room.id != "Commons" && (string)book[room.id] == Print(room, volume)
                    && air.All(t => t != null && new Vector3Int(t.width, t.height, t.depth) == volume.Resolution);
                volume.Bake = !same;
                if (same)
                {
                    kept++;
                    volume.Texture0 = air[0];
                    volume.Texture1 = air[1];
                    volume.Texture2 = air[2];
                    volume.InvBakedRotation = Quaternion.Inverse(LightVolumeTools.GetRotation(volume));
                }
                Udon.Apply(volume);
            }
            Debug.Log($"[Udurgh] {kept} rooms keep the air of an earlier bake");
            return kept;
        }

        /// <summary>After a bake: notes what each room was like. A quick bake's air is not worth keeping.</summary>
        public static void Remember(bool final)
        {
            JObject book = Read();
            foreach (var (room, volume) in Rooms().Where(r => r.Item2.Bake))
            {
                if (final) book[room.id] = Print(room, volume);
                else book.Remove(room.id);
            }
            Directory.CreateDirectory(Folder);
            File.WriteAllText(Book, book.ToString());
            AssetDatabase.ImportAsset(Book);
        }

        /// <summary>Everything about a room that its light depends on.</summary>
        public static string Print(Room room, LightVolumeInstance volume)
        {
            var all = new List<string>();
            var hashes = new Dictionary<string, string>();
            string Asset(Object o)
            {
                string path = AssetDatabase.GetAssetPath(o);
                if (string.IsNullOrEmpty(path)) return o == null ? "none" : o.name;
                if (!hashes.TryGetValue(path, out string hash)) hashes[path] = hash = AssetDatabase.GetAssetDependencyHash(path).ToString();
                return path + hash + o.name;
            }
            string At(Transform t)
            {
                Matrix4x4 m = room.transform.worldToLocalMatrix * t.localToWorldMatrix;
                return string.Join(",", Enumerable.Range(0, 16).Select(i => m[i].ToString("0.000")));
            }
            foreach (var r in room.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (!GameObjectUtility.AreStaticEditorFlagsSet(r.gameObject, StaticEditorFlags.ContributeGI) || !r.TryGetComponent(out MeshFilter f)) continue;
                all.Add($"{Asset(f.sharedMesh)}|{At(r.transform)}|{r.receiveGI}|{r.shadowCastingMode}|{string.Join("+", r.sharedMaterials.Select(Asset))}");
            }
            foreach (var l in room.GetComponentsInChildren<Light>(true))
                if (l.lightmapBakeType != LightmapBakeType.Realtime)
                    all.Add($"{l.type}|{At(l.transform)}|{l.color}|{l.intensity}|{l.range}|{l.spotAngle}|{l.innerSpotAngle}|{l.areaSize}|{l.bounceIntensity}|{l.shadows}|{l.shadowRadius}|{l.enabled}|{Asset(l.cookie)}");
            all.Sort(System.StringComparer.Ordinal);
            all.Add($"{volume.Resolution}|{volume.transform.lossyScale:0.000}|{At(volume.transform)}");
            using var sum = System.Security.Cryptography.MD5.Create();
            return System.BitConverter.ToString(sum.ComputeHash(Encoding.UTF8.GetBytes(string.Join("\n", all)))).Replace("-", "");
        }
    }
}
