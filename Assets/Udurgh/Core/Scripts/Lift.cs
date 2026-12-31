using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>A lift button, after Pixel's ArcLiftButton: it takes whoever presses it to a landing.</summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Lift : UdonSharpBehaviour
{
    public Transform landing;
    public AudioSource voice;
    public AudioClip ding;
    [Header("Only if it goes to another room")]
    public RoomDirector director;
    public int room;

    public override void Interact()
    {
        VRCPlayerApi local = Networking.LocalPlayer;
        if (!Utilities.IsValid(local) || landing == null) return;
        if (director != null) director.Send(room, landing.position, landing.rotation);
        else local.TeleportTo(landing.position, landing.rotation);
        if (voice != null && ding != null)
        {
            voice.transform.position = landing.position + Vector3.up * 2f;
            voice.PlayOneShot(ding);
        }
    }
}
