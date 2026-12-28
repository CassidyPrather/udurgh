using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// A mouse hole, or a painting. Click a hole and you are at the other one of its pair, in some other room. Nobody is made
/// any smaller: the room on the other side is built large. A painting is walked or jumped into, and it ripples.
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
    [Tooltip("Seconds of ripples before you are through.")]
    public float wait = 0.45f;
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
        if (paint == null || !Utilities.IsValid(player) || !player.isLocal) return;
        // Going past it is not going into it.
        if (Vector3.Dot(player.GetVelocity(), transform.forward) < -0.9f) Dive(player);
    }

    /// <summary>A hand on the paint.</summary>
    public void _Touched()
    {
        if (paint != null) Ring(reactor.at, Mathf.Clamp(reactor.speed * 0.3f, 0.2f, 0.6f));
    }

    private void Dive(VRCPlayerApi me)
    {
        if (_going || far == null || !Utilities.IsValid(me) || Shut()) return;
        _going = true;
        Vector3 head = me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head).position;
        Vector3 at = transform.InverseTransformPoint(head + Vector3.down * 0.35f);
        at = new Vector3(Mathf.Clamp(at.x, -size.x * 0.45f, size.x * 0.45f), Mathf.Clamp(at.y, -size.y * 0.4f, size.y * 0.4f), 0f);
        Ring(transform.TransformPoint(at), 1f);
        if (voice != null) voice.PlayOneShot(voice.clip);
        SendCustomEventDelayedSeconds(nameof(_Go), wait);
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
