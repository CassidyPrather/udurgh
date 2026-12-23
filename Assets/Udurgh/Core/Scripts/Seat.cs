using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>Somewhere to sit.</summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Seat : UdonSharpBehaviour
{
    public override void Interact()
    {
        Networking.LocalPlayer.UseAttachedStation();
    }
}
