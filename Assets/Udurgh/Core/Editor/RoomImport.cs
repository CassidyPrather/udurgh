using System.IO;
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

        // What headsets and phones get of a lightmap, light and directions, and of the bumps on a surface. ASTC_6x6 and
        // ASTC_10x10 at twice the size is what they were: write that here to have it back, then import them again.
        private const TextureImporterFormat Lightmap = TextureImporterFormat.ASTC_8x8, Bumps = TextureImporterFormat.ASTC_8x8;
        private const int BumpsHalved = 1;

        /// <summary>Whether it is this script that says how large a texture is.</summary>
        public static bool Sized(string path) =>
            path.StartsWith(Root) && !path.StartsWith(Root + "World/") && !path.Contains("/Building/") && AssetImporter.GetAtPath(path) is TextureImporter t
            && System.Array.IndexOf(AssetDatabase.GetLabels(t), "hands-off") < 0;

        private static TextureImporterPlatformSettings Phone(string platform, string name, int size)
        {
            bool normal = name.EndsWith("_n");
            int most = size > 1024 ? 1024 : 512;
            return new TextureImporterPlatformSettings
            {
                name = platform, overridden = true, maxTextureSize = normal ? most >> BumpsHalved : most,
                format = normal ? Bumps : TextureImporterFormat.ASTC_8x8,
            };
        }

        private static TextureImporterPlatformSettings PhoneBaked(string platform, string name)
        {
            bool light = name.EndsWith("_comp_light"), way = name.EndsWith("_comp_dir");
            return new TextureImporterPlatformSettings
            {
                name = platform, overridden = true, maxTextureSize = light ? 2048 : way ? 1024 : 256, format = light || way ? Lightmap : TextureImporterFormat.Automatic,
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
                    if (!name.EndsWith("_comp_light") && !name.EndsWith("_comp_dir")) continue;
                    wanted = PhoneBaked("Android", name);
                }
                else if (Sized(path)) wanted = Phone("Android", name, texture.maxTextureSize);
                else continue;
                var now = texture.GetPlatformTextureSettings("Android");
                if (now.overridden && now.maxTextureSize == wanted.maxTextureSize && now.format == wanted.format) continue;
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
                many++;
            }
            Debug.Log($"[Udurgh] imported {many} textures again");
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
            // Somebody's photographs: Pictures frames them. They may be any shape and called anything.
            bool photo = assetPath.StartsWith(Pictures.Folder);
            if (photo)
            {
                texture.textureType = TextureImporterType.Default;
                texture.wrapMode = TextureWrapMode.Clamp;
                texture.textureCompression = TextureImporterCompression.Compressed;
                texture.crunchedCompression = true;
                texture.compressionQuality = 80;
            }
            int size = !photo && (name.EndsWith("_big") || name.EndsWith("_big_x")) ? 2048 : 1024;
            texture.maxTextureSize = size;
            // Those can download 100 MB of world and no more, so that everybody's room fits these are a little soft.
            foreach (string platform in new[] { "Android", "iPhone" })
                texture.SetPlatformTextureSettings(Phone(platform, name, size));
        }

        // What the bake wrote is light and directions, not pictures: as pictures it is far too bright on a phone.
        private void Baked()
        {
            var texture = (TextureImporter)assetImporter;
            string name = Path.GetFileNameWithoutExtension(assetPath);
            bool light = name.EndsWith("_comp_light"), way = name.EndsWith("_comp_dir");
            if (light || way)
            {
                texture.textureType = light ? TextureImporterType.Lightmap : TextureImporterType.DirectionalLightmap;
                texture.mipmapEnabled = true;
                texture.streamingMipmaps = true;
                texture.anisoLevel = 3;
                texture.wrapMode = TextureWrapMode.Clamp;
                texture.filterMode = FilterMode.Bilinear;
                texture.maxTextureSize = 4096;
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
        }
    }
}
