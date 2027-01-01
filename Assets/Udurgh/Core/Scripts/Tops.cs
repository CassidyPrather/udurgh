using UdonSharp;
using UnityEngine;
using VRC.SDK3.UdonNetworkCalling;
using VRC.SDKBase;
using VRC.Udon.Common.Interfaces;

/// <summary>
/// Spinning tops in a bowl. Pull a cord and its top drops in, goes round and round, knocks the others about, tires, falls over, and
/// is back under its launcher a little later. Every machine that can see the bowl works all of it out for itself; the one that
/// launched last tells the others a few times a second how it really went.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Tops : UdonSharpBehaviour
{
    [Tooltip("Pivot at the point, y up, where they wait. This object is the middle of the bowl, at its lowest.")]
    public Transform[] tops;
    [Tooltip("Pulled along their z.")]
    public Transform[] cords;
    [Tooltip("The floor: how far from the middle, and how high there.")]
    public float[] far;
    public float[] high;
    public float wide = 0.29f;
    public AudioSource[] voices;
    public AudioSource knocks;
    public AudioClip zip;
    public AudioClip[] clashes;
    public AudioClip falls;
    public ParticleSystem sparks;
    [Tooltip("Something that is only awake while the room is.")]
    public GameObject seen;

    private const float Step = 1f / 60f;
    private const float Tells = 0.25f;
    private const float Away = 42f;

    // For each: when it was let go by the clock that everybody shares, 0 while it waits; x, z and spin; and how it moves.
    [UdonSynced] private int[] _let;
    [UdonSynced] private Vector3[] _told;
    [UdonSynced] private Vector3[] _telling;

    private int[] _going;
    private Vector3[] _at;
    private Vector3[] _move;
    private float[] _spin;
    private float[] _angle;
    private float[] _down;
    private float[] _pulled;
    private bool[] _landed;
    private Vector3[] _home;
    private Quaternion[] _stood;
    private Vector3[] _cord;
    private bool _busy;
    private float _left;
    private float _tell;
    private float _knocked;
    private VRCPlayerApi[] _people;
    private int _many;
    private int _turn;

    private void Start()
    {
        Wake();
    }

    private void Wake()
    {
        if (_at != null) return;
        int n = tops.Length;
        _at = new Vector3[n];
        _move = new Vector3[n];
        _spin = new float[n];
        _angle = new float[n];
        _down = new float[n];
        _pulled = new float[n];
        _landed = new bool[n];
        _going = new int[n];
        _home = new Vector3[n];
        _stood = new Quaternion[n];
        _cord = new Vector3[n];
        _people = new VRCPlayerApi[82];
        for (int i = 0; i < n; i++)
        {
            _home[i] = transform.InverseTransformPoint(tops[i].position);
            _stood[i] = tops[i].localRotation;
            _cord[i] = cords[i].localPosition;
            _pulled[i] = 9f;
        }
        if (_let == null || _let.Length != n)
        {
            _let = new int[n];
            _told = new Vector3[n];
            _telling = new Vector3[n];
        }
    }

    public void _Pull0() { Pull(0); }
    public void _Pull1() { Pull(1); }
    public void _Pull2() { Pull(2); }
    public void _Pull3() { Pull(3); }

    private void Pull(int i)
    {
        Wake();
        if (i >= tops.Length || _let[i] != 0) return;
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        int now = Networking.GetServerTimeInMilliseconds();
        // Two people who pull at once both have it from the other this way. What is synced only knows of one of them.
        SendCustomNetworkEvent(NetworkEventTarget.All, nameof(Pulled), i, now == 0 ? 1 : now);
    }

    [NetworkCallable(8)]
    public void Pulled(int i, int when)
    {
        Wake();
        if (i < 0 || i >= tops.Length || _let[i] != 0) return;
        _let[i] = when;
        Let(i);
        if (Networking.IsOwner(gameObject)) Tell();
        Run();
    }

    /// <summary>Off its hooks: inwards, and round the way that it spins.</summary>
    private void Let(int i)
    {
        _going[i] = _let[i];
        _landed[i] = false;
        _down[i] = 0f;
        _spin[i] = 1f;
        _pulled[i] = 0f;
        _at[i] = _home[i];
        Vector3 inward = new Vector3(-_home[i].x, 0f, -_home[i].z).normalized;
        // Not twice the same way. Everybody has the same clock, and so the same luck.
        float luck = ((_let[i] & 1023) / 1023f - 0.5f) * 0.9f;
        _move[i] = inward * (2.5f + luck) + Vector3.Cross(Vector3.up, inward) * (1.7f - luck);
        if (seen == null || !seen.activeInHierarchy) return;
        knocks.transform.position = tops[i].position;
        knocks.pitch = 1f;
        knocks.PlayOneShot(zip);
    }

    private void Home(int i)
    {
        _going[i] = 0;
        _let[i] = 0;
        _spin[i] = 0f;
        tops[i].localPosition = tops[i].parent.InverseTransformPoint(transform.TransformPoint(_home[i]));
        tops[i].localRotation = _stood[i];
        voices[i].Stop();
    }

    private void Tell()
    {
        for (int i = 0; i < tops.Length; i++)
        {
            _told[i] = new Vector3(_at[i].x, _at[i].z, _spin[i]);
            _telling[i] = _move[i];
        }
        _tell = Time.time + Tells;
        RequestSerialization();
    }

    public override void OnDeserialization()
    {
        Wake();
        if (_let == null || _let.Length != tops.Length) return;
        bool any = false;
        int now = Networking.GetServerTimeInMilliseconds();
        for (int i = 0; i < tops.Length; i++)
        {
            if (_let[i] == 0)
            {
                if (_going[i] == 0) continue;
                // This was on its way before the cord was pulled.
                if (now - _going[i] < 2000)
                {
                    _let[i] = _going[i];
                    any = true;
                }
                else Home(i);
                continue;
            }
            any = true;
            bool old = now - _let[i] > 1500;
            if (_let[i] != _going[i] && !old) Let(i);
            if (old && (_let[i] != _going[i] || !_landed[i]))
            {
                // Going round for a while already, for whoever has just come in.
                _going[i] = _let[i];
                _landed[i] = true;
                _down[i] = 0f;
                _at[i] = new Vector3(_told[i].x, 0f, _told[i].y);
                _at[i].y = Height(Mathf.Sqrt(_told[i].x * _told[i].x + _told[i].y * _told[i].y));
            }
            if (!_landed[i]) continue;
            Vector3 off = new Vector3(_told[i].x - _at[i].x, 0f, _told[i].y - _at[i].z);
            // A little out is brought back over a few of these; a long way out was never right.
            _at[i] += off * (off.sqrMagnitude > 1f ? 1f : 0.45f);
            _move[i] = _telling[i];
            _spin[i] = _told[i].z;
        }
        if (any) Run();
    }

    /// <summary>From the room, for whoever has just come in.</summary>
    public void _RoomEntered()
    {
        Wake();
        for (int i = 0; i < tops.Length; i++)
            if (_let[i] != 0) Run();
    }

    private void Run()
    {
        if (_busy) return;
        _busy = true;
        _left = 0f;
        SendCustomEventDelayedFrames(nameof(_Step), 1);
    }

    public void _Step()
    {
        _busy = false;
        // Nobody here to see it. What is left of it is over by the clock, whoever comes back.
        bool awake = seen == null || seen.activeInHierarchy;
        bool any = false, mine = Networking.IsOwner(gameObject);
        int now = Networking.GetServerTimeInMilliseconds();
        for (int i = 0; i < tops.Length; i++)
        {
            if (_going[i] == 0) continue;
            float since = (now - _going[i]) * 0.001f;
            if (since > Away || since < -5f || (_down[i] > 7f && mine))
            {
                Home(i);
                if (mine) Tell();
                if (awake && sparks != null)
                {
                    sparks.transform.position = transform.TransformPoint(_home[i]) + Vector3.up * 0.2f;
                    sparks.Emit(6);
                }
                continue;
            }
            any = true;
        }
        for (int i = 0; i < tops.Length; i++)
            if (_pulled[i] < 1.6f) { any = true; Cord(i); }
        if (!any) return;
        _busy = true;
        if (!awake)
        {
            SendCustomEventDelayedSeconds(nameof(_Step), 1f);
            return;
        }
        if (mine && --_turn <= 0) People();
        _left = Mathf.Min(_left + Time.deltaTime, 0.1f);
        while (_left >= Step)
        {
            _left -= Step;
            Move(mine);
        }
        for (int i = 0; i < tops.Length; i++)
            if (_going[i] != 0) Show(i);
        if (mine && Time.time > _tell && !Networking.IsClogged) Tell();
        SendCustomEventDelayedFrames(nameof(_Step), 1);
    }

    private void People()
    {
        _turn = 10;
        _many = VRCPlayerApi.GetPlayerCount();
        VRCPlayerApi.GetPlayers(_people);
    }

    private void Cord(int i)
    {
        _pulled[i] += Time.deltaTime;
        float t = _pulled[i], out_ = t < 0.22f ? t / 0.22f : 1f - Mathf.SmoothStep(0f, 1f, (t - 0.35f) / 1.1f);
        cords[i].localPosition = _cord[i] + cords[i].localRotation * Vector3.forward * 0.45f * out_;
    }

    private void Move(bool mine)
    {
        int n = tops.Length;
        for (int i = 0; i < n; i++)
        {
            if (_going[i] == 0) continue;
            Vector3 at = _at[i], move = _move[i];
            float r = Mathf.Sqrt(at.x * at.x + at.z * at.z);
            Vector3 outward = r > 0.001f ? new Vector3(at.x / r, 0f, at.z / r) : Vector3.zero;
            if (!_landed[i])
            {
                move.y -= 9.8f * Step;
                at += move * Step;
                float floor = Height(r);
                if (at.y <= floor)
                {
                    at.y = floor;
                    if (move.y < -1f)
                    {
                        Knock(at, 0.5f, 0.75f, 5);
                        move.y *= -0.28f;
                    }
                    else
                    {
                        move.y = 0f;
                        _landed[i] = true;
                    }
                }
                _at[i] = at;
                _move[i] = move;
                continue;
            }
            float spin = _spin[i], slope = Slope(r);
            // Down the slope, and because it spins, along it too. That is what sends it round.
            Vector3 along = Vector3.Cross(Vector3.up, outward);
            move -= outward * slope * 5.2f * Step;
            move += along * slope * 4.4f * spin * Step;
            // A worn point wanders on the flat.
            float wander = _angle[i] * 0.0031f + i * 2.1f;
            move += new Vector3(Mathf.Cos(wander), 0f, Mathf.Sin(wander * 1.27f)) * 0.55f * spin * Step;
            move *= 1f - (spin > 0.09f ? 0.16f : 1.9f) * Step;
            move.y = 0f;
            at += move * Step;
            r = Mathf.Sqrt(at.x * at.x + at.z * at.z);
            float edge = far[far.Length - 1] - wide;
            if (r > edge)
            {
                outward = new Vector3(at.x / r, 0f, at.z / r);
                float into = Vector3.Dot(move, outward);
                at = outward * edge;
                if (into > 0f) move -= outward * into * 1.7f;
                if (into > 0.6f) Knock(at + outward * wide, 0.5f, 0.9f, 4);
            }
            at.y = Height(r);
            float was = spin;
            spin = Mathf.Max(0f, spin - (0.020f + 0.018f * (1f - spin)) * Step);
            if (spin <= 0.06f)
            {
                if (was > 0.06f || _down[i] == 0f)
                {
                    knocks.transform.position = transform.TransformPoint(at);
                    knocks.pitch = 0.9f;
                    knocks.PlayOneShot(falls, 0.7f);
                }
                spin = Mathf.Max(0f, spin - 0.05f * Step);
                _down[i] += Step;
            }
            _spin[i] = spin;
            _at[i] = at;
            _move[i] = move;
        }
        for (int i = 0; i < n; i++)
        {
            if (_going[i] == 0 || !_landed[i]) continue;
            for (int j = i + 1; j < n; j++)
                if (_going[j] != 0 && _landed[j]) Meet(i, j);
            if (mine) Feet(i);
        }
    }

    private void Meet(int i, int j)
    {
        Vector3 between = _at[j] - _at[i];
        between.y = 0f;
        float gap = between.magnitude;
        if (gap >= wide * 2f || gap < 0.0001f) return;
        between /= gap;
        Vector3 push = between * (wide * 2f - gap) * 0.5f;
        _at[i] -= push;
        _at[j] += push;
        float closing = Vector3.Dot(_move[i] - _move[j], between), spin = _spin[i] + _spin[j];
        if (closing < 0f) return;
        // They bounce, and what they spin with throws them apart and past each other.
        Vector3 kick = between * (closing * 0.95f + 0.75f * spin) + Vector3.Cross(Vector3.up, between) * 0.45f * spin;
        _move[i] = Vector3.ClampMagnitude(_move[i] - kick, 5f);
        _move[j] = Vector3.ClampMagnitude(_move[j] + kick, 5f);
        float cost = 0.012f + 0.012f * Mathf.Min(closing, 3f);
        // The slower one comes off worse.
        _spin[i] = Mathf.Max(0f, _spin[i] - cost * (_spin[i] < _spin[j] ? 1.5f : 0.8f));
        _spin[j] = Mathf.Max(0f, _spin[j] - cost * (_spin[j] < _spin[i] ? 1.5f : 0.8f));
        Knock((_at[i] + _at[j]) * 0.5f + Vector3.up * 0.18f, 0.45f + 0.2f * Mathf.Min(closing + spin * 0.4f, 2.5f), Random.Range(0.92f, 1.1f), 6 + Mathf.RoundToInt(5f * spin));
    }

    /// <summary>Whoever stands in the way is a post to them.</summary>
    private void Feet(int i)
    {
        for (int k = 0; k < _many; k++)
        {
            VRCPlayerApi one = _people[k];
            if (!Utilities.IsValid(one)) continue;
            Vector3 off = _at[i] - transform.InverseTransformPoint(one.GetPosition());
            if (off.y > 0.4f || off.y < -1.2f) continue;
            off.y = 0f;
            float gap = off.magnitude;
            if (gap >= wide + 0.16f || gap < 0.001f) continue;
            off /= gap;
            _at[i] += off * (wide + 0.16f - gap);
            float into = Vector3.Dot(_move[i], off);
            if (into > 0.2f) continue;
            _move[i] = Vector3.ClampMagnitude(_move[i] + off * (0.6f * _spin[i] - into * 1.7f), 5f);
            Knock(_at[i] + Vector3.up * 0.15f, 0.35f, 0.8f, 3);
        }
    }

    private void Knock(Vector3 at, float loud, float pitch, int bits)
    {
        if (Time.time < _knocked) return;
        _knocked = Time.time + 0.05f;
        Vector3 there = transform.TransformPoint(at);
        knocks.transform.position = there;
        knocks.pitch = pitch;
        knocks.PlayOneShot(clashes[Random.Range(0, clashes.Length)], loud);
        if (sparks == null) return;
        sparks.transform.position = there;
        sparks.Emit(bits);
    }

    private void Show(int i)
    {
        Transform top = tops[i];
        float spin = _spin[i], r = Mathf.Sqrt(_at[i].x * _at[i].x + _at[i].z * _at[i].z);
        _angle[i] = Mathf.Repeat(_angle[i] + (90f + 1500f * spin) * (spin > 0.001f ? 1f : 0f) * Time.deltaTime, 360000f);
        // Upright while it is quick. Then it nods, more and more slowly and further and further, until it is lying on its edge.
        float tired = Mathf.Clamp01(1f - spin * 1.9f), lie = Mathf.Clamp01(_down[i] / 0.8f);
        float lean = Mathf.Lerp(2f + 13f * tired * tired, 27f, lie);
        float nod = Mathf.Repeat(Time.time * Mathf.Lerp(150f, 420f, spin) * (1f - lie) + _at[i].x * 40f * lie, 360f);
        Vector3 outward = r > 0.001f ? new Vector3(_at[i].x / r, 0f, _at[i].z / r) : Vector3.forward;
        Quaternion ground = Quaternion.FromToRotation(Vector3.up, (Vector3.up - outward * Slope(r) * (_landed[i] ? 0.8f : 0f)).normalized);
        Quaternion turn = ground * Quaternion.AngleAxis(nod, Vector3.up) * Quaternion.AngleAxis(lean * (_landed[i] ? 1f : 0.3f), Vector3.right) * Quaternion.AngleAxis(_angle[i] - nod, Vector3.up);
        top.SetPositionAndRotation(transform.TransformPoint(_at[i]), transform.rotation * turn);
        AudioSource voice = voices[i];
        bool heard = _landed[i] && spin > 0.05f;
        if (heard != voice.isPlaying)
        {
            if (heard) voice.Play();
            else voice.Stop();
        }
        voice.pitch = 0.55f + 0.85f * spin;
        voice.volume = 0.05f + 0.30f * spin;
    }

    private float Height(float r)
    {
        for (int i = 1; i < far.Length; i++)
            if (r <= far[i]) return Mathf.Lerp(high[i - 1], high[i], (r - far[i - 1]) / (far[i] - far[i - 1]));
        return high[high.Length - 1];
    }

    private float Slope(float r)
    {
        // Under the whole width of its point, not at one place, or every joint in the floor is a kick.
        return (Height(r + 0.06f) - Height(Mathf.Max(0f, r - 0.06f))) / 0.12f;
    }
}
