using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using UnityEditor;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// Import settings by where a file is, so nobody has to set them by hand and no two people set
    /// them differently. A file whose settings were changed on purpose carries the label "hands-off".
    /// </summary>
    public class RoomImport : AssetPostprocessor
    {
        private const string Root = "Assets/Udurgh/";

        private bool Ours => assetPath.StartsWith(Root) && System.Array.IndexOf(AssetDatabase.GetLabels(assetImporter), "hands-off") < 0 && !assetPath.Contains("/Building/");

        // What headsets and phones get of a lightmap, light and directions, of the bumps on a surface, and of the colour of
        // one. The larger the block, the fewer the bytes. Import them again after a change.
        private const TextureImporterFormat Lightmap = TextureImporterFormat.ASTC_8x8, Bumps = TextureImporterFormat.ASTC_10x10, Colour = TextureImporterFormat.ASTC_10x10;
        private const int BumpsHalved = 1;
        // In decibels: colour that is this near to what it was after it was made half as large and large again is only kept half
        // as large, and one that is further off than the other is a pattern with hard edges, for which large blocks are too coarse.
        private const float Soft = 34, Hard = 24;
        // People go up to these and look.
        private static readonly string[] Looked = { "group_art_c" };
        // Sounds: how good, from 0 to 1, and how many samples in a second of what goes on and on. Below 8 KB one is unpacked.
        private const float PhoneLoop = 0.2f, PhoneSound = 0.4f;
        private const uint PhoneRate = 22050;
        private const long Short = 8000;

        private static Dictionary<string, string> _soft;

        /// <summary>The size that scripts/soft-textures.py found will do. 0 if all of it is needed, or if the file has changed since.</summary>
        private static int Small(string path)
        {
            if (_soft == null)
            {
                const string list = Root + "Core/Editor/soft.json";
                _soft = File.Exists(list) ? JsonConvert.DeserializeObject<Dictionary<string, string>>(File.ReadAllText(list)) : new Dictionary<string, string>();
            }
            if (!_soft.TryGetValue(path.Substring(Root.Length), out string was)) return 0;
            using (var md5 = System.Security.Cryptography.MD5.Create()) return System.BitConverter.ToString(md5.ComputeHash(File.ReadAllBytes(path))).Replace("-", "").ToLowerInvariant() == was.Split(' ')[1] ? int.Parse(was.Split(' ')[0]) : 0;
        }

        /// <summary>Import again each texture that is not at the size the list says, after scripts/soft-textures.py.</summary>
        [MenuItem("Udurgh/Advanced/Import again what is soft")]
        public static string Soften()
        {
            _soft = null;
            int many = 0;
            foreach (string path in AssetDatabase.FindAssets("t:Texture", new[] { Root.TrimEnd('/') }).Select(AssetDatabase.GUIDToAssetPath).Distinct())
            {
                if (!Sized(path)) continue;
                var texture = (TextureImporter)AssetImporter.GetAtPath(path);
                int small = Small(path);
                if (texture.GetPlatformTextureSettings("Standalone").maxTextureSize == (small > 0 ? small : texture.maxTextureSize)) continue;
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
                many++;
            }
            string said = $"{many} textures came in again, {_soft.Count} are at half their size";
            Debug.Log("[Udurgh] " + said);
            return said;
        }

        /// <summary>Whether it is this script that says how large a texture is.</summary>
        public static bool Sized(string path) =>
            path.StartsWith(Root) && !path.StartsWith(Root + "World/") && !path.Contains("/Building/") && AssetImporter.GetAtPath(path) is TextureImporter t
            && System.Array.IndexOf(AssetDatabase.GetLabels(t), "hands-off") < 0;

        private static TextureImporterPlatformSettings Phone(string platform, string path, int size)
        {
            string name = Path.GetFileNameWithoutExtension(path);
            int most = size > 1024 ? 1024 : 512;
            var format = TextureImporterFormat.ASTC_8x8;
            if (name.EndsWith("_n")) { most >>= BumpsHalved; format = Bumps; }
            // Pictures, writing and what is cut out stay as they are.
            else if ((name.EndsWith("_c") || name.EndsWith("_big")) && System.Array.IndexOf(Looked, name) < 0)
            {
                float left = Halved(path, most, out int size0);
                if (left >= Soft) most = Mathf.NextPowerOfTwo(Mathf.Min(most, size0)) / 2;
                else if (left >= Hard) format = Colour;
            }
            return new TextureImporterPlatformSettings { name = platform, overridden = true, maxTextureSize = Mathf.Max(32, most), format = format };
        }

        // What is left of a texture that was made half as large and large again, in decibels.
        private static float Halved(string path, int most, out int size)
        {
            size = most;
            if (!path.EndsWith(".png") && !path.EndsWith(".jpg")) return Hard;
            var picture = new Texture2D(2, 2, TextureFormat.RGBA32, false, true);
            try
            {
                if (!picture.LoadImage(File.ReadAllBytes(path))) return Hard;
                Color32[] all = picture.GetPixels32();
                int w = picture.width, h = picture.height, step = Mathf.Max(1, (Mathf.Max(w, h) + most - 1) / most);
                size = Mathf.Max(w, h) / step;
                int nx = w / step, ny = h / step;
                if (nx < 4 || ny < 4) return Hard;
                var full = new Vector3[nx * ny];
                for (int y = 0; y < ny; y++)
                    for (int x = 0; x < nx; x++)
                    {
                        Vector3 sum = Vector3.zero;
                        for (int j = 0; j < step; j++)
                            for (int i = 0; i < step; i++) { Color32 c = all[(y * step + j) * w + x * step + i]; sum += new Vector3(c.r, c.g, c.b); }
                        full[y * nx + x] = sum / (step * step);
                    }
                int hx = nx / 2, hy = ny / 2;
                var half = new Vector3[hx * hy];
                for (int y = 0; y < hy; y++)
                    for (int x = 0; x < hx; x++) half[y * hx + x] = (full[y * 2 * nx + x * 2] + full[y * 2 * nx + x * 2 + 1] + full[(y * 2 + 1) * nx + x * 2] + full[(y * 2 + 1) * nx + x * 2 + 1]) / 4;
                double off = 0;
                for (int y = 0; y < hy * 2; y++)
                    for (int x = 0; x < hx * 2; x++)
                    {
                        // Between the four nearest, round the edge.
                        float u = (x + 0.5f) / 2 - 0.5f + hx, v = (y + 0.5f) / 2 - 0.5f + hy;
                        int x0 = (int)u, y0 = (int)v;
                        Vector3 At(int i, int j) => half[j % hy * hx + i % hx];
                        Vector3 back = Vector3.Lerp(Vector3.Lerp(At(x0, y0), At(x0 + 1, y0), u - x0), Vector3.Lerp(At(x0, y0 + 1), At(x0 + 1, y0 + 1), u - x0), v - y0);
                        off += (back - full[y * nx + x]).sqrMagnitude / 3;
                    }
                off /= hx * hy * 4;
                return off < 1e-6 ? 99 : 10 * Mathf.Log10((float)(255 * 255 / off));
            }
            finally { Object.DestroyImmediate(picture); }
        }

        // Unity's bake names them the first way, and Glim's the second. Glim puts on one large sheet what Unity puts on four.
        private static bool Light(string name) => name.StartsWith("Lightmap-") && (name.EndsWith("_comp_light") || name.EndsWith("_Diffuse"));
        private static bool Way(string name) => name.StartsWith("Lightmap-") && (name.EndsWith("_comp_dir") || name.EndsWith("_Directional"));

        private static TextureImporterPlatformSettings PhoneBaked(string platform, string name)
        {
            bool light = Light(name), way = Way(name);
            return new TextureImporterPlatformSettings
            {
                name = platform, overridden = true, maxTextureSize = (light ? 2048 : way ? 1024 : 256) * (name.EndsWith("_Diffuse") || name.EndsWith("_Directional") ? 2 : 1), format = light && name.EndsWith("_Diffuse") ? TextureImporterFormat.ASTC_6x6 : light || way ? Lightmap : TextureImporterFormat.Automatic,
                // Of what a surface reflects Unity has to choose the format, since that says how bright it is. This makes the blocks larger.
                textureCompression = light || way ? TextureImporterCompression.Compressed : TextureImporterCompression.CompressedLQ,
            };
        }

        /// <summary>Unity imports nothing again because this script has changed. This does, and only what is not as it says.</summary>
        [MenuItem("Udurgh/Advanced/Import again what phones read")]
        public static void Again()
        {
            int many = 0;
            foreach (string guid in AssetDatabase.FindAssets("t:Texture", new[] { Root.TrimEnd('/') }))
            {
                string path = AssetDatabase.GUIDToAssetPath(guid), name = Path.GetFileNameWithoutExtension(path);
                if (!(AssetImporter.GetAtPath(path) is TextureImporter texture)) continue;
                TextureImporterPlatformSettings wanted;
                if (path.StartsWith(Root + "World/"))
                {
                    if (!Light(name) && !Way(name) && !name.StartsWith("ReflectionProbe")) continue;
                    wanted = PhoneBaked("Android", name);
                }
                else if (Sized(path)) wanted = Phone("Android", path, texture.maxTextureSize);
                else continue;
                var now = texture.GetPlatformTextureSettings("Android");
                if (now.overridden && now.maxTextureSize == wanted.maxTextureSize && now.format == wanted.format
                    && (wanted.format != TextureImporterFormat.Automatic || now.textureCompression == wanted.textureCompression)) continue;
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
                many++;
            }
            int sounds = 0;
            foreach (string guid in AssetDatabase.FindAssets("t:AudioClip", new[] { Root.TrimEnd('/') }))
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                if (!(AssetImporter.GetAtPath(path) is AudioImporter audio) || path.Contains("/Building/") || System.Array.IndexOf(AssetDatabase.GetLabels(audio), "hands-off") >= 0) continue;
                var wanted = PhoneAudio(path, audio.defaultSampleSettings);
                var now = audio.GetOverrideSampleSettings("Android");
                if (audio.ContainsSampleSettingsOverride("Android") && now.loadType == wanted.loadType && Mathf.Abs(now.quality - wanted.quality) < 0.005f
                    && now.sampleRateSetting == wanted.sampleRateSetting && now.sampleRateOverride == wanted.sampleRateOverride) continue;
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
                sounds++;
            }
            Debug.Log($"[Udurgh] imported {many} textures and {sounds} sounds again");
        }

        private void OnPreprocessModel()
        {
            if (!Ours) return;
            var model = (ModelImporter)assetImporter;
            model.importCameras = model.importLights = model.importAnimation = model.importBlendShapes = false;
            model.animationType = ModelImporterAnimationType.None;
            model.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            model.importNormals = ModelImporterNormals.Import;
            model.importTangents = ModelImporterTangents.CalculateMikk;
            model.generateSecondaryUV = true;
            model.secondaryUVMarginMethod = ModelImporterSecondaryUVMarginMethod.Calculate;
            model.secondaryUVMinLightmapResolution = 12;
            model.secondaryUVMinObjectScale = 1;
            model.isReadable = false;
            model.meshCompression = ModelImporterMeshCompression.Low;
        }

        private void OnPreprocessTexture()
        {
            if (assetPath.StartsWith(Root + "World/")) { Baked(); return; }
            if (!Ours) return;
            var texture = (TextureImporter)assetImporter;
            string name = Path.GetFileNameWithoutExtension(assetPath);
            bool normal = name.EndsWith("_n");
            texture.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            texture.mipmapEnabled = true;
            texture.streamingMipmaps = true;
            texture.anisoLevel = 4;
            texture.wrapMode = name.EndsWith("_x") ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
            // A pixel-art texture ends in _px and keeps its corners.
            texture.filterMode = name.EndsWith("_px") ? FilterMode.Point : FilterMode.Trilinear;
            if (name.EndsWith("_cut"))
            {
                // Or leaves thin out to nothing a few metres away.
                texture.alphaIsTransparency = true;
                texture.mipMapsPreserveCoverage = true;
                texture.alphaTestReferenceValue = 0.5f;
            }
            int size = (name.EndsWith("_big") || name.EndsWith("_big_x")) ? 2048 : 1024;
            texture.maxTextureSize = size;
            // What looks the same at half its size comes in at that.
            int soft = Small(assetPath);
            // Crunched, it takes half the room in a download and as much as ever in memory. It takes Unity a few seconds, once.
            texture.SetPlatformTextureSettings(new TextureImporterPlatformSettings
            {
                name = "Standalone", overridden = true, maxTextureSize = soft > 0 ? soft : size, format = TextureImporterFormat.Automatic,
                textureCompression = texture.textureCompression, crunchedCompression = true, compressionQuality = 100
            });
            // Those can download 100 MB of world and no more, so that everybody's room fits these are a little soft.
            var phone = Phone("Android", assetPath, size);
            texture.SetPlatformTextureSettings(phone);
            phone.name = "iPhone";
            texture.SetPlatformTextureSettings(phone);
        }

        // What the bake wrote is light and directions, not pictures: as pictures it is far too bright on a phone.
        private void Baked()
        {
            var texture = (TextureImporter)assetImporter;
            string name = Path.GetFileNameWithoutExtension(assetPath);
            bool light = Light(name), way = Way(name);
            if (light || way)
            {
                texture.textureType = light ? TextureImporterType.Lightmap : TextureImporterType.DirectionalLightmap;
                texture.mipmapEnabled = true;
                texture.streamingMipmaps = true;
                texture.anisoLevel = 3;
                texture.wrapMode = TextureWrapMode.Clamp;
                texture.filterMode = FilterMode.Bilinear;
                texture.maxTextureSize = 4096;
                // Glim lays parts so close that many a compressed block has two in it, and one stains the other: pink on
                // the lobby's floor, and green on a white wall. So a PC gets the colours as they are, for 64 MB more.
                if (name.EndsWith("_Diffuse"))
                    texture.SetPlatformTextureSettings(new TextureImporterPlatformSettings { name = "Standalone", overridden = true, maxTextureSize = 4096, format = TextureImporterFormat.RGB9E5 });
            }
            else if (!name.StartsWith("ReflectionProbe")) return;
            foreach (string platform in new[] { "Android", "iPhone" })
                texture.SetPlatformTextureSettings(PhoneBaked(platform, name));
        }

        private void OnPreprocessAudio()
        {
            if (!Ours) return;
            var audio = (AudioImporter)assetImporter;
            bool loop = Path.GetFileName(assetPath).StartsWith("loop_");
            audio.forceToMono = true;
            audio.loadInBackground = true;
            var settings = audio.defaultSampleSettings;
            settings.loadType = loop ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
            settings.compressionFormat = AudioCompressionFormat.Vorbis;
            settings.quality = loop ? 0.45f : 0.6f;
            audio.defaultSampleSettings = settings;
            foreach (string platform in new[] { "Android", "iOS" }) audio.SetOverrideSampleSettings(platform, PhoneAudio(assetPath, settings));
        }

        // Wind and water have little above 11 kHz that a headset's speakers would give. Unpacked, the others took more memory than all the loops.
        private static AudioImporterSampleSettings PhoneAudio(string path, AudioImporterSampleSettings settings)
        {
            bool loop = Path.GetFileName(path).StartsWith("loop_");
            settings.compressionFormat = AudioCompressionFormat.Vorbis;
            settings.quality = loop ? PhoneLoop : PhoneSound;
            settings.loadType = !loop && new FileInfo(path).Length < Short ? AudioClipLoadType.DecompressOnLoad : AudioClipLoadType.CompressedInMemory;
            settings.sampleRateSetting = loop ? AudioSampleRateSetting.OverrideSampleRate : AudioSampleRateSetting.PreserveSampleRate;
            if (loop) settings.sampleRateOverride = PhoneRate;
            return settings;
        }
    }
}
