using UdonSharp;
using UnityEngine;
using UnityEngine.UI;
using VRC.SDK3.Components;
using VRC.SDK3.StringLoading;
using VRC.SDKBase;
using VRC.Udon.Common.Interfaces;

/// <summary>
/// There are two of these. One takes wishes for this world, and what is broken in it. The other takes links to worlds that
/// people would like to go to together, and opens the way to them. What they list is kept on a server (server/README.md). Whoever walks up to it, or writes on it, fetches the list and hands it to
/// everybody else, so people whose VRChat does not fetch from strangers can read it all the same.
///
/// The address of a page cannot be put together while the world runs: it has to have been typed. So
/// the field really holds the board's address with the request on the end of it, and people are shown the end.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Board : UdonSharpBehaviour
{
    [Tooltip("Takes worlds, and has rows and a way. If not, it takes wishes, and has a list.")]
    public bool hops;
    [Tooltip("Ends in a question mark. What is asked goes after it.")]
    public VRCUrl address;
    [Tooltip("The same with one more letter: space to tilde.")]
    public VRCUrl[] lettered;
    [Tooltip("Noughts, as long as the address, and one longer. See Put().")]
    public VRCUrl gauge;
    public VRCUrl longer;
    [Tooltip("Letters that go on the slip.")]
    public int fits = 58;

    [Header("On the wall")]
    public VRCUrlInputField field;
    public Text written;
    public Text hint;
    public Text list;
    [Tooltip("Shown while there is something to send.")]
    public GameObject ready;
    public AudioSource voice;
    public AudioClip scratch;
    public AudioClip chime;
    public AudioClip refuse;

    [Header("Only for worlds: those that are waiting")]
    [Tooltip("What each is called, a line each. Pressing one is _Pick0 and so on.")]
    public Text[] rows;
    [Tooltip("The number of each, which is lit for the one the way leads to.")]
    public Text[] marks;
    [Tooltip("How many more there are.")]
    public Text more;
    public Color lit = Color.white;
    public Color dull = Color.gray;
    [Tooltip("The number of one that has been chosen for the next hop.")]
    public Color next = Color.green;
    public Color plain = Color.yellow;

    [Header("Only for worlds: the way out")]
    public VRCPortalMarker way;
    public AudioClip opens;
    [Tooltip("Seconds that it stands open.")]
    public float stays = 120f;

    private const float Stale = 120f;
    private const int Most = 8;

    [UdonSynced] private string _list = "";
    [UdonSynced] private string _chosen = "";
    [UdonSynced] private double _until;

    private string[] _worlds = new string[0];
    private string[] _names = new string[0];
    private bool[] _next = new bool[0];
    private string _text = "";
    private string _said = "";
    private int _letter;
    private bool _mending;
    private bool _asking;
    private float _asked = -999f;
    private float _read = -999f;

    private void Start()
    {
        hint.text = Invites();
        Clear();
        Show();
        Way();
    }

    // -- reading ----------------------------------------------------------------------------------

    public override void OnPlayerTriggerEnter(VRCPlayerApi player)
    {
        if (!Utilities.IsValid(player) || !player.isLocal) return;
        if (_text.Length == 0) Clear();
        // Somebody else may have fetched it for everyone a moment ago.
        if (_asking || Time.time - _read < Stale || Time.time - _asked < 10f) return;
        _said = "";
        Ask(address);
    }

    private void Ask(VRCUrl url)
    {
        _asking = true;
        _asked = Time.time;
        VRCStringDownloader.LoadUrl(url, (IUdonEventReceiver)this);
    }

    public override void OnStringLoadSuccess(IVRCStringDownload result)
    {
        _asking = false;
        string page = result.Result;
        int end = page.IndexOf('\n');
        string how = end < 0 ? page : page.Substring(0, end);
        if (how != "board" && how != "added" && how != "empty" && how != "wait" && how != "full" && how != "link" && how != "world" && how != "hop")
        {
            Fail();
            return;
        }
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        _list = end < 0 ? "" : page.Substring(end + 1);
        RequestSerialization();
        Show();
        string world = World(_said);
        bool asked = _said.Length > 0;
        _said = "";
        if (!asked)
        {
            hint.text = Invites();
            return;
        }
        if (how == "added") hint.text = "Thank you";
        else if (how == "wait") hint.text = "In a little while, please";
        else if (how == "full") hint.text = "There is no more room for now";
        else if (how == "link") hint.text = "Only links to worlds on vrchat.com";
        else if (how == "world") hint.text = "Only worlds go here. Wishes go on the big board";
        else if (how == "hop") hint.text = "Worlds go on the desk by the arch";
        else hint.text = Invites();
        voice.PlayOneShot(how == "added" ? chime : refuse);
        if (hops && world.Length > 0) Choose(world);
    }

    public override void OnStringLoadError(IVRCStringDownload result)
    {
        _asking = false;
        Fail();
        if (result.ErrorCode == 429) hint.text = "In a little while, please";
        else if (result.ErrorCode >= 500) hint.text = "The board is not well. Later, please";
    }

    private string Invites()
    {
        return hops ? "A link to a world you would like to go to" : "A wish for this world, or  bug: what is broken";
    }

    private void Fail()
    {
        if (_list.Length == 0)
        {
            // Nothing is known, which is not the same as nothing being there.
            if (list != null) list.text = "";
            if (more != null) more.text = "";
        }
        // Which of the two it was, nobody is told.
        hint.text = "No answer. Allow Untrusted URLs in your settings; if you do, the server is away";
        string world = World(_said);
        if (_said.Length > 0) voice.PlayOneShot(refuse);
        _said = "";
        // A way needs no server.
        if (hops && world.Length > 0) Choose(world);
    }

    public override void OnDeserialization()
    {
        Show();
        Way();
    }

    private void Show()
    {
        if (_list.Length > 0) _read = Time.time;
        string[] lines = _list.Split('\n');
        string all = "";
        int asks = 0;
        int many = 0;
        string[] found = new string[lines.Length];
        string[] names = new string[lines.Length];
        string[] counts = new string[lines.Length];
        bool[] next = new bool[lines.Length];
        foreach (string line in lines)
        {
            string[] cell = line.Split('\t');
            if (cell.Length == 3 && (cell[0] == "r" || cell[0] == "b"))
            {
                if (asks >= Most) continue;
                asks++;
                all += (cell[1] == "1" ? "✓  " : cell[1] == "2" ? "…  " : "•  ") + (cell[0] == "b" ? "Broken: " : "") + cell[2] + "\n";
            }
            else if (cell.Length == 2 && cell[0] == "c" || cell.Length == 3 && cell[0] == "v")
            {
                string about = World(cell[1]);
                for (int i = 0; i < many; i++)
                {
                    if (found[i] != about) continue;
                    if (cell[0] == "c") next[i] = true;
                    else if (cell[2].Length < 3) counts[i] = cell[2];
                }
            }
            else if (cell.Length == 3 && cell[0] == "n")
            {
                // What the world whose line came before it is called.
                string called = World(cell[1]);
                for (int i = 0; i < many; i++)
                    if (found[i] == called) names[i] = cell[2];
            }
            else if (cell.Length == 2 && cell[0] == "w")
            {
                string world = World(cell[1]);
                if (world.Length > 0)
                {
                    found[many] = world;
                    many++;
                }
            }
        }
        if (list != null) list.text = asks == 0 ? "Nothing yet. What would you like?" : all;
        _worlds = new string[many];
        _names = new string[many];
        _next = new bool[many];
        for (int i = 0; i < many; i++)
        {
            _worlds[i] = found[i];
            _names[i] = names[i];
            if (string.IsNullOrEmpty(_names[i])) _names[i] = "somewhere, " + found[i].Substring(5, 8);
            if (_names[i].Length > 34) _names[i] = _names[i].Substring(0, 33) + "…";
            if (!string.IsNullOrEmpty(counts[i])) _names[i] += "  ×" + counts[i];
            _next[i] = next[i];
        }
        Waiting();
    }

    /// <summary>The list by the way out.</summary>
    private void Waiting()
    {
        if (!hops || rows == null) return;
        for (int i = 0; i < rows.Length; i++)
        {
            bool one = i < _worlds.Length;
            bool there = one && way.gameObject.activeSelf && _worlds[i] == _chosen;
            rows[i].text = one ? _names[i] : "";
            rows[i].color = there ? lit : dull;
            marks[i].text = one ? (i + 1).ToString() : "";
            marks[i].color = there ? lit : one && _next[i] ? next : plain;
        }
        if (more != null) more.text = _worlds.Length == 0 ? "Nowhere yet" : _worlds.Length > rows.Length ? "and " + (_worlds.Length - rows.Length) + " more" : "";
    }

    public void _Pick0() { Pick(0); }
    public void _Pick1() { Pick(1); }
    public void _Pick2() { Pick(2); }
    public void _Pick3() { Pick(3); }
    public void _Pick4() { Pick(4); }
    public void _Pick5() { Pick(5); }
    public void _Pick6() { Pick(6); }
    public void _Pick7() { Pick(7); }

    private void Pick(int row)
    {
        if (row < _worlds.Length) Choose(_worlds[row]);
    }

    // -- writing ----------------------------------------------------------------------------------

    /// <summary>The field's text changed.</summary>
    public void _Written()
    {
        if (_mending) return;
        _text = field.GetUrl().Get();
        if (!Addressed())
        {
            // A click selects everything in a field, and the first letter then takes the address's place.
            _letter = _text.Length == 1 ? _text[0] - ' ' : -1;
            _mending = true;
            if (_letter >= 0 && _letter < lettered.Length) Put(longer, lettered[_letter]);
            else Put(gauge, address);
            _mending = false;
            _text = field.GetUrl().Get();
        }
        _text = Addressed() ? _text.Substring(address.Get().Length) : "";
        Look();
    }

    /// <summary>The field let go. Only the enter key sends: clicking elsewhere does not.</summary>
    public void _Left()
    {
        if (Input.GetKey(KeyCode.Return) || Input.GetKey(KeyCode.KeypadEnter)) _Send();
    }

    public void _Send()
    {
        if (_asking) return;
        VRCUrl url = field.GetUrl();
        _text = url.Get();
        if (!Addressed() || _text.Substring(address.Get().Length).Trim().Length == 0)
        {
            Clear();
            return;
        }
        _said = _text.Substring(address.Get().Length);
        if (!hops && _said.IndexOf('#') >= 0)
        {
            // It is the end of an address, and nothing from there on would ever arrive.
            _said = "";
            hint.text = "Without the # sign, please";
            voice.PlayOneShot(refuse);
            return;
        }
        voice.PlayOneShot(scratch);
        hint.text = "…";
        Ask(url);
        Clear();
    }

    private bool Addressed()
    {
        string start = address.Get();
        return _text.Length >= start.Length && _text.Substring(0, start.Length) == start;
    }

    private void Clear()
    {
        _mending = true;
        Put(gauge, address);
        _mending = false;
        _text = "";
        Look();
    }

    // Puts an address in the field with the caret at its end. There is no way to move the caret from here,
    // but a field that checks what it is given puts it there: so first something as long that passes, checked.
    private void Put(VRCUrl first, VRCUrl then)
    {
        field.characterValidation = VRCUrlInputField.CharacterValidation.Alphanumeric;
        field.SetUrl(first);
        field.characterValidation = VRCUrlInputField.CharacterValidation.None;
        field.SetUrl(then);
    }

    private void Look()
    {
        // The end of it, if it is longer than the slip of paper.
        written.text = _text.Length > fits ? "…" + _text.Substring(_text.Length - fits + 1) : _text;
        hint.enabled = _text.Length == 0;
        ready.SetActive(_text.Trim().Length > 0);
    }

    // -- going ------------------------------------------------------------------------------------

    /// <summary>The next of the worlds that were asked for, newest first.</summary>
    public void _Another()
    {
        if (_worlds.Length == 0)
        {
            hint.text = "A link to a world, written here, opens the way";
            return;
        }
        int at = -1;
        if (way.gameObject.activeSelf)
            for (int i = 0; i < _worlds.Length; i++)
                if (_worlds[i] == _chosen) at = i;
        Choose(_worlds[(at + 1) % _worlds.Length]);
    }

    private void Choose(string world)
    {
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        _chosen = world;
        _until = Networking.GetServerTimeInSeconds() + stays;
        RequestSerialization();
        Way();
    }

    /// <summary>Opens it or shuts it, for this player.</summary>
    public void _Way()
    {
        Way();
    }

    private void Way()
    {
        if (!hops) return;
        string world = World(_chosen);
        float left = (float)Networking.CalculateServerDeltaTime(_until, Networking.GetServerTimeInSeconds());
        // The clock is everybody's; the number came from somebody.
        if (world.Length == 0 || left <= 0f || left > stays + 30f)
        {
            way.gameObject.SetActive(false);
            Waiting();
            return;
        }
        SendCustomEventDelayedSeconds(nameof(_Way), left + 0.5f);
        if (way.gameObject.activeSelf && way.roomId == world) return;
        way.gameObject.SetActive(true);
        way.roomId = world;
        way.RefreshPortal();
        Waiting();
        voice.PlayOneShot(opens);
    }

    /// <summary>The id of a world somewhere in the text, or nothing. All of this comes from other people.</summary>
    private string World(string text)
    {
        const int length = 41;
        string low = text.ToLower();
        int at = low.IndexOf("wrld_");
        if (at < 0 || low.Length < at + length) return "";
        string id = low.Substring(at, length);
        for (int i = 5; i < length; i++)
        {
            char c = id[i];
            bool dash = i == 13 || i == 18 || i == 23 || i == 28;
            if (dash ? c != '-' : !(c >= '0' && c <= '9' || c >= 'a' && c <= 'f')) return "";
        }
        return id;
    }
}
