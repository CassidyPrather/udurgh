using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// A doormat. Use it and this is where you arrive from now on; use it again and it is not. It lights
/// up for whoever lives there, and for nobody else.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class HomeMat : UdonSharpBehaviour
{
    public HomeKeeper keeper;
    [Tooltip("Where you arrive, and the way you face.")]
    public Transform arrive;
    [Tooltip("Shown while this is the local player's home.")]
    public GameObject lit;
    public AudioSource voice;

    public override void Interact()
    {
        if (keeper == null) return;
        if (keeper.LivesAt(arrive.position)) keeper.Forget();
        else keeper.Settle(arrive.position, arrive.rotation);
        if (voice != null) voice.PlayOneShot(voice.clip);
    }

    public void Look()
    {
        if (lit != null) lit.SetActive(keeper.LivesAt(arrive.position));
    }
}
