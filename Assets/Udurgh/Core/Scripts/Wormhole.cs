using UdonSharp;
using UnityEngine;
using VRC.SDK3.Rendering;
using VRC.SDKBase;

/// <summary>
/// A ball that is a way through to another one like it, from any side. The shader shows the other place on it, wrapped
/// up small from far off and opened out from near by. At the surface what is inside is what one would see from the other
/// ball's surface, so that is where the player is taken from one to the other, going on as fast and as high as
/// they were. They may have been turned round, but so was the picture, and nobody can tell. In the last metre
/// a PC draws the other place as it is, through the Portal's eyes.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Wormhole : UdonSharpBehaviour
{
    [Tooltip("The other one of the pair has the same.")]
    public string way;
    public Renderer ball;
    public float radius;
    [Tooltip("How far its middle is above the floor when nobody is near.")]
    public float rest;
    public AudioSource voice;
    [Tooltip("The way people mostly come out of it, along +Z.")]
    public Transform arrive;

    [Header("Filled in when the world is put together")]
    public RoomDirector director;
    public Earshot ears;
    public Portal eyes;
    public Locks locks;
    public Wormhole far;
    public int room;
    [Tooltip("The room this end is in.")]
    public int from;
    [Tooltip("The two places are each other's mirror image across this, and then every line of sight is turned about.")]
    public Vector3 mirror;

    // Metres from the middle at which the far room wakes and sleeps, and at which the ball starts to come to eye level.
    private const float Opens = 4.5f;
    private const float Shuts = 6f;
    private const float Greets = 4f;
    // From the surface: how near the drawing starts to take over from the photograph.
    private const float Draws = 0.9f;

    private VRCPlayerApi _me;
    private bool _vr;
    private bool _open;
    private float _high;
    private float _shut;
    private bool _stopped;
    private float _next;
    private float _deaf;
    private Vector3 _floor;
    private Material _paint;

    private void Start()
    {
        Wake();
    }

    private void Wake()
    {
        if (_paint != null) return;
        _me = Networking.LocalPlayer;
        _vr = Utilities.IsValid(_me) && _me.IsUserInVR();
        _paint = ball.material;
        _floor = transform.position - Vector3.up * rest;
        _high = rest;
        Hang();
    }

    private void OnDisable()
    {
        _open = false;
    }

    private void Update()
    {
        if (far == null || !Utilities.IsValid(_me)) return;
        Vector3 head = _me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head).position;
        Vector3 feet = _me.GetPosition();
        // Teleport locomotion walks the avatar ahead of the eyes. What crosses then is the avatar.
        if (_vr && (feet.x - head.x) * (feet.x - head.x) + (feet.z - head.z) * (feet.z - head.z) > 1f) head = feet + Vector3.up * _high;
        float level = Vector2.Distance(new Vector2(head.x, head.z), new Vector2(_floor.x, _floor.z));

        if (Time.time >= _next)
        {
            _next = Time.time + 0.25f;
            _stopped = locks != null && locks.Stopped(from, room);
            bool near = director.here == from && !_stopped && level < (_open ? Shuts : Opens) && Mathf.Abs(head.y - _floor.y) < 6f;
            if (near != _open) Open(near);
        }
        float shut = Mathf.MoveTowards(_shut, _stopped ? 1f : 0f, Time.deltaTime * 2f);
        // It comes to the height of whoever comes to it, so that they go in through the middle.
        float want = rest;
        if (level < Greets) want = Mathf.Lerp(rest, Mathf.Clamp(head.y - feet.y, 0.45f, 2.6f), Mathf.InverseLerp(Greets, 2.2f, level));
        float high = Mathf.Lerp(_high, want, 1f - Mathf.Exp(-2.5f * Time.deltaTime));
        if (shut != _shut || Mathf.Abs(high - _high) > 0.0002f)
        {
            _shut = shut;
            _high = high;
            Hang();
        }
        if (!_open) return;
        ears.Hear(head, Mathf.Clamp01(1f - (level - radius) / (Shuts - radius)));

        if (_stopped || Time.time < _deaf || director.here != from) return;
        Vector3 off = head - transform.position;
        float deep = radius - off.magnitude;
        if (deep > 0f) Cross(head, off, deep);
    }

    private void Hang()
    {
        transform.position = _floor + Vector3.up * _high;
        // The ball over there will be as high as this one by the time anybody is out of it.
        _paint.SetFloat("_Lift", far != null ? _high - far.rest : 0f);
        _paint.SetFloat("_Shut", _shut);
    }

    // Only runs while something that draws can see the ball.
    private void OnWillRenderObject()
    {
        if (_paint == null) return;
        float live = 0f;
        if (_open && !_stopped && director.here == from)
        {
            VRCCameraSettings screen = VRCCameraSettings.ScreenCamera;
            Vector3 head = _vr ? (VRCCameraSettings.GetEyePosition(Camera.StereoscopicEye.Left) + VRCCameraSettings.GetEyePosition(Camera.StereoscopicEye.Right)) * 0.5f : screen.Position;
            Vector3 off = head - transform.position;
            float away = off.magnitude - radius;
            if (away < Draws)
            {
                Vector3 there = far._Floor() + Vector3.up * _high;
                if (eyes.Look(head, there + Over(off.normalized) * (radius - away), Quaternion.Euler(0f, Turn(Inwards(off)), 0f), room))
                {
                    live = Mathf.Clamp01((Draws - away) / (Draws * 0.6f));
                    _paint.SetTexture("_Left", eyes.Seen(false));
                    _paint.SetTexture("_Right", eyes.Seen(true));
                    _paint.SetMatrix("_LeftSees", eyes.leftSees);
                    _paint.SetMatrix("_RightSees", eyes.rightSees);
                    _paint.SetVector("_There", far._Floor() + Vector3.up * far.rest);
                }
            }
        }
        _paint.SetFloat("_Live", live);
    }

    /// <summary>The floor under it.</summary>
    public Vector3 _Floor()
    {
        Wake();
        return _floor;
    }

    private void Open(bool on)
    {
        _open = on;
        director.Peek(on ? room : -1, far.transform.position);
        if (on) ears.Open(arrive, far.arrive, room);
        else ears.Shut();
    }

    private Vector3 Over(Vector3 v)
    {
        return v - 2f * Vector3.Dot(v, mirror) * mirror;
    }

    /// <summary>The level way in, from a place that lies that way from the middle.</summary>
    private Vector3 Inwards(Vector3 off)
    {
        off.y = 0f;
        return off.magnitude < 0.01f ? Vector3.forward : -off.normalized;
    }

    /// <summary>In that way is out along its image, turned about: by how many degrees that turns somebody.</summary>
    private float Turn(Vector3 inwards)
    {
        return Vector3.SignedAngle(inwards, -Over(inwards), Vector3.up);
    }

    private void Cross(Vector3 head, Vector3 off, float deep)
    {
        float turn = Turn(Inwards(off));
        Quaternion turned = Quaternion.Euler(0f, turn, 0f);
        VRCPlayerApi.TrackingData root = _me.GetTrackingData(_vr ? VRCPlayerApi.TrackingDataType.AvatarRoot : VRCPlayerApi.TrackingDataType.Origin);
        Vector3 velocity = turned * _me.GetVelocity();
        far._Come(_high);
        // As far out of that one as they were into this one.
        Vector3 out_ = Over(off.normalized) * (radius + deep);
        Vector3 to = far.transform.position + out_ + turned * (root.position - head);
        Quaternion facing = Quaternion.Euler(0f, root.rotation.eulerAngles.y + turn, 0f);
        ears.Shut();
        _open = false;
        if (director.peek == room) director.Step(room);
        else director.Enter(room);
        _me.TeleportTo(to, facing, VRC_SceneDescriptor.SpawnOrientation.AlignPlayerWithSpawnPoint, false);
        _me.SetVelocity(velocity);
        far._Out();
    }

    /// <summary>Somebody is about to come out of this one, and this is how high theirs was.</summary>
    public void _Come(float high)
    {
        Wake();
        _high = high;
        _stopped = false;
        Hang();
    }

    /// <summary>And now they have.</summary>
    public void _Out()
    {
        _open = true;
        director.Peek(room, far.transform.position);
        ears.Open(arrive, far.arrive, room);
        _deaf = Time.time + 0.15f;
        _next = Time.time + 0.5f;
        if (voice != null) voice.PlayOneShot(voice.clip);
    }
}
