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
    /// The board that takes requests: its words, the slip to write on, and the way out beside it. The commons says where
    /// with the spots "board" and "way". Made with the scene, because a VRCUrlInputField empties itself in a prefab.
    /// </summary>
    public static class Boards
    {
        // Pixels to a metre of canvas.
        private const float Fine = 1000;

        public static void Hang(JObject settings, Room commons)
        {
            string address = (string)settings["board"];
            var spots = commons.GetComponentsInChildren<Transform>(true);
            Transform place = spots.FirstOrDefault(t => t.name == "board place"), out_ = spots.FirstOrDefault(t => t.name == "way place");
            Transform ready = spots.FirstOrDefault(t => t.name == "board_ready");
            if (string.IsNullOrEmpty(address) || place == null || out_ == null || ready == null) return;
            if (!address.EndsWith("?")) address += "?";

            var root = new GameObject("Board");
            root.transform.SetPositionAndRotation(place.position, place.rotation);
            // Who comes near. Rays go through it.
            root.layer = LayerMask.NameToLayer("Ignore Raycast");
            var near = root.AddComponent<BoxCollider>();
            near.isTrigger = true;
            near.center = new Vector3(0.6f, -0.4f, 1.6f);
            near.size = new Vector3(4.4f, 2.4f, 3.2f);

            var portal = new GameObject("Way");
            portal.transform.SetPositionAndRotation(out_.position, out_.rotation);
            var trigger = portal.AddComponent<BoxCollider>();
            trigger.isTrigger = true;
            trigger.center = Vector3.up;
            trigger.size = new Vector3(1, 2, 0.8f);
            var way = portal.AddComponent<VRCPortalMarker>();

            var voice = RoomRig.Voice(new GameObject("voice"), 0.5f, 8);
            voice.transform.SetParent(root.transform, false);

            RectTransform words = Canvas(place, "words", Vector3.zero, new Vector2(1.70f, 1.12f), false);
            Text list = Say(words, "list", 0.050f, TextAnchor.UpperLeft, "#f2e6cb");
            list.horizontalOverflow = HorizontalWrapMode.Wrap;
            list.verticalOverflow = VerticalWrapMode.Truncate;
            list.lineSpacing = 1.12f;

            RectTransform slip = Canvas(place, "slip", new Vector3(0.10f, -0.815f, 0.002f), new Vector2(1.56f, 0.13f), true);
            Text hint = Say(slip, "hint", 0.040f, TextAnchor.MiddleLeft, "#40382b");
            Text written = Say(slip, "written", 0.046f, TextAnchor.MiddleLeft, "#1d2430");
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

            RectTransform send = Canvas(place, "send", new Vector3(-0.83f, -0.815f, 0.032f), new Vector2(0.17f, 0.17f), true);
            var face = send.gameObject.AddComponent<Image>();
            face.color = new Color(1, 1, 1, 0);
            var button = send.gameObject.AddComponent<Button>();
            button.transition = Selectable.Transition.None;
            button.navigation = field.navigation;

            Board board = Udon.Add<Board>(root, b =>
            {
                b.address = new VRCUrl(address);
                b.lettered = Enumerable.Range(' ', '~' - ' ' + 1).Select(c => new VRCUrl(address + (char)c)).ToArray();
                b.gauge = new VRCUrl(new string('0', address.Length));
                b.longer = new VRCUrl(new string('0', address.Length + 1));
                b.field = field;
                b.written = written;
                b.hint = hint;
                b.list = list;
                b.ready = ready.gameObject;
                b.voice = voice;
                b.scratch = RoomRig.Clip("cloth_0");
                b.chime = RoomRig.Clip("chime_3");
                b.refuse = RoomRig.Clip("wood_0");
                b.way = way;
                b.opens = RoomRig.Clip("doorway");
            });
            var udon = UdonSharpEditorUtility.GetBackingUdonBehaviour(board);
            UnityEventTools.AddStringPersistentListener(field.onValueChanged, udon.SendCustomEvent, nameof(Board._Written));
            UnityEventTools.AddStringPersistentListener(field.onEndEdit, udon.SendCustomEvent, nameof(Board._Left));
            UnityEventTools.AddStringPersistentListener(button.onClick, udon.SendCustomEvent, nameof(Board._Send));
            foreach (Press press in commons.GetComponentsInChildren<Press>(true).Where(p => p.message == nameof(Board._Another)))
            {
                press.target = board;
                Udon.Apply(press);
            }
            portal.SetActive(false);
        }

        private static RectTransform Canvas(Transform place, string name, Vector3 at, Vector2 size, bool touched)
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

        private static Text Say(RectTransform on, string name, float height, TextAnchor anchor, string colour)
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
