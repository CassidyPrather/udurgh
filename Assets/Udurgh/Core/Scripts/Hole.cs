using UdonSharp;
using UnityEngine;

/// <summary>
/// A mouse hole. Click it and you are at the other one of its pair, in some other room. Nobody is made any
/// smaller: the room on the other side is built large.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Hole : UdonSharpBehaviour
{
    [Tooltip("The other hole of the pair has the same.")]
    public string way;
    [Tooltip("Where you stand once you are out of it, with your back to it.")]
    public Transform arrive;
    public AudioSource voice;

    [Header("Filled in when the world is put together")]
    public RoomDirector director;
    public Hole far;
    public int room;

    public override void Interact()
    {
        if (far == null) return;
        director.Send(room, far.arrive.position, far.arrive.rotation);
        // This side is asleep by now.
        far.voice.PlayOneShot(far.voice.clip);
    }
}
