using UdonSharp;
using UnityEngine;
using VRC.SDK3.Components;
using VRC.SDKBase;

/// <summary>
/// One side of a door between places. +Z is the way through. People are taken across by the
/// <see cref="Portal"/>, which stands in whichever doorway is nearest; this sees to the things they throw.
/// What is seen in the opening from further off is a picture of the far side (Udurgh/Doorway).
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Doorway : UdonSharpBehaviour
{
    [Tooltip("The room this side leads to.")]
    public Room leadsTo;
    [Tooltip("The other side. Its +Z leads back here, so people come out against it.")]
    public Transform far;
    public Doorway partner;
    public AudioSource voice;
    public Locks locks;
    [Tooltip("The room it is the door of, whichever side this is.")]
    public int room;

    private void OnTriggerStay(Collider thing)
    {
        if (thing == null || far == null || (locks != null && locks.Shut(room))) return;
        Rigidbody body = thing.attachedRigidbody;
        if (body == null || body.isKinematic) return;
        Vector3 at = transform.InverseTransformPoint(body.worldCenterOfMass);
        if (at.z < 0f || Vector3.Dot(body.velocity, transform.forward) <= 0f) return;
        GameObject go = body.gameObject;
        if (!Networking.IsOwner(go)) return;
        VRCPickup pickup = go.GetComponent<VRCPickup>();
        if (pickup != null && pickup.IsHeld) return;
        VRCObjectSync sync = go.GetComponent<VRCObjectSync>();
        if (sync != null) sync.FlagDiscontinuity();

        Quaternion about = Quaternion.Euler(0f, 180f, 0f);
        Quaternion turn = far.rotation * about * Quaternion.Inverse(transform.rotation);
        Vector3 to = far.position + turn * (body.position - transform.position);
        Quaternion facing = turn * body.rotation;
        Vector3 velocity = turn * body.velocity;
        Vector3 spin = turn * body.angularVelocity;
        go.transform.SetPositionAndRotation(to, facing);
        body.position = to;
        body.rotation = facing;
        body.velocity = velocity;
        body.angularVelocity = spin;
    }
}
