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
    [Tooltip("Set on the loose mats: they are carried about and settle where they are used.")]
    public bool carried;

    public override void Interact()
    {
        if (!carried) Use();
    }

    public override void OnPickupUseDown()
    {
        Use();
    }

    private void Use()
    {
        VRCPlayerApi me = Networking.LocalPlayer;
        if (keeper == null || !Utilities.IsValid(me)) return;
        Vector3 at = carried ? me.GetPosition() : arrive.position;
        if (keeper.LivesAt(at)) keeper.Forget();
        else keeper.Settle(at, carried ? me.GetRotation() : arrive.rotation);
        if (voice != null) voice.PlayOneShot(voice.clip);
    }

    public void Look()
    {
        if (lit != null) lit.SetActive(!carried && keeper.LivesAt(arrive.position));
    }
}
