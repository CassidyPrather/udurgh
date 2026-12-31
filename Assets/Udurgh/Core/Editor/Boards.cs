using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using UdonSharpEditor;
using UnityEditor;
using UnityEditor.Events;
using UnityEngine;
using UnityEngine.UI;
using VRC.SDK3.Components;
using VRC.SDKBase;

namespace Udurgh.Editor
{
    /// <summary>
    /// The two boards of the commons, one for wishes and one for worlds: their words, the slips to write on, and the way out.
    /// The commons says where with the spots "board", "hop_board", "departures" and "way". Made with the scene, because a
    /// VRCUrlInputField empties itself in a prefab.
    /// </summary>
    public static class Boards
    {
        // Pixels to a metre of canvas.
        public const float Fine = 1000;

        public static void Hang(JObject settings, Room commons)
        {
            string address = ((string)settings["board"] ?? "").TrimEnd('?');
            if (address == "") return;
            var spots = commons.GetComponentsInChildren<Transform>(true);
            Transform Named(string name) => spots.FirstOrDefault(t => t.name == name);

            Transform place = Named("board place"), ready = Named("board_ready");
            if (place != null && ready != null)
            {
                Board wishes = Make("Wishes", address + "wishes/?", place, ready.gameObject, new Bounds(new Vector3(0.6f, -0.4f, 1.6f), new Vector3(4.4f, 2.4f, 3.2f)),
                    Canvas(place, "slip", new Vector3(0.10f, -0.815f, 0.002f), new Vector2(1.56f, 0.13f), true),
                    Canvas(place, "send", new Vector3(-0.83f, -0.815f, 0.032f), new Vector2(0.17f, 0.17f), true));
                JObject areas = Rig("board")?["areas"] as JObject;
                RectTransform words = areas?["list"] != null ? Area(place, areas, "list", false) : Canvas(place, "words", Vector3.zero, new Vector2(1.70f, 1.12f), false);
                Text list = Say(words, "list", 0.050f, TextAnchor.UpperLeft, "#f2e6cb");
                list.horizontalOverflow = HorizontalWrapMode.Wrap;
                list.verticalOverflow = VerticalWrapMode.Truncate;
                list.lineSpacing = 1.12f;
                if (areas?["title"] != null) Lines(Area(place, areas, "title", false), "Wishes for this world, and what is broken", 0.060f, TextAnchor.MiddleCenter, "#e9c277");
                Udon.Add<Board>(wishes.gameObject, b => b.list = list);
            }

            place = Named("hop_board place");
            ready = Named("hop_ready");
            Transform out_ = Named("way place");
            if (place == null || ready == null || out_ == null || !(Rig("hop_board")?["areas"] is JObject desk)) return;
            Board hop = Make("Hop", address + "hop/?", place, ready.gameObject, new Bounds(new Vector3(0, 0, 1.4f), new Vector3(4.4f, 3, 3.6f)),
                Area(place, desk, "slip", true), Area(place, desk, "send", true, 0.004f));
            if (desk["title"] != null) Lines(Area(place, desk, "title", false), "Where shall we go?", 0.070f, TextAnchor.MiddleCenter, "#e9c277");
            if (desk["note"] != null) Lines(Area(place, desk, "note", false), "Write a link to a world here and it goes on the list. Press a line of the list, and the arch leads there.", 0.036f, TextAnchor.MiddleCenter, "#f2e6cb");
            var portal = new GameObject("Way");
            portal.transform.SetPositionAndRotation(out_.position, out_.rotation);
            var trigger = portal.AddComponent<BoxCollider>();
            trigger.isTrigger = true;
            trigger.center = Vector3.up;
            trigger.size = new Vector3(1, 2, 0.8f);
            var way = portal.AddComponent<VRCPortalMarker>();
            Udon.Add<Board>(hop.gameObject, b =>
            {
                b.hops = true;
                b.way = way;
                b.opens = RoomRig.Clip("doorway");
            });
            Departures(hop, spots);
            foreach (Press press in commons.GetComponentsInChildren<Press>(true).Where(p => p.message == nameof(Board._Another)))
            {
                press.target = hop;
                Udon.Apply(press);
            }
            portal.SetActive(false);
        }

        /// <summary>What both have: somewhere to write, something to send it with, and the space in front where people read it.</summary>
        private static Board Make(string name, string address, Transform place, GameObject ready, Bounds before, RectTransform slip, RectTransform send)
        {
            var root = new GameObject(name);
            root.transform.SetPositionAndRotation(place.position, Quaternion.Euler(0, place.eulerAngles.y, 0));
            // Who comes near. Rays go through it.
            root.layer = LayerMask.NameToLayer("Ignore Raycast");
            var near = root.AddComponent<BoxCollider>();
            near.isTrigger = true;
            near.center = before.center;
            near.size = before.size;
            var voice = RoomRig.Voice(new GameObject("voice"), 0.5f, 8);
            voice.transform.SetParent(root.transform, false);

            float high = slip.sizeDelta.y / Fine;
            Text hint = Say(slip, "hint", Mathf.Min(0.040f, high * 0.31f), TextAnchor.MiddleLeft, "#40382b");
            hint.horizontalOverflow = HorizontalWrapMode.Wrap;
            hint.resizeTextForBestFit = true;
            hint.resizeTextMinSize = 12;
            hint.resizeTextMaxSize = hint.fontSize;
            Text written = Say(slip, "written", Mathf.Min(0.046f, high * 0.36f), TextAnchor.MiddleLeft, "#1d2430");
            // What it really holds has the address on the front. Nobody wants to look at that.
            Text held = Say(slip, "held", 0.020f, TextAnchor.MiddleLeft, "#00000000");
            var paper = slip.gameObject.AddComponent<Image>();
            paper.color = new Color(1, 1, 1, 0);
            var field = slip.gameObject.AddComponent<VRCUrlInputField>();
            field.textComponent = held;
            field.targetGraphic = paper;
            field.transition = Selectable.Transition.None;
            field.navigation = new Navigation { mode = Navigation.Mode.None };
            field.characterLimit = address.Length + 200;
            field.customCaretColor = true;
            field.caretColor = Color.clear;
            field.selectionColor = Color.clear;
            Button button = Push(send);
            // As many letters as go on the slip.
            int fits = Mathf.FloorToInt(slip.sizeDelta.x / (written.fontSize * 0.56f));

            Board board = Udon.Add<Board>(root, b =>
            {
                b.address = new VRCUrl(address);
                b.lettered = Enumerable.Range(' ', '~' - ' ' + 1).Select(c => new VRCUrl(address + (char)c)).ToArray();
                b.gauge = new VRCUrl(new string('0', address.Length));
                b.longer = new VRCUrl(new string('0', address.Length + 1));
                b.fits = fits;
                b.field = field;
                b.written = written;
                b.hint = hint;
                b.ready = ready;
                b.voice = voice;
                b.scratch = RoomRig.Clip("cloth_0");
                b.chime = RoomRig.Clip("chime_3");
                b.refuse = RoomRig.Clip("wood_0");
            });
            var udon = UdonSharpEditorUtility.GetBackingUdonBehaviour(board);
            UnityEventTools.AddStringPersistentListener(field.onValueChanged, udon.SendCustomEvent, nameof(Board._Written));
            UnityEventTools.AddStringPersistentListener(field.onEndEdit, udon.SendCustomEvent, nameof(Board._Left));
            UnityEventTools.AddStringPersistentListener(button.onClick, udon.SendCustomEvent, nameof(Board._Send));
            return board;
        }

        /// <summary>What a spot of the commons says in its rig.</summary>
        private static JObject Rig(string kind) => JObject.Parse(File.ReadAllText(RoomTools.Rooms + "Commons/Generated/Commons.rig.json"))["spots"]
            .OfType<JObject>().FirstOrDefault(s => (string)s["kind"] == kind);

        /// <summary>An area of a board: x and y of its middle, to the reader's right and up, its width and its height.</summary>
        private static RectTransform Area(Transform place, JObject areas, string name, bool touched, float proud = 0)
        {
            var a = areas[name].Select(v => (float)v).ToArray();
            return Canvas(place, name, new Vector3(-a[0], a[1], proud + (touched ? 0.006f : 0.004f)), new Vector2(a[2], a[3]), touched);
        }

        private static Text Lines(RectTransform on, string words, float height, TextAnchor anchor, string colour)
        {
            Text text = Say(on, "words", height, anchor, colour);
            text.text = words;
            text.horizontalOverflow = HorizontalWrapMode.Wrap;
            // Whatever does not fit is written smaller.
            text.resizeTextForBestFit = true;
            text.resizeTextMinSize = 10;
            text.resizeTextMaxSize = text.fontSize;
            text.verticalOverflow = VerticalWrapMode.Truncate;
            text.lineSpacing = 1.05f;
            return text;
        }

        /// <summary>A slip that is there to be copied from: click it, and everything on it is marked.</summary>
        private static void Slip(RectTransform on, string words, float height, string colour)
        {
            Text text = Lines(on, "", height, TextAnchor.MiddleLeft, colour);
            text.resizeTextForBestFit = false;
            var paper = on.gameObject.AddComponent<Image>();
            paper.color = new Color(1, 1, 1, 0);
            var field = on.gameObject.AddComponent<InputField>();
            field.textComponent = text;
            field.targetGraphic = paper;
            field.transition = Selectable.Transition.None;
            field.navigation = new Navigation { mode = Navigation.Mode.None };
            field.lineType = InputField.LineType.MultiLineNewline;
            field.readOnly = true;
            field.selectionColor = new Color(0.25f, 0.62f, 0.6f, 0.45f);
            field.text = words;
        }

        private static Button Push(RectTransform on) => Push(on, new Color(1, 1, 1, 0));

        public static Button Push(RectTransform on, Color colour)
        {
            var face = on.gameObject.AddComponent<Image>();
            face.color = colour;
            var button = on.gameObject.AddComponent<Button>();
            button.transition = Selectable.Transition.None;
            button.navigation = new Navigation { mode = Navigation.Mode.None };
            return button;
        }

        /// <summary>How this becomes home, and whose it is.</summary>
        public static void Notices(JObject settings, Room commons)
        {
            var spots = commons.GetComponentsInChildren<Transform>(true);
            string world = (string)settings["world"], group = (string)settings["group"];
            Transform place = spots.FirstOrDefault(t => t.name == "homeworld place");
            if (place != null && !string.IsNullOrEmpty(group) && Rig("homeworld")?["areas"] is JObject areas)
            {
                string launch = $"\"vrchat://launch?ref=vrchat.com&id={world}:usagi~group({group})~groupAccessType(plus)~region(us)\"";
                Lines(Area(place, areas, "title", false), "How to set up shared homeworld", 0.085f, TextAnchor.MiddleCenter, "#e9c277");
                Lines(Area(place, areas, "step1", false), "In Steam, right-click VRChat, then Properties, then General.", 0.040f, TextAnchor.UpperCenter, "#f2e6cb");
                Lines(Area(place, areas, "step2", false), "Paste this whole line, quotes included, into Launch Options.", 0.040f, TextAnchor.UpperCenter, "#f2e6cb");
                Lines(Area(place, areas, "step3", false), "Start VRChat from Steam. You arrive in the shared instance instead of your own home.", 0.040f, TextAnchor.UpperCenter, "#f2e6cb");
                Slip(Area(place, areas, "line", true), launch, 0.032f, "#1d2430");
                Lines(Area(place, areas, "intro", false), "You need to be in the Caramel Adventuring Guild. Then do this once, on PC:", 0.042f, TextAnchor.MiddleLeft, "#f2e6cb");
                Lines(Area(place, areas, "note", false), "If you already have launch options, put a space and this line after them. To go back, delete it.", 0.035f, TextAnchor.UpperCenter, "#a9c2bd");
                RectTransform face = Area(place, areas, "group", true, 0.012f);
                Lines(face, "Open the group", 0.044f, TextAnchor.MiddleCenter, "#1d2430");
                var voice = RoomRig.Voice(new GameObject("page"), 0.4f, 6);
                voice.transform.SetParent(place, false);
                voice.clip = RoomRig.Clip("click");
                var page = Udon.Add<GroupPage>(voice.gameObject, p =>
                {
                    p.group = group;
                    p.voice = voice;
                });
                UnityEventTools.AddStringPersistentListener(Push(face).onClick, UdonSharpEditorUtility.GetBackingUdonBehaviour(page).SendCustomEvent, nameof(GroupPage._Open));
            }
            // Over the list of who lives here, which people walk past as they arrive.
            place = spots.FirstOrDefault(t => t.name == "directory place");
            if (place != null)
            {
                RectTransform sign = Canvas(place, "wrong door", new Vector3(0, 1.06f, 0.02f), new Vector2(1.70f, 0.30f), false);
                var plate = new GameObject("plate", typeof(RectTransform)).AddComponent<Image>();
                plate.transform.SetParent(sign, false);
                plate.rectTransform.anchorMin = Vector2.zero;
                plate.rectTransform.anchorMax = Vector2.one;
                plate.rectTransform.offsetMin = plate.rectTransform.offsetMax = Vector2.zero;
                plate.raycastTarget = false;
                ColorUtility.TryParseHtmlString("#5a1d1a", out Color red);
                plate.color = red;
                Lines(sign, "This is a copy of your own, not the group's. Nobody will find you here. Start VRChat with the line on the board further in, or join from the group's page.", 0.048f, TextAnchor.MiddleCenter, "#f2e6cb");
                Udon.Add<WrongDoor>(new GameObject("Wrong door"), w => w.sign = sign.gameObject);
            }
            place = spots.FirstOrDefault(t => t.name == "licence place");
            if (place != null && Rig("licence")?["areas"] is JObject plaque)
            {
                Lines(Area(place, plaque, "words", false), "AGPLv3.  Repo", 0.045f, TextAnchor.MiddleCenter, "#2a2118");
                Slip(Area(place, plaque, "link", true), "https://github.com/CassidyPrather/udurgh", 0.0178f, "#2a2118");
            }
        }

        /// <summary>The worlds that are waiting, a row each. Pressing one opens the way there.</summary>
        private static void Departures(Board board, Transform[] spots)
        {
            Transform place = spots.FirstOrDefault(t => t.name == "departures place");
            JObject rig = Rig("departures");
            if (place == null || !(rig?["areas"] is JObject areas)) return;
            const int many = 8;
            float[] all = areas["rows"].Select(v => (float)v).ToArray();
            float high = all[3] / many, number = all[2] * RoomRig.F(rig, "numbers", 0.1f), top = all[1] + all[3] / 2;
            var rows = new Text[many];
            var marks = new Text[many];
            var udon = UdonSharpEditorUtility.GetBackingUdonBehaviour(board);
            for (int i = 0; i < many; i++)
            {
                RectTransform row = Canvas(place, "row " + i, new Vector3(-all[0], top - (i + 0.5f) * high, 0.006f), new Vector2(all[2], high), true);
                marks[i] = Say(row, "mark", high * 0.52f, TextAnchor.MiddleCenter, "#d9a64e");
                rows[i] = Say(row, "called", high * 0.52f, TextAnchor.MiddleLeft, "#f2e6cb");
                var mark = (RectTransform)marks[i].transform;
                mark.anchorMax = new Vector2(number / all[2], 1);
                mark.offsetMin = mark.offsetMax = Vector2.zero;
                var called = (RectTransform)rows[i].transform;
                called.anchorMin = new Vector2(number / all[2], 0);
                called.offsetMin = new Vector2(14, 0);
                rows[i].resizeTextForBestFit = true;
                rows[i].resizeTextMinSize = 12;
                rows[i].resizeTextMaxSize = rows[i].fontSize;
                rows[i].horizontalOverflow = HorizontalWrapMode.Wrap;
                UnityEventTools.AddStringPersistentListener(Push(row).onClick, udon.SendCustomEvent, "_Pick" + i);
            }
            Text more = Say(Area(place, areas, "more", false), "more", 0.034f, TextAnchor.MiddleCenter, "#a9c2bd");
            Udon.Add<Board>(board.gameObject, b =>
            {
                b.rows = rows;
                b.marks = marks;
                b.more = more;
                ColorUtility.TryParseHtmlString("#ffc65c", out b.lit);
                ColorUtility.TryParseHtmlString("#f2e6cb", out b.dull);
                ColorUtility.TryParseHtmlString("#d9a64e", out b.plain);
                ColorUtility.TryParseHtmlString("#7fe0c8", out b.next);
            });
        }

        public static RectTransform Canvas(Transform place, string name, Vector3 at, Vector2 size, bool touched)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler));
            var rect = (RectTransform)go.transform;
            rect.SetParent(place, false);
            rect.sizeDelta = size * Fine;
            rect.localScale = Vector3.one / Fine;
            rect.localPosition = at;
            // A canvas is read from its back.
            rect.localRotation = Quaternion.Euler(0, 180, 0);
            go.GetComponent<Canvas>().renderMode = RenderMode.WorldSpace;
            go.GetComponent<CanvasScaler>().dynamicPixelsPerUnit = 2;
            if (!touched) return rect;
            go.AddComponent<GraphicRaycaster>();
            go.AddComponent<VRCUiShape>();
            var box = go.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.size = new Vector3(rect.sizeDelta.x, rect.sizeDelta.y, 4);
            return rect;
        }

        public static Text Say(RectTransform on, string name, float height, TextAnchor anchor, string colour)
        {
            var text = new GameObject(name, typeof(RectTransform)).AddComponent<Text>();
            var rect = (RectTransform)text.transform;
            rect.SetParent(on, false);
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = new Vector2(22, 4);
            rect.offsetMax = new Vector2(-22, -4);
            text.font = AssetDatabase.LoadAssetAtPath<Font>("Packages/com.vrchat.worlds/Runtime/Udon/Fonts/Lato-Regular.ttf");
            text.fontSize = Mathf.RoundToInt(height * Fine);
            text.alignment = anchor;
            // Other people write here.
            text.supportRichText = false;
            text.raycastTarget = false;
            text.horizontalOverflow = HorizontalWrapMode.Overflow;
            text.verticalOverflow = VerticalWrapMode.Overflow;
            ColorUtility.TryParseHtmlString(colour, out Color c);
            text.color = c;
            return text;
        }
    }
}
