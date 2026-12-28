using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// A mouse hole, or a painting. Click a hole and you are at the other one of its pair, in some other room. Nobody is made
/// any smaller: the room on the other side is built large. A painting is walked or jumped
/// through: it ripples as you come, and you are out of the other one as fast as you went into this.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Hole : UdonSharpBehaviour
{
    [Tooltip("The other hole of the pair has the same.")]
    public string way;
    [Tooltip("Where you stand once you are out of it, with your back to it.")]
    public Transform arrive;
    public AudioSource voice;

    [Header("Only for a painting: it faces +Z")]
    public Renderer paint;
    public Vector2 size;
    [Tooltip("Where the floor is, from the middle of it.")]
    public float down;
    public Reactor reactor;

    [Header("Filled in when the world is put together")]
    public RoomDirector director;
    public Hole far;
    public int room;
    public Locks locks;
    [Tooltip("The room this end is in.")]
    public int from;

    private Vector4[] _rings;
    private int _next;
    private int _ringsId;
    private MaterialPropertyBlock _block;
    private bool _going;
    private float _deaf;

    private void Start()
    {
        // Nobody clicks on a painting to be in it.
        if (paint != null) DisableInteractive = true;
        Wake();
    }

    private void Wake()
    {
        if (paint == null || _rings != null) return;
        _rings = new Vector4[8];
        for (int i = 0; i < _rings.Length; i++) _rings[i] = new Vector4(0f, 0f, -100f, 0f);
        _ringsId = VRCShader.PropertyToID("_Rings");
        _block = new MaterialPropertyBlock();
        Vector3 right = -transform.right / size.x, up = transform.up / size.y;
        paint.GetPropertyBlock(_block);
        _block.SetVector(VRCShader.PropertyToID("_Across"), new Vector4(right.x, right.y, right.z, 0.5f - Vector3.Dot(right, transform.position)));
        _block.SetVector(VRCShader.PropertyToID("_Up"), new Vector4(up.x, up.y, up.z, 0.5f - Vector3.Dot(up, transform.position)));
        _block.SetVector(VRCShader.PropertyToID("_Metres"), new Vector4(size.x, size.y, 0f, 0f));
        _block.SetVectorArray(_ringsId, _rings);
        paint.SetPropertyBlock(_block);
    }

    private void OnEnable()
    {
        _going = false;
    }

    public override void Interact()
    {
        if (paint != null) return;
        if (Shut()) voice.PlayOneShot(voice.clip, 0.3f);
        else _Go();
    }

    /// <summary>Whether either end is in a room that is bolted.</summary>
    private bool Shut()
    {
        return locks != null && (locks.Shut(room) || locks.Shut(from));
    }

    public override void OnPlayerTriggerStay(VRCPlayerApi player)
    {
        if (paint == null || far == null || !Utilities.IsValid(player) || !player.isLocal || Time.time < _deaf) return;
        // Going past it is not going into it.
        float speed = -Vector3.Dot(player.GetVelocity(), transform.forward);
        Vector3 head = player.GetTrackingData(VRCPlayerApi.TrackingDataType.Head).position;
        bool leans = transform.InverseTransformPoint(head).z < 0.06f;
        if (speed < 0.9f && !leans) return;
        if (Shut()) return;
        if (!_going) Dive(head);
        // A body is stopped by the wall at 0.2, so it has to be gone before that.
        if (leans || transform.InverseTransformPoint(player.GetPosition()).z < 0.3f + speed * 0.05f) Through(player);
    }

    public override void OnPlayerTriggerExit(VRCPlayerApi player)
    {
        if (Utilities.IsValid(player) && player.isLocal) _going = false;
    }

    /// <summary>A hand on the paint.</summary>
    public void _Touched()
    {
        if (paint != null) Ring(reactor.at, Mathf.Clamp(reactor.speed * 0.3f, 0.2f, 0.6f));
    }

    private void Dive(Vector3 head)
    {
        _going = true;
        Vector3 at = transform.InverseTransformPoint(head + Vector3.down * 0.35f);
        at = new Vector3(Mathf.Clamp(at.x, -size.x * 0.45f, size.x * 0.45f), Mathf.Clamp(at.y, -size.y * 0.4f, size.y * 0.4f), 0f);
        Ring(transform.TransformPoint(at), 1f);
        if (voice != null) voice.PlayOneShot(voice.clip);
    }

    /// <summary>Out of the other painting where you went into this one, as high, facing as you did and as fast.</summary>
    private void Through(VRCPlayerApi me)
    {
        _going = false;
        _deaf = Time.time + 1f;
        Quaternion turn = far.transform.rotation * Quaternion.Euler(0f, 180f, 0f) * Quaternion.Inverse(transform.rotation);
        Vector3 velocity = turn * me.GetVelocity();
        Vector3 at = transform.InverseTransformPoint(me.GetPosition());
        float side = far.size.x * 0.5f - 0.35f;
        Vector3 to = far.transform.TransformPoint(new Vector3(Mathf.Clamp(-at.x, -side, side), Mathf.Max(at.y, 0.05f - far.down), 0.45f));
        far._Hush();
        director.Send(room, to, turn * me.GetRotation());
        me.SetVelocity(velocity);
        far._Out();
    }

    /// <summary>Whoever has just come out of it is not on the way in.</summary>
    public void _Hush()
    {
        _deaf = Time.time + 1f;
    }

    public void _Go()
    {
        _going = false;
        if (far == null || Shut()) return;
        director.Send(room, far.arrive.position, far.arrive.rotation);
        // This side is asleep by now.
        far._Out();
    }

    /// <summary>Somebody has just come out of this one.</summary>
    public void _Out()
    {
        if (paint != null) Ring(transform.position, 1f);
        voice.PlayOneShot(voice.clip);
    }

    private void Ring(Vector3 at, float strength)
    {
        Wake();
        Vector3 local = transform.InverseTransformPoint(at);
        // Metres from the left and from the bottom, as somebody looking at it sees it.
        _rings[_next] = new Vector4(size.x * 0.5f - local.x, size.y * 0.5f + local.y, Time.timeSinceLevelLoad, strength);
        _next = (_next + 1) % _rings.Length;
        paint.GetPropertyBlock(_block);
        _block.SetVectorArray(_ringsId, _rings);
        paint.SetPropertyBlock(_block);
    }
}
