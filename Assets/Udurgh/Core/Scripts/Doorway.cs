using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// One side of a door between places. +Z is the way through. Whoever walks into the trigger comes
/// out of <see cref="far"/> as they went in: same offset, same heading, same speed. What is seen in
/// the opening is a picture of the far side (Udurgh/Doorway), so nothing over there has to be drawn.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Doorway : UdonSharpBehaviour
{
    public RoomDirector director;
    [Tooltip("The room this side leads to.")]
    public Room leadsTo;
    [Tooltip("The other side. Its +Z leads back here, so people come out against it.")]
    public Transform far;
    public AudioSource voice;
    [Tooltip("How far past the far threshold people land, clear of its trigger.")]
    public float landing = 0.75f;

    private float _again;

    public override void OnPlayerTriggerEnter(VRCPlayerApi player)
    {
        if (!Utilities.IsValid(player) || !player.isLocal || Time.time < _again) return;
        if (far == null || leadsTo == null || director == null) return;
        int index = director.IndexOf(leadsTo.id);
        if (index < 0) return;
        _again = Time.time + 1f;

        Quaternion about = Quaternion.LookRotation(-far.forward, Vector3.up);
        Quaternion turn = about * Quaternion.Inverse(transform.rotation);
        Vector3 offset = transform.InverseTransformPoint(player.GetPosition());
        Vector3 to = far.position + about * new Vector3(Mathf.Clamp(offset.x, -0.5f, 0.5f), 0f, landing);
        Vector3 velocity = turn * player.GetVelocity();

        director.Send(index, to, turn * player.GetRotation());
        player.SetVelocity(velocity);
        if (voice != null) voice.PlayOneShot(voice.clip);
    }
}
