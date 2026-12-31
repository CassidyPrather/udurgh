using System;
using UdonSharp;
using UnityEngine;
using UnityEngine.UI;
using VRC.SDK3.StringLoading;
using VRC.SDKBase;
using VRC.Udon.Common.Interfaces;

/// <summary>
/// Everything that hangs on a wall. None of it is in the world: what hangs where is on the server (server/art.py), and is
/// fetched when somebody comes into the room, a page at a time, and let go of a while after they have left it. A page is the
/// places of one room, or of one wall of a big one. The pictures come packed for the graphics card, since what VRChat makes of an
/// image by itself takes five times the memory. A hand held to a picture shows whose it is.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Gallery : UdonSharpBehaviour
{
    public RoomDirector director;

    [Header("A page of places each")]
    [Tooltip("Which of the pages have anything on them")]
    public VRCUrl index;
    public string[] names;
    public VRCUrl[] pages;
    public int[] rooms;
    public Vector3[] middles;
    [Tooltip("The first place of each page. Its last is the one before the next page's first.")]
    public int[] firsts;

    [Header("A place each")]
    public string[] places;
    public MeshRenderer[] prints;
    [Tooltip("Metres that a picture may be wide and high there")]
    public Vector2[] sizes;
    [Tooltip("Whether the frame is ours. Then it takes the shape of the picture; or else the picture is cut to fit.")]
    public bool[] framed;
    [Tooltip("What the room itself has there")]
    public string[] titles;
    public string[] authors;

    [Header("The card beside a picture")]
    public Transform card;
    public Text title;
    public Text author;

    [Tooltip("In a big room, how near a page has to be to be fetched")]
    public float reach = 18f;
    [Tooltip("Seconds that a page stays after nobody needs it")]
    public float stays = 60f;

    private const int None = 0, Asked = 1, Here = 2;
    private int[] _state;
    private float[] _needed;
    private float[] _again;
    private Texture2D[] _shown;
    private string[] _titles;
    private string[] _authors;
    private Vector2[] _half;
    private Vector2[] _size;
    private MaterialPropertyBlock _paint;

    // Which page is on its way: -1 none, -2 the index.
    private int _asking = -1;
    private bool[] _full;
    private float _indexed;
    private bool _known;
    private string _page = "";
    private int _at;
    private int _hanging = -1;
    private int _rest;
    private float _look;
    private float _hand;
    private int _carded = -1;
    private VRCPlayerApi _me;
    private bool _vr;

    private void Start()
    {
        _me = Networking.LocalPlayer;
        _vr = Utilities.IsValid(_me) && _me.IsUserInVR();
        _state = new int[pages.Length];
        _full = new bool[pages.Length];
        _needed = new float[pages.Length];
        _again = new float[pages.Length];
        _shown = new Texture2D[places.Length];
        _titles = new string[places.Length];
        _authors = new string[places.Length];
        _half = new Vector2[places.Length];
        _size = new Vector2[places.Length];
        _paint = new MaterialPropertyBlock();
        for (int i = 0; i < places.Length; i++)
        {
            _titles[i] = titles[i];
            _authors[i] = authors[i];
            _half[i] = sizes[i] * 0.5f;
            _size[i] = sizes[i];
        }
        card.gameObject.SetActive(false);
    }

    private void Update()
    {
        if (_hanging >= 0)
        {
            // One every few frames: reading one takes a few thousandths of a second.
            _rest--;
            if (_rest <= 0) Next();
        }
        if (Time.time >= _look)
        {
            _look = Time.time + 0.5f;
            Look();
        }
        if (Time.time >= _hand)
        {
            _hand = Time.time + 0.1f;
            Card();
        }
    }

    // -- fetching ---------------------------------------------------------------------------------

    private void Look()
    {
        if (!Utilities.IsValid(_me)) return;
        // Again every ten minutes, for what somebody has hung since.
        if (_asking == -1 && _hanging < 0 && Time.time >= _indexed)
        {
            _indexed = Time.time + (_known ? 600f : 60f);
            _asking = -2;
            VRCStringDownloader.LoadUrl(index, (IUdonEventReceiver)this);
            return;
        }
        if (!_known) return;
        Vector3 at = _me.GetPosition();
        int best = -1;
        float nearest = 0f;
        for (int p = 0; p < pages.Length; p++)
        {
            bool near = rooms[p] == director.here || rooms[p] == director.peek;
            float far = near ? Vector3.Distance(at, middles[p]) : 0f;
            // The room behind a door is somewhere else altogether, so how far it is says nothing.
            if (near && rooms[p] == director.here && far > reach) near = false;
            if (near) _needed[p] = Time.time;
            else if (_state[p] == Here && _hanging != p && Time.time - _needed[p] > stays) Drop(p);
            if (!near || !_full[p] || _state[p] != None || Time.time < _again[p]) continue;
            if (rooms[p] != director.here) far += 1000f;
            if (best >= 0 && far >= nearest) continue;
            best = p;
            nearest = far;
        }
        if (best < 0 || _asking != -1 || _hanging >= 0) return;
        _asking = best;
        _state[best] = Asked;
        VRCStringDownloader.LoadUrl(pages[best], (IUdonEventReceiver)this);
    }

    public override void OnStringLoadSuccess(IVRCStringDownload result)
    {
        if (_asking == -2)
        {
            _asking = -1;
            string[] lines = result.Result.Split('\n');
            if (lines[0] != "art 1") return;
            _known = true;
            _indexed = Time.time + 600f;
            for (int p = 0; p < names.Length; p++) _full[p] = Array.IndexOf(lines, names[p]) > 0;
            return;
        }
        if (_asking < 0) return;
        int page = _asking;
        _asking = -1;
        _page = result.Result;
        if (_page.Length < 5 || _page.Substring(0, 5) != "art 1")
        {
            Later(page);
            return;
        }
        _state[page] = Here;
        _hanging = page;
        _at = _page.IndexOf('\n') + 1;
        _rest = 1;
    }

    public override void OnStringLoadError(IVRCStringDownload result)
    {
        if (_asking >= 0) Later(_asking);
        _asking = -1;
    }

    private void Later(int page)
    {
        _state[page] = None;
        _again[page] = Time.time + 90f;
        _page = "";
    }

    private void Next()
    {
        _rest = 4;
        int end = _at > 0 && _at < _page.Length ? _page.IndexOf('\n', _at) : -1;
        if (end < 0)
        {
            _hanging = -1;
            _page = "";
            return;
        }
        // The picture is most of the line, so only what stands before it is taken apart.
        string[] cell = new string[8];
        int from = _at;
        for (int i = 0; i < 8; i++)
        {
            int tab = _page.IndexOf('\t', from);
            if (tab < 0 || tab > end)
            {
                _at = end + 1;
                return;
            }
            cell[i] = _page.Substring(from, tab - from);
            from = tab + 1;
        }
        string data = _page.Substring(from, end - from);
        _at = end + 1;
        int place = Array.IndexOf(places, cell[0]);
        int wide, high, mips;
        if (place < firsts[_hanging] || place >= Last(_hanging)) return;
        if (!int.TryParse(cell[4], out wide) || !int.TryParse(cell[5], out high) || !int.TryParse(cell[6], out mips)) return;
        if (wide < 4 || high < 4 || wide > 2048 || high > 2048) return;
        TextureFormat format;
        if (cell[7] == "BC7") format = TextureFormat.BC7;
        else if (cell[7] == "ASTC_6x6") format = TextureFormat.ASTC_6x6;
        else return;
        byte[] bytes = Convert.FromBase64String(data);
        Texture2D picture = new Texture2D(wide, high, format, mips > 1, false);
        picture.LoadRawTextureData(bytes);
        picture.wrapMode = TextureWrapMode.Clamp;
        picture.filterMode = FilterMode.Trilinear;
        picture.anisoLevel = 8;
        picture.Apply(false, true);
        Hang(place, picture, (float)wide / high);
        _titles[place] = cell[1];
        _authors[place] = cell[2].Length > 0 && cell[3].Length > 0 ? cell[2] + ", " + cell[3] : cell[2] + cell[3];
    }

    private int Last(int page)
    {
        return page + 1 < firsts.Length ? firsts[page + 1] : places.Length;
    }

    private void Drop(int page)
    {
        _state[page] = None;
        for (int i = firsts[page]; i < Last(page); i++)
        {
            if (_shown[i] == null) continue;
            prints[i].gameObject.SetActive(false);
            Destroy(_shown[i]);
            _shown[i] = null;
            _titles[i] = titles[i];
            _authors[i] = authors[i];
            _size[i] = sizes[i];
        }
    }

    // -- hanging ----------------------------------------------------------------------------------

    private void Hang(int place, Texture2D picture, float shape)
    {
        MeshRenderer print = prints[place];
        Vector2 room = sizes[place];
        Vector4 cut = new Vector4(1, 1, 0, 0);
        if (framed[place])
        {
            Vector2 size = shape > room.x / room.y ? new Vector2(room.x, room.x / shape) : new Vector2(room.y * shape, room.y);
            Reshape(print, _half[place], size * 0.5f);
            _half[place] = size * 0.5f;
            _size[place] = size;
        }
        else
        {
            float own = room.x / room.y;
            if (shape > own) cut = new Vector4(own / shape, 1, (1 - own / shape) * 0.5f, 0);
            else cut = new Vector4(1, shape / own, 0, (1 - shape / own) * 0.5f);
        }
        print.GetPropertyBlock(_paint, 0);
        _paint.SetTexture("_MainTex", picture);
        _paint.SetVector("_MainTex_ST", cut);
        print.SetPropertyBlock(_paint, 0);
        if (_shown[place] != null) Destroy(_shown[place]);
        _shown[place] = picture;
        print.gameObject.SetActive(true);
    }

    /// <summary>Every point of a frame belongs to one of its corners, and goes where that corner goes.</summary>
    private void Reshape(MeshRenderer print, Vector2 was, Vector2 now)
    {
        Vector2 more = now - was;
        if (more.sqrMagnitude < 0.0000001f) return;
        Mesh mesh = print.GetComponent<MeshFilter>().sharedMesh;
        Vector3[] points = mesh.vertices;
        for (int i = 0; i < points.Length; i++)
        {
            Vector3 p = points[i];
            p.x += p.x > 0 ? more.x : -more.x;
            p.y += p.y > 0 ? more.y : -more.y;
            points[i] = p;
        }
        mesh.vertices = points;
        mesh.RecalculateBounds();
    }

    // -- the card ---------------------------------------------------------------------------------

    private void Card()
    {
        if (!Utilities.IsValid(_me) || director.here < 0) return;
        int found = -1;
        VRCPlayerApi.TrackingData head = _me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head);
        Vector3 left = Vector3.zero, right = Vector3.zero;
        if (_vr)
        {
            left = _me.GetTrackingData(VRCPlayerApi.TrackingDataType.LeftHand).position;
            right = _me.GetTrackingData(VRCPlayerApi.TrackingDataType.RightHand).position;
        }
        for (int p = 0; p < pages.Length && found < 0; p++)
        {
            if (rooms[p] != director.here) continue;
            for (int i = firsts[p]; i < Last(p); i++)
            {
                if (_titles[i].Length + _authors[i].Length == 0 || (_shown[i] == null && framed[i])) continue;
                Transform wall = prints[i].transform;
                if (Vector3.Distance(head.position, wall.position) > 2.6f + sizes[i].x * 0.5f) continue;
                if (_vr ? Over(wall, left, i) || Over(wall, right, i) : Faced(wall, head, i))
                {
                    found = i;
                    break;
                }
            }
        }
        if (found == _carded) return;
        _carded = found;
        card.gameObject.SetActive(found >= 0);
        if (found < 0) return;
        bool named = _titles[found].Length > 0;
        title.text = named ? _titles[found] : _authors[found];
        author.text = named ? _authors[found] : "";
        Transform at = prints[found].transform;
        // As large as suits the picture, just under it, and before whatever rail runs along the wall there.
        float large = Mathf.Clamp(Mathf.Max(_size[found].x, _size[found].y) / 0.8f, 0.12f, 1.25f);
        card.localScale = Vector3.one * large;
        card.rotation = at.rotation;
        card.position = at.position + at.rotation * new Vector3(0, -_size[found].y * 0.5f - 0.11f * large, 0.07f);
    }

    private bool Over(Transform wall, Vector3 hand, int place)
    {
        Vector3 p = wall.InverseTransformPoint(hand);
        return p.z > -0.05f && p.z < 0.16f && Mathf.Abs(p.x) < _size[place].x * 0.5f && Mathf.Abs(p.y) < _size[place].y * 0.5f;
    }

    /// <summary>Whoever has no hands looks straight at it from close by.</summary>
    private bool Faced(Transform wall, VRCPlayerApi.TrackingData head, int place)
    {
        Vector3 eye = wall.InverseTransformPoint(head.position);
        Vector3 way = wall.InverseTransformDirection(head.rotation * Vector3.forward);
        if (eye.z <= 0 || way.z >= -0.05f) return false;
        float far = -eye.z / way.z;
        if (far > 2.4f) return false;
        Vector3 p = eye + way * far;
        return Mathf.Abs(p.x) < _size[place].x * 0.5f && Mathf.Abs(p.y) < _size[place].y * 0.5f;
    }
}
