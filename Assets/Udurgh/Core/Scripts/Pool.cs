using UdonSharp;
using UnityEngine;
using VRC.SDKBase;
using VRC.Udon.Common;

/// <summary>
/// The pool table. A shot is one speed for the white ball: everybody hears of it and rolls the same balls by PoolRules,
/// and once they rest, whoever shot says where. At a desk, with a cue in hand: look where the white ball should go, hold
/// the button for power, let go. With hands: hit it.
///
/// Its origin is the middle of the cloth. x is across, z is along.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Pool : UdonSharpBehaviour
{
    private const float R = 0.031f;

    [Tooltip("The white one first.")]
    public Transform[] balls;
    public VRC_Pickup[] cues;
    [Tooltip("The tip of a cue, in its own space.")]
    public Vector3 tip = new Vector3(0f, 1.45f, 0f);

    [Header("For whoever aims, at a desk")]
    [Tooltip("A metre along +Z, from its origin.")]
    public Transform line;
    [Tooltip("Where the white ball will be when it touches something.")]
    public Transform ghost;
    [Tooltip("A cue behind the white ball. Its tip is at its origin and it points along +Z.")]
    public Transform shown;

    public AudioSource voice;
    public AudioClip clack;
    public AudioClip cushion;
    public AudioClip pocket;

    [UdonSynced] private Vector2[] _sent = new Vector2[0];
    [UdonSynced] private int _sunk;
    [UdonSynced] private Vector2 _shot;
    [UdonSynced] private bool _rest = true;

    private float[] _x, _z, _u, _w, _heard;
    private bool[] _down;
    private VRCPlayerApi _me;
    private bool _rolling;
    private bool _mine;
    private bool _pending;
    private bool _placing;
    private bool _busy;
    private float _owed;
    private float _shotAt;
    private float _next;

    private bool _aiming;
    private bool _loading;
    private float _power;
    private Vector3 _along = Vector3.forward;
    private Vector3 _tipWas;
    private bool _tipKnown;

    private void Start()
    {
        _me = Networking.LocalPlayer;
        _x = new float[PoolRules.Balls];
        _z = new float[PoolRules.Balls];
        _u = new float[PoolRules.Balls];
        _w = new float[PoolRules.Balls];
        _down = new bool[PoolRules.Balls];
        _heard = new float[3];
        PoolRules.Rack(_x, _z, _u, _w, _down);
        Aids(false);
        if (_sent != null && _sent.Length == PoolRules.Balls) Read();
        Place(99f);
    }

    private bool Near(float far)
    {
        return Utilities.IsValid(_me) && (_me.GetPosition() - transform.position).sqrMagnitude < far * far;
    }

    // -- aiming -----------------------------------------------------------------------------------

    /// <summary>From the Relay of a cue: somebody here has just picked it up.</summary>
    public void _Taken()
    {
        _tipKnown = false;
        if (_aiming) return;
        _aiming = true;
        _Aim();
    }

    private VRC_Pickup Mine()
    {
        foreach (VRC_Pickup one in cues)
            if (one != null && one.IsHeld && Utilities.IsValid(one.currentPlayer) && one.currentPlayer.isLocal) return one;
        return null;
    }

    /// <summary>Runs only while the local player has a cue in their hand.</summary>
    public void _Aim()
    {
        VRC_Pickup cue = Mine();
        if (cue == null)
        {
            _aiming = false;
            _loading = false;
            Aids(false);
            return;
        }
        SendCustomEventDelayedFrames(nameof(_Aim), 1);
        bool ready = Near(3.2f) && !Taken();
        if (_me.IsUserInVR()) Strike(cue, ready);
        else Look(ready);
    }

    /// <summary>Whether the balls are rolling, or somebody else's shot has not come to rest yet.</summary>
    private bool Taken()
    {
        return _rolling || !_rest && Time.time < _shotAt + 25f && !Networking.IsOwner(gameObject);
    }

    private void Look(bool ready)
    {
        VRCPlayerApi.TrackingData head = _me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head);
        Vector3 from = transform.InverseTransformPoint(head.position), ray = transform.InverseTransformDirection(head.rotation * Vector3.forward);
        float far = ray.y < -0.02f ? (R - from.y) / ray.y : -1f;
        if (!ready || far < 0f || far > 6f)
        {
            _loading = false;
            Aids(false);
            return;
        }
        Vector3 white = new Vector3(_x[0], R, _z[0]), to = from + ray * far - white;
        to.y = 0f;
        // Looking straight at the ball says nothing about where it should go.
        if (to.magnitude > 0.06f) _along = to.normalized;
        if (_loading) _power = Mathf.Min(1f, _power + Time.deltaTime / 1.3f);
        float reach = PoolRules.Reach(_x, _z, _down, _along.x, _along.z);
        Quaternion turned = Quaternion.LookRotation(_along);
        line.localPosition = white + _along * R;
        line.localRotation = turned;
        line.localScale = new Vector3(1f, 1f, Mathf.Max(0.001f, reach - R));
        ghost.localPosition = white + _along * reach;
        shown.localPosition = white - _along * (R + 0.02f + 0.30f * (_loading ? _power : 0f)) + Vector3.up * 0.012f;
        shown.localRotation = turned * Quaternion.Euler(5f, 0f, 0f);
        Aids(true);
    }

    private void Aids(bool on)
    {
        if (line.gameObject.activeSelf == on) return;
        line.gameObject.SetActive(on);
        ghost.gameObject.SetActive(on);
        shown.gameObject.SetActive(on);
    }

    /// <summary>From the Relay: the button, with a cue in hand.</summary>
    public void _Use()
    {
        if (!Utilities.IsValid(_me) || _me.IsUserInVR() || !line.gameObject.activeSelf) return;
        _loading = true;
        _power = 0f;
    }

    public override void InputUse(bool value, UdonInputEventArgs args)
    {
        if (value || !_loading) return;
        _loading = false;
        Shoot(_along * Mathf.Lerp(0.35f, PoolRules.Fastest, _power * _power));
    }

    private void Strike(VRC_Pickup cue, bool ready)
    {
        Vector3 at = transform.InverseTransformPoint(cue.transform.TransformPoint(tip)), was = _tipWas;
        _tipWas = at;
        bool known = _tipKnown;
        _tipKnown = true;
        if (!ready || !known || Time.time < _next || Time.deltaTime <= 0f) return;
        Vector3 white = new Vector3(_x[0], R, _z[0]), went = at - was, speed = went / Time.deltaTime;
        speed.y = 0f;
        if (speed.magnitude < 0.15f || Vector3.Dot(speed, white - was) <= 0f) return;
        // A fast tip is past the ball by the next frame.
        float k = Mathf.Clamp01(Vector3.Dot(white - was, went) / went.sqrMagnitude);
        if ((was + went * k - white).magnitude > R + 0.009f) return;
        _me.PlayHapticEventInHand(cue.currentHand, 0.04f, 0.7f, 90f);
        Shoot(Vector3.ClampMagnitude(speed * 1.4f, PoolRules.Fastest));
    }

    // -- a shot -----------------------------------------------------------------------------------

    private void Shoot(Vector3 speed)
    {
        if (Taken() || _down[0]) return;
        _next = Time.time + 0.6f;
        _shot = new Vector2(speed.x, speed.z);
        _rest = false;
        _mine = true;
        Send();
        Begin();
    }

    private void Begin()
    {
        Aids(false);
        _u[0] = _shot.x;
        _w[0] = _shot.y;
        voice.PlayOneShot(clack, Mathf.Clamp01(_shot.magnitude * 0.25f));
        _pending = false;
        _placing = false;
        _rolling = true;
        _shotAt = Time.time;
        _owed = 0f;
        Run();
    }

    private void Run()
    {
        if (_busy) return;
        _busy = true;
        SendCustomEventDelayedFrames(nameof(_Roll), 1);
    }

    /// <summary>Runs only while a ball rolls, or is on its way to where it lies.</summary>
    public void _Roll()
    {
        _busy = false;
        if (_rolling)
        {
            // Slower than life on a slow machine, rather than slower still.
            _owed = Mathf.Min(_owed + Time.deltaTime, PoolRules.Tick * 7f);
            _heard[0] = 0f;
            _heard[1] = 0f;
            _heard[2] = 0f;
            while (_rolling && _owed >= PoolRules.Tick)
            {
                _owed -= PoolRules.Tick;
                _rolling = PoolRules.Step(_x, _z, _u, _w, _down, _heard);
            }
            if (_heard[0] > 0.05f) voice.PlayOneShot(clack, Mathf.Clamp01(_heard[0] * 0.4f));
            if (_heard[1] > 0.15f) voice.PlayOneShot(cushion, Mathf.Clamp01(_heard[1] * 0.15f));
            if (_heard[2] > 0f) voice.PlayOneShot(pocket, 0.8f);
            if (!_rolling) Rested();
        }
        if (Place(Time.deltaTime) || _rolling) Run();
        else _placing = false;
    }

    private void Rested()
    {
        if (_mine)
        {
            _mine = false;
            if (_down[0])
            {
                _down[0] = false;
                _x[0] = PoolRules.Spot(_x, _z, _down);
                _z[0] = PoolRules.WhiteAt;
            }
            _rest = true;
            Send();
        }
        else if (_pending) Read();
        _pending = false;
        _placing = true;
    }

    /// <summary>The wooden triangle on the wall.</summary>
    public void _Rack()
    {
        if (Taken()) return;
        PoolRules.Rack(_x, _z, _u, _w, _down);
        _rest = true;
        voice.PlayOneShot(pocket, 0.8f);
        Send();
        _placing = true;
        Run();
    }

    // -- everybody --------------------------------------------------------------------------------

    private void Send()
    {
        Networking.SetOwner(_me, gameObject);
        if (_sent == null || _sent.Length != PoolRules.Balls) _sent = new Vector2[PoolRules.Balls];
        _sunk = 0;
        for (int i = 0; i < PoolRules.Balls; i++)
        {
            _sent[i] = new Vector2(_x[i], _z[i]);
            if (_down[i]) _sunk |= 1 << i;
        }
        RequestSerialization();
    }

    private void Read()
    {
        for (int i = 0; i < PoolRules.Balls; i++)
        {
            _x[i] = _sent[i].x;
            _z[i] = _sent[i].y;
            _u[i] = 0f;
            _w[i] = 0f;
            _down[i] = (_sunk & 1 << i) != 0;
        }
    }

    /// <summary>Whoever took the shot has left before it came to rest. The rest of it is ours to say.</summary>
    public override void OnOwnershipTransferred(VRCPlayerApi player)
    {
        if (_x == null || _rest || _mine || !Utilities.IsValid(player) || !player.isLocal) return;
        _mine = true;
        if (_rolling) return;
        Rested();
        Run();
    }

    public override void OnDeserialization()
    {
        if (_x == null || _sent == null || _sent.Length != PoolRules.Balls) return;
        _mine = false;
        bool near = Near(20f);
        if (!_rest)
        {
            Read();
            _shotAt = Time.time;
            // From afar as well: if whoever shot leaves now, it is for one of us to say where the balls came to rest.
            Begin();
            return;
        }
        if (_rolling && near)
        {
            // Let them finish; they will not be far out.
            _pending = true;
            return;
        }
        _rolling = false;
        Read();
        _placing = true;
        if (near) Run();
        else Place(99f);
    }

    /// <summary>Puts the balls where they are. True while any still has some way to go.</summary>
    private bool Place(float dt)
    {
        bool any = false;
        for (int i = 0; i < PoolRules.Balls; i++)
        {
            Transform ball = balls[i];
            Vector3 at = ball.localPosition;
            GameObject one = ball.gameObject;
            if (_down[i])
            {
                if (!one.activeSelf) continue;
                at = new Vector3(Mathf.Lerp(at.x, _x[i], dt * 12f), at.y - dt * 0.7f, Mathf.Lerp(at.z, _z[i], dt * 12f));
                if (at.y < -0.05f) one.SetActive(false);
                ball.localPosition = at;
                any = true;
                continue;
            }
            Vector3 to = new Vector3(_x[i], R, _z[i]);
            if (!one.activeSelf)
            {
                one.SetActive(true);
                at = to;
                ball.localPosition = at;
            }
            if (at == to) continue;
            Vector3 went = _placing && dt < 1f ? Vector3.MoveTowards(at, to, Mathf.Max(0.3f, (to - at).magnitude * 8f) * dt) - at : to - at;
            float far = went.magnitude;
            ball.localPosition = at + went;
            if (dt < 1f && far > 0f) ball.localRotation = Quaternion.AngleAxis(far / R * Mathf.Rad2Deg, new Vector3(went.z, 0f, -went.x)) * ball.localRotation;
            any = true;
        }
        return any;
    }
}
