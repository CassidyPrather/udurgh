using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>One switch of the plate that sets how the world treats you. See Comforts.cs.</summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class ComfortSwitch : UdonSharpBehaviour
{
    public Comforts comforts;
    public int which;
    [Tooltip("Turns about its own z, this many degrees for each place, from this many.")]
    public Transform knob;
    public float from = 32f;
    public float step = -64f;
    [Tooltip("What it says when pointed at, for each place.")]
    public string[] words;
    public Reactor reactor;
    public AudioSource voice;
    public AudioClip click;

    public override void Interact()
    {
        comforts.Flick(which);
        voice.PlayOneShot(click);
    }

    /// <summary>From the Reactor: a finger of the local player's.</summary>
    public void _Mine()
    {
        if (reactor.Had("Finger")) Interact();
    }

    public void Look()
    {
        int at = comforts.now[which];
        knob.localRotation = Quaternion.Euler(0f, 0f, from + step * at);
        InteractionText = words[at];
    }
}
