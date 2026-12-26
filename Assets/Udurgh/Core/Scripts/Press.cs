using UdonSharp;
using UnityEngine;

/// <summary>A thing to press that has its answer somewhere else.</summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Press : UdonSharpBehaviour
{
    public UdonSharpBehaviour target;
    public string message;
    public AudioSource voice;
    public AudioClip click;

    public override void Interact()
    {
        if (voice != null && click != null) voice.PlayOneShot(click);
        if (target != null) target.SendCustomEvent(message);
    }
}
