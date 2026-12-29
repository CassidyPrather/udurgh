using UdonSharp;
using UnityEngine;
using VRC.SDK3.Dynamics.Contact.Components;
using VRC.SDKBase;

/// <summary>Water that Cold or Freezer turns to ice, and Fire or Hot turns back. The ice can be stood on.</summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Freeze : UdonSharpBehaviour
{
    public Reactor reactor;
    public GameObject ice;
    [Tooltip("What answers only while it is water.")]
    public VRCContactReceiver[] ears;
    public VRCContactSender[] mouths;
    [Tooltip("Filled in by RoomTools.")]
    public Collider[] solids;
    public AudioSource voice;
    public AudioClip sets;
    public AudioClip melts;
    public ParticleSystem frost;
    [Tooltip("Seconds. 0 waits for somebody.")]
    public float thaws = 120f;

    [UdonSynced] private bool _hard;
    private bool _shown;
    private float _due;

    private void Start()
    {
        _shown = _hard;  // which may have come before this
        Look();
    }

    public void _Mine()
    {
        if (reactor.Had("Cold") || reactor.Had("Freezer")) Set(true);
        else if (reactor.Had("Fire") || reactor.Had("Hot")) Set(false);
    }

    private void Set(bool hard)
    {
        if (_hard == hard) return;
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        _hard = hard;
        RequestSerialization();
        Change();
        if (hard) Wait();
    }

    private void Wait()
    {
        if (thaws <= 0f) return;
        _due = Time.time + thaws - 0.1f;
        SendCustomEventDelayedSeconds(nameof(_Thaw), thaws);
    }

    public void _Thaw()
    {
        if (Time.time >= _due) _Restore();
    }

    public void _Restore()
    {
        if (Networking.IsOwner(gameObject)) Set(false);
    }

    public override void OnOwnershipTransferred(VRCPlayerApi player)
    {
        if (_hard && Utilities.IsValid(player) && player.isLocal) Wait();
    }

    public override void OnDeserialization()
    {
        Change();
    }

    private void Change()
    {
        if (_shown == _hard) return;
        _shown = _hard;
        Look();
        if (_hard) Lift();
        if (Time.timeSinceLevelLoad < 3f) return;
        if (voice != null) voice.PlayOneShot(_hard ? sets : melts);
        if (_hard && frost != null) frost.Emit(30);
    }

    /// <summary>Whoever is paddling in it ends up on it, and not under it.</summary>
    private void Lift()
    {
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me) || !gameObject.activeInHierarchy) return;
        Vector3 at = me.GetPosition();
        foreach (Collider one in solids)
        {
            if (one == null) continue;
            Bounds b = one.bounds;
            if (at.x < b.min.x || at.x > b.max.x || at.z < b.min.z || at.z > b.max.z || at.y > b.max.y || at.y < b.max.y - 2f) continue;
            me.TeleportTo(new Vector3(at.x, b.max.y + 0.03f, at.z), me.GetRotation());
            return;
        }
    }

    /// <summary>From the room, which has just switched on every contact in it.</summary>
    public void _RoomEntered()
    {
        if (_hard) Look();
    }

    private void Look()
    {
        ice.SetActive(_hard);
        if (solids != null) foreach (Collider one in solids) if (one != null) one.enabled = _hard;
        foreach (VRCContactReceiver one in ears) if (one != null) one.enabled = !_hard;
        foreach (VRCContactSender one in mouths) if (one != null) one.enabled = !_hard;
    }
}
