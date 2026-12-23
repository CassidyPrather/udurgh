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
            int size = name.EndsWith("_big") || name.EndsWith("_big_x") ? 2048 : 1024;
            texture.maxTextureSize = size;
            foreach (string platform in new[] { "Android", "iPhone" })
                texture.SetPlatformTextureSettings(new TextureImporterPlatformSettings
                {
                    name = platform, overridden = true, maxTextureSize = size > 1024 ? 1024 : 512,
                    format = normal ? TextureImporterFormat.ASTC_5x5 : TextureImporterFormat.ASTC_6x6,
                });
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
