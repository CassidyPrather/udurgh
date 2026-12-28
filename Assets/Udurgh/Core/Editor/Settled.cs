using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using UnityEditor;

namespace Udurgh.Editor
{
    /// <summary>
    /// Gives what is in a built prefab the same ids each time. Unity gives a third of it new ones at every save, and then what
    /// somebody did to those things in the room's own variant is lost, and git sees a hundred thousand lines change.
    /// </summary>
    public static class Settled
    {
        private static readonly Regex Head = new Regex(@"^--- !u!(\d+) &(-?\d+)( stripped)?\n", RegexOptions.Multiline | RegexOptions.Compiled);
        private static readonly Regex Here = new Regex(@"\{fileID: (-?\d+)\}", RegexOptions.Compiled); // one in another file says which file

        private static readonly Regex Part = new Regex(@"^  - component: \{fileID: (-?\d+)\}", RegexOptions.Multiline | RegexOptions.Compiled);

        private class Piece
        {
            public string Kind, Id, Text, Key;
            public string Of(string field)
            {
                var m = Regex.Match(Text, @"^  " + field + @": \{fileID: (-?\d+)\}", RegexOptions.Multiline);
                return m.Success ? m.Groups[1].Value : null;
            }
        }

        /// <param name="before">What the file said before it was saved again, or null.</param>
        public static void Ids(string path, string before)
        {
            string text = File.ReadAllText(path);
            var now = Read(text, out string top);
            var known = new Dictionary<string, string>();
            if (before != null) foreach (Piece p in Read(before, out _)) if (p.Key != null) known[p.Key] = p.Id;

            // An id that belongs to something still there is never given to another thing.
            var taken = new HashSet<string>(now.Where(p => p.Key == null).Select(p => p.Id));
            var to = new Dictionary<string, string>();
            foreach (Piece p in now.Where(p => p.Key != null).OrderBy(p => known.ContainsKey(p.Key) ? 0 : 1).ThenBy(p => p.Key, System.StringComparer.Ordinal))
            {
                string id = known.TryGetValue(p.Key, out string old) ? old : Made(p.Key, 0);
                for (int n = 1; !taken.Add(id); n++) id = Made(p.Key, n);
                to[p.Id] = id;
            }
            var said = new StringBuilder(text.Length).Append(top);
            foreach (Piece p in InTurn(now, to))
            {
                string head = Head.Match(p.Text).Value;
                said.Append(head.Replace("&" + p.Id, "&" + (to.TryGetValue(p.Id, out string id) ? id : p.Id)));
                said.Append(Here.Replace(p.Text.Substring(head.Length), m => to.TryGetValue(m.Groups[1].Value, out string other) ? "{fileID: " + other + "}" : m.Value));
            }
            string all = said.ToString();
            if (all == text) return;
            File.WriteAllText(path, all, new UTF8Encoding(false));
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
        }

        /// <summary>As Unity has them: by id, and after each object what is on it.</summary>
        private static IEnumerable<Piece> InTurn(List<Piece> all, Dictionary<string, string> to)
        {
            var byId = all.ToDictionary(p => p.Id);
            var on = new Dictionary<string, List<Piece>>();
            var held = new HashSet<Piece>();
            foreach (Piece thing in all.Where(p => p.Kind == "1"))
            {
                var parts = on[thing.Id] = new List<Piece>();
                foreach (Match m in Part.Matches(thing.Text))
                    if (byId.TryGetValue(m.Groups[1].Value, out Piece part) && held.Add(part)) parts.Add(part);
            }
            foreach (Piece p in all.Where(p => !held.Contains(p)).OrderBy(p => long.Parse(to.TryGetValue(p.Id, out string id) ? id : p.Id, CultureInfo.InvariantCulture)))
            {
                yield return p;
                if (on.TryGetValue(p.Id, out var parts)) foreach (Piece part in parts) yield return part;
            }
        }

        private static string Made(string key, int turn)
        {
            using (var sha = SHA256.Create())
            {
                long n = System.BitConverter.ToInt64(sha.ComputeHash(Encoding.UTF8.GetBytes(key + "#" + turn)), 0) & long.MaxValue;
                return System.Math.Max(n, 1000000L).ToString(CultureInfo.InvariantCulture);
            }
        }

        /// <summary>Everything in the file, with a key made of where it is: its parents' names, its turn among those of its name, its kind.</summary>
        private static List<Piece> Read(string text, out string top)
        {
            var found = Head.Matches(text);
            top = found.Count > 0 ? text.Substring(0, found[0].Index) : text;
            var all = new List<Piece>();
            for (int i = 0; i < found.Count; i++)
            {
                int end = i + 1 < found.Count ? found[i + 1].Index : text.Length;
                all.Add(new Piece { Kind = found[i].Groups[1].Value, Id = found[i].Groups[2].Value, Text = text.Substring(found[i].Index, end - found[i].Index) });
            }
            var byId = all.ToDictionary(p => p.Id);
            foreach (Piece one in all.Where(p => p.Kind == "4" || p.Kind == "224"))
            {
                string father = one.Of("m_Father");
                if (father == "0" || father != null && !byId.ContainsKey(father)) Name(one, "", 0, byId);
            }
            return all;
        }

        private static void Name(Piece transform, string under, int turn, Dictionary<string, Piece> byId)
        {
            string id = transform.Of("m_GameObject");
            if (id == null || !byId.TryGetValue(id, out Piece thing)) return; // of a prefab in this one
            string key = under + "/" + Called(thing) + (turn > 0 ? "~" + turn : "");
            thing.Key = key;
            var kinds = new Dictionary<string, int>();
            foreach (Match m in Part.Matches(thing.Text))
            {
                if (!byId.TryGetValue(m.Groups[1].Value, out Piece part)) continue;
                string kind = part.Kind == "114" ? Regex.Match(part.Text, @"^  m_Script: \{.*?guid: (\w+)", RegexOptions.Multiline).Groups[1].Value : part.Kind;
                kinds.TryGetValue(kind, out int n);
                kinds[kind] = n + 1;
                part.Key = key + "|" + kind + (n > 0 ? "~" + n : "");
            }
            int start = transform.Text.IndexOf("\n  m_Children:", System.StringComparison.Ordinal), stop = transform.Text.IndexOf("\n  m_Father:", System.StringComparison.Ordinal);
            if (start < 0 || stop < start) return;
            var names = new Dictionary<string, int>();
            foreach (Match m in Here.Matches(transform.Text.Substring(start, stop - start)))
            {
                if (!byId.TryGetValue(m.Groups[1].Value, out Piece child)) continue;
                string its = child.Of("m_GameObject");
                if (its == null || !byId.TryGetValue(its, out Piece held)) continue;
                names.TryGetValue(Called(held), out int n);
                names[Called(held)] = n + 1;
                Name(child, key, n, byId);
            }
        }

        private static string Called(Piece thing) => Regex.Match(thing.Text, @"^  m_Name: (.*)$", RegexOptions.Multiline).Groups[1].Value;
    }
}
