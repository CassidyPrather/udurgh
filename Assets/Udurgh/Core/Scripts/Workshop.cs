using UdonSharp;
using UnityEngine;
using UnityEngine.UI;
using VRC.SDK3.StringLoading;
using VRC.SDKBase;
using VRC.Udon.Common.Interfaces;

/// <summary>
/// The boards in the dev room: what wants testing, with two buttons for whoever has tried it, and a page from the server with the
/// newest version, what it is made of, what is open on GitHub, the latest changes and how the server is (server/dev.py). How
/// the world runs for whoever is looking is counted here. It all stops when nobody is in the room.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Workshop : UdonSharpBehaviour
{
    public RoomDirector director;
    public int room;
    public VRCUrl tests;
    public VRCUrl page;
    [Tooltip("The address that says a test works, for each number that a test can have. One that says it does not follows it.")]
    public VRCUrl[] answers;

    [Header("What wants testing, a row each")]
    public GameObject[] rows;
    public Text[] what;
    public Text[] works;
    public Text[] fails;
    public Text note;

    [Header("The other boards")]
    public Text issues;
    public Text changes;
    public Text stamp;
    public Text health;
    public Text[] sizes;
    [Tooltip("Five to a ring, each on top of the one before: it is filled as far as all up to it together")]
    public Image[] slices;
    public Text[] legends;
    public Text many;
    public Text running;

    private const int Slices = 5;
    private int[] _numbers;
    private int _asking;
    private int _answer = -1;
    private float _next;
    private float _tests = -1000f, _page = -1000f;
    private bool _here;
    private int _frames;
    private float _since, _worst, _shown;

    private void Start()
    {
        _numbers = new int[rows.Length];
        foreach (GameObject row in rows) row.SetActive(false);
    }

    private void Update()
    {
        bool here = director.here == room;
        if (here != _here)
        {
            _here = here;
            _frames = 0;
            _since = Time.unscaledTime;
            _worst = 0f;
        }
        if (!here) return;
        Count();
        // VRChat lets nobody fetch more than one page in five seconds, whoever asks.
        if (_asking != 0 || Time.time < _next) return;
        if (_answer >= 0)
        {
            Ask(1, answers[_answer]);
            _answer = -1;
        }
        else if (Time.time - _tests > 60f) Ask(1, tests);
        else if (Time.time - _page > 300f) Ask(2, page);
    }

    private void Ask(int which, VRCUrl url)
    {
        _asking = which;
        _next = Time.time + 6f;
        if (which == 1) _tests = Time.time;
        else _page = Time.time;
        VRCStringDownloader.LoadUrl(url, (IUdonEventReceiver)this);
    }

    public override void OnStringLoadSuccess(IVRCStringDownload result)
    {
        int asked = _asking;
        _asking = 0;
        if (asked == 1) Tests(result.Result);
        else if (asked == 2) Page(result.Result);
    }

    public override void OnStringLoadError(IVRCStringDownload result)
    {
        if (_asking == 1 && !rows[0].activeSelf) note.text = "The server does not answer";
        _asking = 0;
    }

    // -- what wants testing -----------------------------------------------------------------------

    private void Tests(string all)
    {
        string[] lines = all.Split('\n');
        int n = 0;
        foreach (string line in lines)
        {
            string[] cell = line.Split('\t');
            if (cell.Length < 5 || cell[0] != "t" || n >= rows.Length) continue;
            // Not straight into the array: Udon leaves that as it was, and says nothing.
            int number;
            if (!int.TryParse(cell[1], out number)) continue;
            _numbers[n] = number;
            works[n].text = cell[2];
            fails[n].text = cell[3];
            what[n].text = cell[4];
            rows[n].SetActive(true);
            n++;
        }
        note.text = n > 0 ? "" : "Nothing to test";
        for (; n < rows.Length; n++) rows[n].SetActive(false);
    }

    public void _Works0() { Say(0, 0); }
    public void _Works1() { Say(1, 0); }
    public void _Works2() { Say(2, 0); }
    public void _Works3() { Say(3, 0); }
    public void _Works4() { Say(4, 0); }
    public void _Works5() { Say(5, 0); }
    public void _Works6() { Say(6, 0); }
    public void _Works7() { Say(7, 0); }
    public void _Works8() { Say(8, 0); }
    public void _Fails0() { Say(0, 1); }
    public void _Fails1() { Say(1, 1); }
    public void _Fails2() { Say(2, 1); }
    public void _Fails3() { Say(3, 1); }
    public void _Fails4() { Say(4, 1); }
    public void _Fails5() { Say(5, 1); }
    public void _Fails6() { Say(6, 1); }
    public void _Fails7() { Say(7, 1); }
    public void _Fails8() { Say(8, 1); }

    private void Say(int row, int how)
    {
        int at = (_numbers[row] - 1) * 2 + how;
        if (at < 0 || at >= answers.Length) return;
        _answer = at;
        // The server's own count comes in a few seconds.
        (how == 0 ? works : fails)[row].text = "…";
    }

    // -- the page ---------------------------------------------------------------------------------

    private void Page(string all)
    {
        string[] lines = all.Split('\n');
        if (lines[0] != "dev 1") return;
        string open = "", latest = "", server = "", counted = "";
        int opened = 0, changed = 0;
        float[] whole = new float[2], sum = new float[2];
        int[] slice = new int[2];
        string[] legend = { "", "" };
        foreach (string line in lines)
        {
            string[] cell = line.Split('\t');
            string kind = cell[0];
            if (kind == "i" && cell.Length > 2 && opened++ < 9) open += "#" + cell[1] + "  " + cell[2] + "\n";
            else if (kind == "c" && cell.Length > 2 && changed++ < 8) latest += cell[1].Substring(Mathf.Min(5, cell[1].Length)) + "  " + cell[2] + "\n";
            else if (kind == "h" && cell.Length > 3) server += (cell[3] == "ok" ? "●  " : "○  ") + cell[1] + "  " + cell[2] + "\n";
            else if (kind == "m" && cell.Length > 2) counted += Spaced(cell[2]) + " " + cell[1] + "\n";
            else if (kind == "v" && cell.Length > 5)
                stamp.text = "Version " + cell[1] + " on PC, " + cell[2] + " on Quest\n" + cell[3].Replace("T", ", ").Replace("Z", " UTC") + "\n" + cell[4];
            else if (kind == "d" && cell.Length > 3)
            {
                int which = cell[1] == "pc" ? 0 : 1;
                whole[which] = Number(cell[3]);
                sizes[which].text = (which == 0 ? "PC\n" : "Quest\n") + cell[2] + " MB";
            }
            else if (kind == "p" && cell.Length > 3)
            {
                int which = cell[1] == "pc" ? 0 : 1;
                if (slice[which] >= Slices || whole[which] <= 0f) continue;
                float share = Number(cell[3]) / whole[which];
                sum[which] += share;
                slices[which * Slices + slice[which]].fillAmount = sum[which];
                legends[which * Slices + slice[which]].text = cell[2] + "  " + Mathf.RoundToInt(share * 100f) + "%";
                slice[which]++;
            }
        }
        issues.text = open;
        changes.text = latest;
        health.text = server;
        many.text = counted;
    }

    /// <summary>With a point, wherever whoever reads it is from.</summary>
    private float Number(string text)
    {
        string[] parts = text.Split('.');
        int before, after = 0;
        if (!int.TryParse(parts[0], out before)) return 0f;
        if (parts.Length < 2 || !int.TryParse(parts[1], out after)) return before;
        return before + after / Mathf.Pow(10f, parts[1].Length);
    }

    private string Spaced(string number)
    {
        string to = "";
        for (int i = 0; i < number.Length; i++)
        {
            if (i > 0 && (number.Length - i) % 3 == 0) to += ",";
            to += number.Substring(i, 1);
        }
        return to;
    }

    // -- how it runs here -------------------------------------------------------------------------

    private void Count()
    {
        _frames++;
        _worst = Mathf.Max(_worst, Time.unscaledDeltaTime);
        float now = Time.unscaledTime;
        if (now - _shown < 1f || now <= _since) return;
        float seconds = now - _since;
        running.text = Mathf.RoundToInt(_frames / seconds) + " frames a second here\n"
            + "slowest " + (_worst * 1000f).ToString("F0") + " ms\n"
            + VRCPlayerApi.GetPlayerCount() + " people in this instance\n"
            + "you have been in it for " + Mathf.FloorToInt(Time.timeSinceLevelLoad / 60f) + " min";
        _shown = now;
        if (seconds < 5f) return;
        _frames = 0;
        _since = now;
        _worst = 0f;
    }
}
