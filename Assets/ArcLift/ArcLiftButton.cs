using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class ArcLiftButton : UdonSharpBehaviour
{
    public Transform landing;

    public override void Interact()
    {
        VRCPlayerApi local = Networking.LocalPlayer;
        if (!Utilities.IsValid(local) || landing == null) return;
        local.TeleportTo(landing.position, landing.rotation);
    }
}
