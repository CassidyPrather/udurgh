using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using UdonSharpEditor;
using UnityEditor;
using UnityEditor.Events;
using UnityEngine;
using UnityEngine.UI;
using VRC.SDKBase;

namespace Udurgh.Editor
{
    /// <summary>Puts the words and the charts on the boards that Art/rooms/DevRoom.py sets aside with r.spot("dev", …), and the lift between them and the hall.</summary>
    public static class DevRoom
    {
        public const string Id = "DevRoom";
        private const int Rows = 9, Slices = 5;
        // A test that has a higher number can be read and not answered. Numbers are never used twice.
        private const int Numbers = 400;
        private const string Ink = "#1f2a38", Chalk = "#d8e6dd", Glow = "#9fe0b8", Dim = "#7f9a90";
        // The same as on the page with the numbers.
        private static readonly string[] Colours = { "#2e8b62", "#c4963a", "#4a86c0", "#c55a44", "#8c8c84" };

        public static void Hang(RoomDirector director, JObject settings)
        {
            int n = System.Array.FindIndex(director.rooms, r => r.id == Id);
            string address = ((string)settings["board"] ?? "").TrimEnd('?');
            if (n < 0 || address == "") return;
            Room room = director.rooms[n];
            var rig = (JObject.Parse(File.ReadAllText(RoomTools.Rooms + Id + "/Generated/" + Id + ".rig.json"))["spots"]).OfType<JObject>().Where(o => (string)o["kind"] == "dev").ToArray();
            RectTransform On(string name, bool touched, out Vector2 size)
            {
                JObject o = rig.FirstOrDefault(r => (string)r["name"] == name);
                Transform at = room.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "dev " + name);
                if (o == null || at == null) throw new System.Exception("the dev room has no place called " + name);
                size = new Vector2((float)o["size"][0], (float)o["size"][1]);
                return Boards.Canvas(at, "words", new Vector3(0, 0, 0.004f), size, touched);
            }
            var numbers = On("numbers", false, out Vector2 wide);
            var work = Udon.Add<Workshop>(new GameObject("Workshop"), w =>
            {
                w.director = director;
                w.room = n;
                w.tests = new VRCUrl(address + "tests/");
                w.page = new VRCUrl(address + "art/dev.txt");
                w.answers = Enumerable.Range(1, Numbers).SelectMany(i => new[] { new VRCUrl($"{address}tests/?{i}y"), new VRCUrl($"{address}tests/?{i}n") }).ToArray();

                RectTransform board = On("issues", false, out _);
                Head(board, "Open on GitHub", Ink, 0, 1, 0.92f, 1);
                w.issues = Part(board, "issues", 0.040f, TextAnchor.UpperLeft, Ink, 0, 1, 0.02f, 0.90f, true);
                RectTransform log = On("log", false, out _);
                w.changes = Part(log, "changes", 0.015f, TextAnchor.UpperLeft, Glow, 0, 1, 0.34f, 0.97f, true);
                w.running = Part(log, "running", 0.017f, TextAnchor.LowerLeft, Chalk, 0, 1, 0.03f, 0.32f, false);
                w.stamp = Part(On("stamp", false, out _), "stamp", 0.017f, TextAnchor.MiddleCenter, Ink, 0, 1, 0.05f, 0.95f, true);
                w.health = Part(On("health", false, out _), "health", 0.030f, TextAnchor.MiddleLeft, Glow, 0, 1, 0.04f, 0.96f, false);

                w.sizes = new Text[2];
                w.slices = new Image[2 * Slices];
                w.legends = new Text[2 * Slices];
                float ring = Mathf.Min(wide.y * 0.52f, wide.x * 0.26f);
                for (int which = 0; which < 2; which++)
                {
                    float left = which * 0.37f;
                    for (int i = Slices - 1; i >= 0; i--)
                    {
                        // The last lies lowest, and each shows only where those on top of it end.
                        Image slice = Round(numbers, "slice " + which + i, ring, new Vector2(left + 0.185f, 0.66f), Colours[i]);
                        slice.type = Image.Type.Filled;
                        slice.fillMethod = Image.FillMethod.Radial360;
                        slice.fillOrigin = (int)Image.Origin360.Top;
                        slice.fillAmount = 0;
                        w.slices[which * Slices + i] = slice;
                    }
                    Round(numbers, "middle", ring * 0.66f, new Vector2(left + 0.185f, 0.66f), "#10181a");
                    w.sizes[which] = Part(numbers, "size", 0.042f, TextAnchor.MiddleCenter, Chalk, left + 0.05f, left + 0.32f, 0.5f, 0.82f, false);
                    for (int i = 0; i < Slices; i++)
                    {
                        float top = 0.33f - i * 0.062f;
                        w.legends[which * Slices + i] = Part(numbers, "legend", 0.038f, TextAnchor.MiddleLeft, Chalk, left + 0.075f, left + 0.37f, top - 0.062f, top, false);
                        Image key = Round(numbers, "key", 0.022f, new Vector2(left + 0.062f, top - 0.031f), Colours[i]);
                        key.sprite = null;
                    }
                }
                w.many = Part(numbers, "many", 0.042f, TextAnchor.MiddleLeft, Chalk, 0.76f, 1, 0.05f, 0.95f, false);
            });

            RectTransform tests = On("tests", true, out Vector2 big);
            var udon = UdonSharpEditorUtility.GetBackingUdonBehaviour(work);
            Head(tests, "To test", Ink, 0, 0.6f, 0.89f, 0.99f);
            Part(tests, "works", 0.046f, TextAnchor.MiddleCenter, "#1f6b45", 0.76f, 0.88f, 0.89f, 0.99f, false).text = "works";
            Part(tests, "does not", 0.046f, TextAnchor.MiddleCenter, "#a23a2a", 0.87f, 1, 0.89f, 0.99f, false).text = "doesn't";
            Udon.Add<Workshop>(work.gameObject, w =>
            {
                w.rows = new GameObject[Rows];
                w.what = new Text[Rows];
                w.works = new Text[Rows];
                w.fails = new Text[Rows];
                w.note = Part(tests, "note", 0.05f, TextAnchor.MiddleCenter, Ink, 0, 1, 0.3f, 0.7f, false);
                float high = 0.87f / Rows;
                for (int i = 0; i < Rows; i++)
                {
                    RectTransform row = Area(tests, "row " + i, 0.01f, 0.99f, 0.87f - (i + 1) * high, 0.87f - i * high);
                    w.rows[i] = row.gameObject;
                    w.what[i] = Part(row, "what", 0.060f, TextAnchor.MiddleLeft, Ink, 0, 0.75f, 0, 1, true);
                    RectTransform yes = Area(row, "yes", 0.765f, 0.875f, 0.08f, 0.92f), no = Area(row, "no", 0.885f, 0.995f, 0.08f, 0.92f);
                    w.works[i] = Part(yes, "count", 0.05f, TextAnchor.MiddleCenter, "#1f6b45", 0, 1, 0, 1, false);
                    w.fails[i] = Part(no, "count", 0.05f, TextAnchor.MiddleCenter, "#a23a2a", 0, 1, 0, 1, false);
                    UnityEventTools.AddStringPersistentListener(Boards.Push(yes, new Color(0.18f, 0.55f, 0.38f, 0.16f)).onClick, udon.SendCustomEvent, "_Works" + i);
                    UnityEventTools.AddStringPersistentListener(Boards.Push(no, new Color(0.75f, 0.30f, 0.22f, 0.16f)).onClick, udon.SendCustomEvent, "_Fails" + i);
                }
            });
            Ride(director, room);
        }

        /// <summary>For now the button for it is on the plate of the lift in the hall, under the others. Another in the dev room goes back.</summary>
        private static void Ride(RoomDirector director, Room room)
        {
            Room commons = director.rooms.First(r => r.id == "Commons");
            Transform[] all = commons.GetComponentsInChildren<Transform>(true);
            var voice = Object.FindObjectsOfType<Lift>(true).Select(l => l.voice).FirstOrDefault(v => v != null);
            Transform[] arrivals = Enumerable.Range(0, 3).Select(i => all.FirstOrDefault(t => t.name == "arrival " + i)).ToArray();
            Transform back = room.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "lift_button");
            if (arrivals[0] == null || back == null) throw new System.Exception("no lift to the dev room");
            void Button(GameObject on, Transform landing, int to, string says)
            {
                Udon.Add<Lift>(on, l =>
                {
                    l.landing = landing;
                    l.voice = voice;
                    l.ding = RoomRig.Clip("ding");
                    l.director = director;
                    l.room = to;
                }, says, 3);
            }
            for (int stop = 0; stop < 3; stop++)
            {
                Transform beside = all.FirstOrDefault(t => t.name == "stop " + stop + " to " + (stop == 0 ? 1 : 0));
                if (beside == null) continue;
                var button = new GameObject("stop " + stop + " to the dev room");
                button.transform.SetParent(beside.parent, false);
                // Commons.py has it 0.305 below the middle button.
                button.transform.position = beside.position + Vector3.down * (stop == 0 ? 0.305f : 0.17f);
                var box = button.AddComponent<BoxCollider>();
                box.isTrigger = true;
                box.size = new Vector3(0.06f, 0.08f, 0.08f);
                Button(button, room.spawn, System.Array.IndexOf(director.rooms, room), "Staff only");
            }
            if (back.GetComponent<Collider>() == null) back.gameObject.AddComponent<BoxCollider>();
            Button(back.gameObject, arrivals[0], System.Array.IndexOf(director.rooms, commons), "Up to the commons");
        }

        // -- drawing ----------------------------------------------------------------------------

        private static RectTransform Area(RectTransform on, string name, float left, float right, float low, float high)
        {
            var rect = (RectTransform)new GameObject(name, typeof(RectTransform)).transform;
            rect.SetParent(on, false);
            rect.anchorMin = new Vector2(left, low);
            rect.anchorMax = new Vector2(right, high);
            rect.offsetMin = rect.offsetMax = Vector2.zero;
            return rect;
        }

        private static Text Part(RectTransform on, string name, float height, TextAnchor anchor, string colour, float left, float right, float low, float high, bool fits)
        {
            Text text = Boards.Say(on, name, height, anchor, colour);
            var rect = (RectTransform)text.transform;
            rect.anchorMin = new Vector2(left, low);
            rect.anchorMax = new Vector2(right, high);
            if (!fits) return text;
            text.horizontalOverflow = HorizontalWrapMode.Wrap;
            text.verticalOverflow = VerticalWrapMode.Truncate;
            text.resizeTextForBestFit = true;
            text.resizeTextMinSize = 8;
            text.resizeTextMaxSize = text.fontSize;
            return text;
        }

        private static void Head(RectTransform on, string says, string colour, float left, float right, float low, float high) =>
            Part(on, says, 0.075f, TextAnchor.MiddleLeft, colour, left, right, low, high, false).text = says;

        private static Image Round(RectTransform on, string name, float metres, Vector2 at, string colour)
        {
            var image = new GameObject(name, typeof(RectTransform)).AddComponent<Image>();
            var rect = image.rectTransform;
            rect.SetParent(on, false);
            rect.anchorMin = rect.anchorMax = at;
            rect.sizeDelta = Vector2.one * metres * Boards.Fine;
            image.sprite = Disc();
            image.raycastTarget = false;
            ColorUtility.TryParseHtmlString(colour, out Color c);
            image.color = c;
            return image;
        }

        /// <summary>Unity's own round sprite is sixteen pixels wide.</summary>
        private static Sprite Disc()
        {
            const string path = "Assets/Udurgh/Shared/Textures/chart_disc.asset";
            var there = AssetDatabase.LoadAllAssetsAtPath(path).OfType<Sprite>().FirstOrDefault();
            if (there != null) return there;
            const int size = 256;
            var draw = new Texture2D(size, size, TextureFormat.Alpha8, true) { name = "disc", wrapMode = TextureWrapMode.Clamp };
            for (int y = 0; y < size; y++)
                for (int x = 0; x < size; x++)
                    draw.SetPixel(x, y, new Color(1, 1, 1, Mathf.Clamp01(size / 2f - 1 - new Vector2(x + 0.5f - size / 2f, y + 0.5f - size / 2f).magnitude)));
            draw.Apply(true, false);
            AssetDatabase.CreateAsset(draw, path);
            var sprite = Sprite.Create(draw, new Rect(0, 0, size, size), Vector2.one / 2, 100, 0, SpriteMeshType.FullRect);
            sprite.name = "disc";
            AssetDatabase.AddObjectToAsset(sprite, draw);
            AssetDatabase.SaveAssets();
            return sprite;
        }
    }
}
