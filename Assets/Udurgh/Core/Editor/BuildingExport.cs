using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// The commons and the apartment stand in buildings that no script made. This writes them to
    /// dist/building, in their rooms' metres, for scripts/room.sh to draw and check furniture against.
    /// </summary>
    public static class BuildingExport
    {
        private const string Folder = "dist/building/";

        [MenuItem("Udurgh/Write out the buildings, for the tools", priority = 42)]
        public static void WriteAll()
        {
            Directory.CreateDirectory(Folder);
            foreach (Room room in Object.FindObjectsOfType<Room>(true))
            {
                Transform building = room.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Building");
                if (building != null) Write(room, building);
            }
        }

        private static void Write(Room room, Transform building)
        {
            var renderers = building.GetComponentsInChildren<MeshRenderer>(true)
                .Where(r => r.enabled && r.TryGetComponent(out MeshFilter f) && f.sharedMesh != null).ToArray();
            int first = 1, triangles = 0;
            using (var obj = new StreamWriter(Folder + room.id + ".obj"))
            {
                foreach (MeshRenderer r in renderers)
                {
                    Mesh mesh = r.GetComponent<MeshFilter>().sharedMesh;
                    Matrix4x4 to = room.transform.worldToLocalMatrix * r.transform.localToWorldMatrix;
                    bool mirrored = to.determinant < 0;
                    obj.WriteLine("o " + Name(r));
                    foreach (Vector3 v in mesh.vertices)
                    {
                        Vector3 p = to.MultiplyPoint3x4(v);
                        obj.WriteLine($"v {N(p.x)} {N(p.y)} {N(p.z)}");
                    }
                    for (int s = 0; s < mesh.subMeshCount; s++)
                    {
                        obj.WriteLine("usemtl " + (s < r.sharedMaterials.Length && r.sharedMaterials[s] != null ? Name(r.sharedMaterials[s]) : "none"));
                        int[] t = mesh.GetTriangles(s);
                        for (int i = 0; i < t.Length; i += 3, triangles++)
                            obj.WriteLine($"f {t[i] + first} {t[mirrored ? i + 2 : i + 1] + first} {t[mirrored ? i + 1 : i + 2] + first}");
                    }
                    first += mesh.vertexCount;
                }
            }
            File.WriteAllLines(Folder + room.id + ".txt", renderers.SelectMany(r => r.sharedMaterials).Where(m => m != null).Distinct().Select(m =>
                $"{Name(m)} {ColorUtility.ToHtmlStringRGB(m.HasProperty("_Color") ? m.color : Color.white)} {(m.renderQueue >= 2450 ? "soft" : "plain")} {(m.mainTexture != null ? AssetDatabase.GetAssetPath(m.mainTexture) : "")}"));
            Debug.Log($"[Udurgh] {Folder}{room.id}.obj: {triangles} triangles");
        }

        private static string Name(Object o) => o.name.Replace(' ', '_');

        private static string N(float f) => f.ToString("F4", CultureInfo.InvariantCulture);
    }
}
