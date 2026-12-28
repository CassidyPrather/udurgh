using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UI;

namespace Udurgh.Editor
{
    /// <summary>
    /// Who lives where. The commons says where with the spot "directory"; what it says comes out of every room.json, so
    /// it is right whichever rooms are in the world. The number of a room is its door's: L1-07 is 107.
    /// </summary>
    public static class Residents
    {
        public static string Number(string door) => door[1] + door.Substring(3);

        public static void Hang(List<WorldTools.Entry> entries, Room commons)
        {
            var place = commons.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "directory place");
            if (place == null) return;
            // A column to each gallery; or, while everybody lives on one of them, the first half and the second.
            var all = entries.Where(e => e.Door != null).OrderBy(e => e.Door, System.StringComparer.Ordinal).ToList();
            var below = all.Where(e => e.Door[1] == '1').ToList();
            if (below.Count == 0 || below.Count == all.Count) below = all.Take((all.Count + 1) / 2).ToList();
            var above = all.Skip(below.Count).ToList();
            float row = Mathf.Min(0.150f, 0.92f / Mathf.Max(1, below.Count, above.Count));
            foreach (var column in new[] { below, above })
            {
                RectTransform words = Boards.Canvas(place, column == below ? "first column" : "second column", new Vector3(column == below ? 0.375f : -0.375f, 0, 0), new Vector2(0.72f, 0.92f), false);
                // Everything about a room is on one line, with who lives there at the end of it.
                float letters = Mathf.Min(0.044f, row * 0.56f);
                Column(words, "number", column.Select(e => Number(e.Door)), row, letters, 0, 0.10f, "#d9a64e", 0);
                // Where nobody lives, a title may have the whole line.
                Column(words, "title", column.Select(e => Whose(e) == "" ? "" : e.Title), row, letters, 0.10f, 0.52f, "#f2e6cb", 0);
                Column(words, "public", column.Select(e => Whose(e) == "" ? e.Title : ""), row, letters, 0.10f, 0.72f, "#f2e6cb", 0);
                Column(words, "who", column.Select(Whose), row, letters * 0.84f, 0.53f, 0.72f, "#a9c2bd", letters * 0.10f, TextAnchor.UpperRight);
            }
        }

        private static string Whose(WorldTools.Entry e) => e.By.ToLowerInvariant() == "everyone" ? "" : e.By;

        // A line each at places of our own, because a Text sets its lines as its font likes.
        private static void Column(RectTransform on, string name, IEnumerable<string> lines, float row, float height, float from, float to, string colour, float down, TextAnchor side = TextAnchor.UpperLeft)
        {
            int i = 0;
            foreach (string line in lines)
            {
                float top = i++ * row + down;
                if (line == "") continue;
                Text text = Boards.Say(on, name + " " + i, height, side, colour);
                text.text = line;
                // What is too long for its column is written smaller, not over the next one.
                float over = text.preferredWidth / ((to - from) * Boards.Fine);
                if (over > 1) text.fontSize = Mathf.FloorToInt(text.fontSize / over);
                var rect = (RectTransform)text.transform;
                rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0, 1);
                rect.anchoredPosition = new Vector2(from, -top) * Boards.Fine;
                rect.sizeDelta = new Vector2(to - from, height * 1.4f) * Boards.Fine;
            }
        }
    }
}
