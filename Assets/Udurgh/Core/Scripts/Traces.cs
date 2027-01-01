using UdonSharp;
using UnityEngine;
using VRC.Dynamics;
using VRC.SDK3.UdonNetworkCalling;
using VRC.SDKBase;
using VRC.Udon.Common;
using VRC.Udon.Common.Interfaces;

/// <summary>
/// A surface that keeps the marks people leave on it for a while: a fogged window for fingers to draw
/// on, or ground that remembers where feet went. The marks live in a small one-channel picture that
/// is only redrawn while there is something to add or to fade, and Udurgh/Fogged or Udurgh/Surface
/// (its trace) shows it. Fingers come from contacts, which everybody feels for themselves. Somebody
/// at a desk has no fingers, so they draw where they look, and that is sent.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.NoVariableSync)]
public class Traces : UdonSharpBehaviour
{
    private const int Marks = 16;
    private const int Fingers = 8;
    private const int People = 80;
    // Between two lines in what is sent: no board is this wide.
    private const float Lift = 1000f;

    public Renderer shown;
    [Tooltip("Hidden/Udurgh/TraceStep")]
    public Material step;
    [Tooltip("Metres. The surface is this object's x and y, seen from +Z.")]
    public Vector2 size = Vector2.one;
    [Tooltip("Follow feet instead of fingers.")]
    public bool feet;
    [Tooltip("A board to draw on: a palm or a wet thing rubs out.")]
    public bool chalk;
    [Tooltip("Seconds until a mark is gone.")]
    public float regrows = 45f;
    public int pixels = 512;
    public AudioSource voice;
    public AudioClip squeak;

    private RenderTexture _a, _b;
    private MaterialPropertyBlock _block;
    private Vector4[] _marks;
    private float[] _radii;
    private int _count;
    private float _owed;
    private float _until = -1f;
    private int _tex, _marksId, _radiiId, _countId, _fadeId, _sizeId;

    private object[] _who;
    private float[] _wide;
    private Vector2[] _last;
    private bool[] _new;

    private bool _pen;
    private bool _penNew;
    private Vector2 _penLast;
    private Vector2[] _batch;
    private int _batched;
    private float _nextSend;
    private float _nextFeet;

    private VRCPlayerApi[] _people;
    private Vector2[] _step;
    private bool[] _left;

    private void Start()
    {
        _marks = new Vector4[Marks];
        _radii = new float[Marks];
        _tex = VRCShader.PropertyToID("_Trace");
        _marksId = VRCShader.PropertyToID("_UdonMarks");
        _radiiId = VRCShader.PropertyToID("_UdonRadii");
        _countId = VRCShader.PropertyToID("_UdonCount");
        _fadeId = VRCShader.PropertyToID("_UdonFade");
        _sizeId = VRCShader.PropertyToID("_UdonSize");
        _block = new MaterialPropertyBlock();
        _batch = new Vector2[Marks - 1];
        if (feet)
        {
            _people = new VRCPlayerApi[People];
            _step = new Vector2[People];
            _left = new bool[People];
        }
        else
        {
            _who = new object[Fingers];
            _wide = new float[Fingers];
            _last = new Vector2[Fingers];
            _new = new bool[Fingers];
        }
        VRCPlayerApi me = Networking.LocalPlayer;
        DisableInteractive = feet || !Utilities.IsValid(me) || me.IsUserInVR();
        Vector3 x = transform.right / size.x, y = transform.up / size.y, o = transform.position;
        shown.GetPropertyBlock(_block);
        _block.SetVector("_TraceU", new Vector4(x.x, x.y, x.z, 0.5f - Vector3.Dot(x, o)));
        _block.SetVector("_TraceV", new Vector4(y.x, y.y, y.z, 0.5f - Vector3.Dot(y, o)));
        _block.SetVector("_TraceSize", size);
        shown.SetPropertyBlock(_block);
    }

    // -- fingers ----------------------------------------------------------------------------------

    public override void OnContactEnter(ContactEnterInfo info)
    {
        if (feet || _who == null || !shown.gameObject.activeInHierarchy) return;
        float wide = 0.045f;
        foreach (string tag in info.matchingTags)
        {
            if (tag == "Finger" || tag == "Brush") { wide = 0.015f; break; }
            if (tag == "Hot" || tag == "Fire") { wide = 0.16f; break; }
            if (chalk && (tag == "Water" || tag == "Wet")) { wide = 0.07f; break; }
            // Something freezing fogs the lot over again.
            if (tag == "Cold" || tag == "Freezer") { _owed = 1f; _until = Time.time + 1f; return; }
        }
        for (int i = 0; i < Fingers; i++)
        {
            if (_who[i] != null) continue;
            _who[i] = info.contactSender;
            _wide[i] = wide;
            _new[i] = true;
            if (voice != null && squeak != null && wide < 0.02f)
            {
                voice.pitch = Random.Range(1.1f, 1.5f);
                voice.PlayOneShot(squeak, 0.25f);
            }
            return;
        }
    }

    public override void OnContactExit(ContactExitInfo info)
    {
        if (_who == null) return;
        for (int i = 0; i < Fingers; i++)
            if (_who[i] != null && (ContactSenderProxy)_who[i] == info.contactSender) _who[i] = null;
    }

    private void Follow()
    {
        for (int i = 0; i < Fingers; i++)
        {
            if (_who[i] == null) continue;
            ContactSenderProxy one = (ContactSenderProxy)_who[i];
            if (!one.isValid) { _who[i] = null; continue; }
            Vector3 p = transform.InverseTransformPoint(one.position);
            // Near is not touching: the palm behind a drawing finger must not wipe what it draws.
            if (Mathf.Abs(p.z) > (_wide[i] > 0.1f ? 0.3f : 0.045f)) { _new[i] = true; continue; }
            Vector2 at = new Vector2(p.x, p.y);
            if (_new[i]) _last[i] = at;
            else if ((at - _last[i]).sqrMagnitude < 0.000009f) continue;
            _new[i] = false;
            Mark(_last[i], at, chalk && _wide[i] > 0.02f ? -_wide[i] : _wide[i]);
            _last[i] = at;
        }
    }

    // -- somebody at a desk -----------------------------------------------------------------------

    public override void Interact()
    {
        _pen = true;
        _penNew = true;
        _batched = 0;
    }

    public override void InputUse(bool value, UdonInputEventArgs args)
    {
        if (!value && _pen)
        {
            _pen = false;
            Send();
        }
    }

    private void Pen()
    {
        VRCPlayerApi.TrackingData head = Networking.LocalPlayer.GetTrackingData(VRCPlayerApi.TrackingDataType.Head);
        Vector3 from = transform.InverseTransformPoint(head.position);
        Vector3 along = transform.InverseTransformDirection(head.rotation * Vector3.forward);
        if (Mathf.Abs(along.z) < 0.05f) return;
        float t = -from.z / along.z;
        if (t < 0f || t > 4f) return;
        Vector2 at = new Vector2(from.x + along.x * t, from.y + along.y * t);
        if (Mathf.Abs(at.x) > size.x * 0.5f || Mathf.Abs(at.y) > size.y * 0.5f) { _penNew = true; return; }
        if (_penNew)
        {
            _penLast = at;
            if (_batched > 0) Add(new Vector2(Lift, 0f));
        }
        else if ((at - _penLast).sqrMagnitude < 0.00002f) return;
        // Every batch begins where the last one ended, because somebody else's may come between.
        else if (_batched == 0) Add(_penLast);
        _penNew = false;
        Mark(_penLast, at, 0.013f);
        _penLast = at;
        Add(at);
        if (_batched > _batch.Length - 2 || Time.time > _nextSend && !Networking.IsClogged) Send();
    }

    private void Add(Vector2 at)
    {
        _batch[_batched] = at;
        _batched++;
    }

    private void Send()
    {
        if (_batched == 0) return;
        _nextSend = Time.time + 0.2f;
        Vector2[] line = new Vector2[_batched];
        for (int i = 0; i < _batched; i++) line[i] = _batch[i];
        _batched = 0;
        // An event and not a synced field: a field has one owner, and of two people drawing at once one would lose lines.
        SendCustomNetworkEvent(NetworkEventTarget.Others, nameof(Line), line);
    }

    [NetworkCallable(8)]
    public void Line(Vector2[] line)
    {
        if (_marks == null || line == null || !shown.gameObject.activeInHierarchy) return;
        for (int i = 0; i < line.Length; i++)
        {
            if (line[i].x >= Lift) continue;
            bool first = i == 0 || line[i - 1].x >= Lift;
            // The start of a line that goes on is drawn with the rest of it.
            if (first && i + 1 < line.Length && line[i + 1].x < Lift) continue;
            Mark(first ? line[i] : line[i - 1], line[i], 0.013f);
        }
    }

    // -- feet -------------------------------------------------------------------------------------

    private void Walkers()
    {
        if (Time.time < _nextFeet) return;
        _nextFeet = Time.time + 0.08f;
        int n = Mathf.Min(VRCPlayerApi.GetPlayerCount(), People);
        VRCPlayerApi.GetPlayers(_people);
        for (int i = 0; i < n; i++)
        {
            VRCPlayerApi one = _people[i];
            if (!Utilities.IsValid(one)) continue;
            Vector3 p = transform.InverseTransformPoint(one.GetPosition());
            if (Mathf.Abs(p.x) > size.x * 0.5f || Mathf.Abs(p.y) > size.y * 0.5f || p.z < -1.2f || p.z > 0.6f) continue;
            int slot = one.playerId % People;
            Vector2 at = new Vector2(p.x, p.y), went = at - _step[slot];
            float far = went.magnitude;
            if (far < 0.36f) continue;
            _step[slot] = at;
            if (far > 2f) continue;
            Vector2 ahead = went / far;
            _left[slot] = !_left[slot];
            Vector2 foot = at + new Vector2(-ahead.y, ahead.x) * (_left[slot] ? 0.085f : -0.085f);
            Mark(foot - ahead * 0.08f, foot + ahead * 0.08f, 0.075f);
        }
    }

    // -- the picture ------------------------------------------------------------------------------

    private void Mark(Vector2 from, Vector2 to, float radius)
    {
        _until = Time.time + regrows * 1.1f;
        if (_count >= Marks) return;
        _marks[_count] = new Vector4(from.x, from.y, to.x, to.y);
        _radii[_count] = radius;
        _count++;
    }

    private void Update()
    {
        if (!shown.gameObject.activeInHierarchy)
        {
            _pen = false;
            return;
        }
        if (feet) Walkers();
        else
        {
            Follow();
            if (_pen) Pen();
        }
        if (Time.time > _until)
        {
            _owed = 0f;
            return;
        }
        _owed += Time.deltaTime / regrows;
        // Eight bits cannot hold a smaller step than this, and between steps there is nothing to do.
        bool fade = _owed >= 0.02f;
        if (_count == 0 && !fade) return;
        if (_a == null)
        {
            float most = Mathf.Max(size.x, size.y);
            int w = Mathf.Max(16, Mathf.RoundToInt(pixels * size.x / most)), h = Mathf.Max(16, Mathf.RoundToInt(pixels * size.y / most));
            _a = Sheet(w, h);
            _b = Sheet(w, h);
        }
        step.SetVectorArray(_marksId, _marks);
        step.SetFloatArray(_radiiId, _radii);
        step.SetFloat(_countId, _count);
        step.SetFloat(_fadeId, fade ? _owed : 0f);
        step.SetVector(_sizeId, size);
        VRCGraphics.Blit(_a, _b, step);
        RenderTexture now = _b;
        _b = _a;
        _a = now;
        shown.GetPropertyBlock(_block);
        _block.SetTexture(_tex, _a);
        shown.SetPropertyBlock(_block);
        if (fade) _owed = 0f;
        _count = 0;
    }

    private RenderTexture Sheet(int w, int h)
    {
        RenderTexture t = new RenderTexture(w, h, 0, RenderTextureFormat.R8, RenderTextureReadWrite.Linear);
        t.wrapMode = TextureWrapMode.Clamp;
        t.Create();
        VRCGraphics.Blit(Texture2D.blackTexture, t);
        return t;
    }
}
