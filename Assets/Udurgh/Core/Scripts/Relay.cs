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
    [Tooltip("Sent when the Use button is let go, or the thing with it. Empty for nothing.")]
    public string eased = "";
    [Tooltip("Sent when the local player picks it up. Empty for nothing.")]
    public string taken = "";
    public VRCObjectSync sync;
    public VRC_Pickup pickup;
    [Tooltip("Seconds after it is put down. 0 leaves it where it lies.")]
    public float goesHome = 120f;

    [HideInInspector] public Vector3 home;

    [Tooltip("Held in place at home; falls like anything else once it has been picked up.")]
    public bool still;

    [Tooltip("Its point, in its own space. If set, it flies point first and stays in what it hits.")]
    public Vector3 point;
    public Rigidbody body;

    [Tooltip("What it hits hard enough to matter, and how hard that is. Sharp: it leaves cracks.")]
    public Panes panes;
    public bool blunt;
    public bool sharp;
    [Tooltip("If set, it breaks when it comes down hard.")]
    public Shatter fragile;
    [Tooltip("If set, a hand that goes past takes it along: off the edge of a shelf, say.")]
    public Reactor paw;

    [Tooltip("Makes the sound of it landing, for everybody.")]
    public Knocks knocks;
    [Tooltip("Which sound. Less than 0 for none.")]
    public int lands = -1;

    [Tooltip("What it looks like and the contacts it carries. They are off while the local player is nowhere near.")]
    public Renderer[] seen;
    public VRCContactReceiver[] ears;
    public VRCContactSender[] mouths;

    private bool _awake = true;
    private bool _shut;
    private bool _flies;
    private int _drops;
    private float _quiet;

    // Pickup and PickupNoEnvironment. Furniture lets people through and stops things, so a thing that is held would catch on
    // what the person holding it has just walked through.
    private const int Loose = 13;
    private const int Held = 14;

    public override void OnPickup()
    {
        gameObject.layer = Held;
        if (!_awake) Look(transform.position, transform.position);
        if (target != null && taken != "") target.SendCustomEvent(taken);
    }

    public override void OnPickupUseDown()
    {
        if (target != null) target.SendCustomEvent(used);
    }

    public override void OnPickupUseUp()
    {
        if (target != null && eased != "") target.SendCustomEvent(eased);
    }

    public override void OnDrop()
    {
        gameObject.layer = Loose;
        if (target != null && eased != "") target.SendCustomEvent(eased);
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
        // What is in a hand goes where the hand goes, and may be anywhere for a moment as somebody walks through a door.
        bool near = pickup.IsHeld || (at - from).sqrMagnitude < 900f || (at - through).sqrMagnitude < 900f;
        if (near == _awake) return;
        _awake = near;
        foreach (Renderer one in seen)
            if (one != null) one.enabled = near;
        foreach (VRCContactReceiver ear in ears)
            if (ear != null) ear.enabled = near;
        foreach (VRCContactSender mouth in mouths)
            if (mouth != null) mouth.enabled = near && !_shut;
    }

    /// <summary>From the glass that it lies behind: it goes back there, cannot be taken, and does not touch the glass from inside.</summary>
    public void Shut(bool shut)
    {
        _shut = shut;
        pickup.pickupable = !shut;
        foreach (VRCContactSender mouth in mouths)
            if (mouth != null) mouth.enabled = _awake && !shut;
        if (shut && home != Vector3.zero && Networking.IsOwner(gameObject) && (transform.position - home).sqrMagnitude > 0.0001f) _Return();
    }

    /// <summary>Somebody's hand, on their own machine.</summary>
    public void _Pawed()
    {
        if (paw.speed < 1.1f) return;
        Vector3 push = Vector3.ClampMagnitude(paw.velocity, 2.5f) * 0.7f;
        push.y = Mathf.Max(push.y, 0.2f);
        Shove(push);
    }

    /// <summary>Sends it off, unless somebody has hold of it. On one machine only.</summary>
    public void Shove(Vector3 push)
    {
        if (pickup.IsHeld || !pickup.pickupable) return;
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        if (still) sync.SetKinematic(false);
        body.velocity = push;
        body.angularVelocity = Vector3.Cross(Vector3.up, push) * 3f;
        if (goesHome <= 0f) return;
        _drops++;
        SendCustomEventDelayedSeconds(nameof(_Home), goesHome);
    }

    private void OnCollisionEnter(Collision hit)
    {
        if (hit == null) return;
        if (Networking.IsOwner(gameObject))
        {
            float hard = hit.relativeVelocity.magnitude;
            if (knocks != null && lands >= 0 && hard > 0.6f && Time.time > _quiet)
            {
                _quiet = Time.time + 0.15f;
                knocks.Say(transform.position, lands, hard);
            }
            if (fragile != null && hard > 2.6f) fragile._Fell();
            if (panes != null && hard > (blunt || sharp ? 2.5f : 6f)) panes.Hit(hit.GetContact(0).point, blunt);
        }
        if (!_flies) return;
        _flies = false;
        if (hit.relativeVelocity.sqrMagnitude > 4f && hit.rigidbody == null) sync.SetKinematic(true);
    }

    public override void OnPlayerLeft(VRCPlayerApi player)
    {
        if (goesHome > 0f) SendCustomEventDelayedSeconds(nameof(_Orphan), 1.5f);
    }

    /// <summary>Whoever left may have had this with them, or have been the one to send it home. If not, no harm done.</summary>
    public void _Orphan()
    {
        if (pickup.IsHeld || !Networking.IsOwner(gameObject) || (transform.position - home).sqrMagnitude < 0.0001f) return;
        // What was in the hand of somebody who is gone hangs there. What is broken is held where its pieces lie.
        if (still && pickup.pickupable)
        {
            if (point == Vector3.zero) sync.SetKinematic(false);
            // One that flies point first stays where it sticks, if it sticks in anything.
            else if (body.velocity.sqrMagnitude < 0.05f && !Physics.CheckSphere(transform.TransformPoint(point.normalized * 0.08f), 0.06f, 1 | 1 << 11 | 1 << 17, QueryTriggerInteraction.Ignore))
            {
                _Return();
                return;
            }
        }
        _drops++;
        SendCustomEventDelayedSeconds(nameof(_Home), goesHome);
    }

    public void _Home()
    {
        _drops--;
        if (_drops > 0 || pickup.IsHeld || !Networking.IsOwner(gameObject)) return;
        // What is broken lies where it broke until it is whole again, and is sent home then.
        if (fragile != null && !pickup.pickupable) return;
        _Return();
    }

    /// <summary>From the Restorer, to everybody; whoever has it does it. What somebody is holding stays with them.</summary>
    public void _Restore()
    {
        if (goesHome <= 0f || pickup.IsHeld || !Networking.IsOwner(gameObject) || (transform.position - home).sqrMagnitude < 0.0004f) return;
        if (fragile != null && !pickup.pickupable) return;
        _Return();
    }

    public void _Return()
    {
        sync.Respawn();
        sync.SetKinematic(still);
    }
}
