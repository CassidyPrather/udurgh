using System.Collections.Generic;
using System.Globalization;
using System.IO;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// Finds or makes the materials a rig names. Shared ones win; a room's own are made in its
    /// Generated/Materials from the rig's description, and one that a person has since changed is
    /// left as they left it (the last description is kept in its .meta, which is how it can tell).
    /// </summary>
    public static class RigMaterials
    {
        public const string Shared = "Assets/Udurgh/Shared/Materials/";
        private const string Textures = "Assets/Udurgh/Shared/Textures/";

        public static Material Get(string name, JObject spec, string folder, bool palette = false)
        {
            var shared = palette ? null : AssetDatabase.LoadAssetAtPath<Material>(Shared + name + ".mat");
            if (shared != null) return shared;
            string path = folder + "/Materials/" + name + ".mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (spec == null) return material;

            string described = Hash128.Compute(spec.ToString(Newtonsoft.Json.Formatting.None) + " 3").ToString();
            if (material != null)
            {
                string[] was = AssetImporter.GetAtPath(path).userData.Split(' ');
                bool touched = was.Length == 2 && was[1] != State(path);
                // Made while its shader did not compile, a material keeps none of what it was told.
                bool lost = spec["tex"] != null && material.HasProperty("_MainTex") && material.GetTexture("_MainTex") == null
                    && (Texture((string)spec["tex"] + "_c", folder) ?? Texture((string)spec["tex"], folder)) != null;
                if (touched || (was.Length == 2 && was[0] == described && !lost)) return material;
            }
            bool isNew = material == null;
            if (isNew) material = new Material(Shader.Find("Udurgh/Surface"));
            Describe(material, name, spec, folder);
            if (isNew)
            {
                Directory.CreateDirectory(folder + "/Materials");
                AssetDatabase.CreateAsset(material, path);
            }
            else EditorUtility.SetDirty(material);
            AssetDatabase.SaveAssetIfDirty(material);
            var importer = AssetImporter.GetAtPath(path);
            importer.userData = described + " " + State(path);
            importer.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Material>(path);
        }

        /// <summary>The file, not the object: the object is full of numbers that are different every time the editor starts.</summary>
        private static string State(string path) => Hash128.Compute(File.ReadAllText(path).Replace("\r", "")).ToString();

        public static Color Colour(JToken t, float alpha = 1)
        {
            if (t == null) return Color.white;
            if (t.Type == JTokenType.String)
            {
                ColorUtility.TryParseHtmlString((string)t, out Color c);
                c.a = ((string)t).Length > 7 ? c.a : alpha;
                return c;
            }
            // Lists are linear light, as Blender keeps them; materials take sRGB for plain colours.
            var l = new Color((float)t[0], (float)t[1], (float)t[2], alpha).gamma;
            l.a = alpha;
            return l;
        }

        private static float F(JObject o, string key, float otherwise) => o[key] == null ? otherwise : (float)o[key];

        public static Texture2D Texture(string name, string folder)
        {
            foreach (string at in new[] { folder + "/../Textures/", Textures })
                foreach (string end in new[] { ".jpg", ".png" })
                {
                    var t = AssetDatabase.LoadAssetAtPath<Texture2D>(Path.GetFullPath(at + name + end).Replace('\\', '/').Replace(Application.dataPath, "Assets"));
                    if (t != null) return t;
                }
            return null;
        }

        private static void Describe(Material m, string name, JObject s, string folder)
        {
            string shader = (string)s["shader"] ?? "Surface";
            m.shader = Shader.Find("Udurgh/" + shader) ?? Shader.Find(shader);
            // From nothing each time, so that a word taken out of the description is taken out of the material.
            var fresh = new Material(m.shader);
            m.CopyPropertiesFromMaterial(fresh);
            m.shaderKeywords = fresh.shaderKeywords;
            m.globalIlluminationFlags = fresh.globalIlluminationFlags;
            m.renderQueue = -1;
            Object.DestroyImmediate(fresh);
            m.enableInstancing = true;
            // The lightmapper throws away any point that can see the backs of things, and leaves it black. Our
            // walls are one-sided and seen from all over, so it is told that backs are fine.
            // Not what lies close over something else: the points under it are to be thrown away, and filled in from beside
            // it, or they are black and the black is seen all round its edge.
            m.doubleSidedGI = s["covers"] == null;
            float power = F(s, "power", 1);
            if (shader == "Sky") m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
            if (shader == "Surface" || shader == "Glass" || shader == "Water" || shader == "Painting")
            {
                if (shader != "Painting") m.SetColor("_Color", Colour(s["colour"], F(s, "alpha", 1)));
                m.SetFloat("_Glossiness", F(s, "gloss", shader == "Surface" ? 0.25f : 0.95f));
            }
            if (s["glow"] != null)
            {
                m.SetColor(shader == "Water" ? "_Glow" : "_EmissionColor", Colour(s["glow"]).linear * power);
                m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
            }
            string tex = (string)s["tex"];
            if (tex != null)
            {
                Texture2D colour = Texture(tex + "_c", folder) ?? Texture(tex, folder);
                Texture2D normal = Texture(tex + "_n", folder);
                if (colour == null) Debug.LogWarning($"[Udurgh] {folder}: no texture {tex} for {name}");
                m.SetTexture("_MainTex", colour);
                if (shader == "Surface" && normal != null && s["relief"]?.Type != JTokenType.Boolean)
                {
                    m.SetTexture("_BumpMap", normal);
                    m.SetFloat("_Relief", 1);
                    m.EnableKeyword("_RELIEF");
                    m.SetFloat("_BumpScale", F(s, "relief", 1));
                }
            }
            if (shader == "Screen") m.SetTexture("_EmissionMap", Texture("standby_big_x", folder));
            if (shader == "Water") m.SetTexture("_BumpMap", Texture("waves_n", folder));
            if (shader == "Surface")
            {
                m.SetFloat("_Metallic", F(s, "metal", 0));
                m.SetFloat("_GlossFromTexture", F(s, "glossfromtex", 0));
                m.SetFloat("_Wrap", F(s, "wrap", 0));
                Switch(m, "_SWAY", "_UseSway", s["sway"] != null);
                if (s["sway"] != null) m.SetFloat("_Sway", (float)s["sway"]);
                Switch(m, "_CUTOUT", "_UseCutout", s["cutout"] != null);
                if (s["cutout"] != null)
                {
                    m.SetFloat("_Cutoff", (float)s["cutout"]);
                    m.renderQueue = (int)UnityEngine.Rendering.RenderQueue.AlphaTest;
                }
                if (s["glowtex"] != null) m.SetTexture("_EmissionMap", Texture((string)s["glowtex"], folder));
                if (s["dims"] != null) m.SetFloat("_Dims", 1);
                if (s["twosided"] != null) m.SetFloat("_Cull", 0);
                Switch(m, "_TRACE", "_UseTrace", s["trace"] != null);
                if (s["trace"] is JArray steps)
                {
                    m.SetColor("_TraceColor", Colour(steps[0]).linear);
                    m.SetColor("_TraceOld", Colour(steps[1]).linear);
                }
            }
            if (!(s["props"] is JObject props)) return;
            foreach (var p in props)
            {
                if (p.Value.Type == JTokenType.Array)
                {
                    var v = new Vector4();
                    for (int i = 0; i < ((JArray)p.Value).Count; i++) v[i] = (float)p.Value[i];
                    m.SetVector(p.Key, v);
                }
                else if (p.Value.Type == JTokenType.String)
                {
                    // "#rrggbb*3" is a colour three times as bright as paper; a trailing @0.4 is its alpha.
                    string text = (string)p.Value;
                    float alpha = 1, bright = 1;
                    int at = text.IndexOf('@');
                    if (at > 0) { alpha = float.Parse(text.Substring(at + 1), CultureInfo.InvariantCulture); text = text.Substring(0, at); }
                    int star = text.IndexOf('*');
                    if (star > 0) { bright = float.Parse(text.Substring(star + 1), CultureInfo.InvariantCulture); text = text.Substring(0, star); }
                    ColorUtility.TryParseHtmlString(text, out Color c);
                    // An HDR property holds linear light as it is; a plain one is turned from sRGB by Unity.
                    int index = m.shader.FindPropertyIndex(p.Key);
                    bool hdr = index >= 0 && (m.shader.GetPropertyFlags(index) & UnityEngine.Rendering.ShaderPropertyFlags.HDR) != 0;
                    c = hdr ? c.linear * bright : (c.linear * bright).gamma;
                    c.a = alpha;
                    m.SetColor(p.Key, c);
                }
                else
                {
                    m.SetFloat(p.Key, (float)p.Value);
                    // [Toggle(_WORD)] in the shader: the number is only half of it.
                    int index = m.shader.FindPropertyIndex(p.Key);
                    if (index < 0) continue;
                    foreach (string a in m.shader.GetPropertyAttributes(index))
                        if (a.StartsWith("Toggle(")) Switch(m, a.Substring(7).TrimEnd(')'), p.Key, (float)p.Value > 0);
                }
            }
        }

        private static void Switch(Material m, string keyword, string property, bool on)
        {
            m.SetFloat(property, on ? 1 : 0);
            if (on) m.EnableKeyword(keyword);
            else m.DisableKeyword(keyword);
        }
    }
}
