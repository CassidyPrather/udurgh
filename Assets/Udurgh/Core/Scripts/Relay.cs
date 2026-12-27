using UdonSharp;
using UnityEngine;
using VRC.SDK3.Components;
using VRC.SDK3.Dynamics.Contact.Components;
using VRC.SDKBase;

/// <summary>
/// Sits on a pickup beside its VRCObjectSync, where a synced script may not, and passes on that it
/// was used. It also puts the thing back where it belongs once it has been left lying about.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Relay : UdonSharpBehaviour
{
    public UdonSharpBehaviour target;
    public string used = "_Use";
    [Tooltip("Sent when the local player picks it up. Empty for nothing.")]
    public string taken = "";
    public VRCObjectSync sync;
    public VRC_Pickup pickup;
    [Tooltip("Seconds after it is put down. 0 leaves it where it lies.")]
    public float goesHome = 120f;

    [Tooltip("Held in place at home; falls like anything else once it has been picked up.")]
    public bool still;

    [Tooltip("Its point, in its own space. If set, it flies point first and stays in what it hits.")]
    public Vector3 point;
    public Rigidbody body;

    [Tooltip("What it looks like and the contacts it carries. They are off while the local player is nowhere near.")]
    public Renderer[] seen;
    public VRCContactReceiver[] ears;
    public VRCContactSender[] mouths;

    private bool _awake = true;
    private bool _flies;
    private int _drops;
    private Vector3 _built;

    private void Start()
    {
        _built = transform.position;
    }

    public override void OnPickup()
    {
        if (target != null && taken != "") target.SendCustomEvent(taken);
    }

    public override void OnPickupUseDown()
    {
        if (target != null) target.SendCustomEvent(used);
    }

    public override void OnDrop()
    {
        if (still) sync.SetKinematic(false);
        if (point != Vector3.zero && !_flies)
        {
            _flies = true;
            _Fly();
        }
        if (goesHome <= 0f) return;
        _drops++;
        SendCustomEventDelayedSeconds(nameof(_Home), goesHome);
    }

    public void _Fly()
    {
        if (!_flies) return;
        Vector3 v = body.velocity;
        if (pickup.IsHeld || body.IsSleeping() || !Networking.IsOwner(gameObject))
        {
            _flies = false;
            return;
        }
        if (v.sqrMagnitude > 1f)
            body.MoveRotation(Quaternion.Slerp(Quaternion.identity, Quaternion.FromToRotation(transform.TransformDirection(point), v), 0.35f) * body.rotation);
        SendCustomEventDelayedFrames(nameof(_Fly), 1);
    }

    /// <summary>From the RoomDirector, which goes round all of them.</summary>
    public void Look(Vector3 from, Vector3 through)
    {
        Vector3 at = transform.position;
        bool near = (at - from).sqrMagnitude < 900f || (at - through).sqrMagnitude < 900f;
        if (near == _awake) return;
        _awake = near;
        foreach (Renderer one in seen)
            if (one != null) one.enabled = near;
        foreach (VRCContactReceiver ear in ears)
            if (ear != null) ear.enabled = near;
        foreach (VRCContactSender mouth in mouths)
            if (mouth != null) mouth.enabled = near;
    }

    private void OnCollisionEnter(Collision hit)
    {
        if (!_flies || hit == null) return;
        _flies = false;
        if (hit.relativeVelocity.sqrMagnitude > 4f && hit.rigidbody == null) sync.SetKinematic(true);
    }

    public override void OnPlayerLeft(VRCPlayerApi player)
    {
        if (goesHome > 0f) SendCustomEventDelayedSeconds(nameof(_Orphan), 1.5f);
    }

    /// <summary>Whoever left may have had this with them, or have been the one to send it home.</summary>
    public void _Orphan()
    {
        if (pickup.IsHeld || !Networking.IsOwner(gameObject) || (transform.position - _built).sqrMagnitude < 0.01f) return;
        _drops++;
        SendCustomEventDelayedSeconds(nameof(_Home), goesHome);
    }

    public void _Home()
    {
        _drops--;
        if (_drops > 0 || pickup.IsHeld || !Networking.IsOwner(gameObject)) return;
        sync.Respawn();
        if (still) sync.SetKinematic(true);
    }
}
