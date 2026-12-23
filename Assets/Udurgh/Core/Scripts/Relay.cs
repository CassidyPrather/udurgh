using UdonSharp;
using UnityEngine;
using VRC.SDK3.Components;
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
    public VRCObjectSync sync;
    public VRC_Pickup pickup;
    [Tooltip("Seconds after it is put down. 0 leaves it where it lies.")]
    public float goesHome = 120f;

    private int _drops;

    public override void OnPickupUseDown()
    {
        if (target != null) target.SendCustomEvent(used);
    }

    public override void OnDrop()
    {
        if (goesHome <= 0f) return;
        _drops++;
        SendCustomEventDelayedSeconds(nameof(_Home), goesHome);
    }

    public void _Home()
    {
        _drops--;
        if (_drops > 0 || pickup.IsHeld || !Networking.IsOwner(gameObject)) return;
        sync.Respawn();
    }
}
