using UdonSharp;
using UnityEngine;
using VRC.Economy;

/// <summary>Opens a group's page in the VRChat menu, where it can be joined.</summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class GroupPage : UdonSharpBehaviour
{
    [Tooltip("grp_ and the rest of it.")]
    public string group;
    public AudioSource voice;

    /// <summary>From a button on a canvas.</summary>
    public void _Open()
    {
        if (voice != null) voice.PlayOneShot(voice.clip);
        Store.OpenGroupPage(group);
    }
}
