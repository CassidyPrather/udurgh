using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// Says so when this is not the group's instance. A world is not told what kind it is in, but an instance of the group belongs
/// to nobody, and most others to somebody. So if whoever it belongs to is here, it is the wrong one. If they are not, there
/// is no telling, and it says nothing. That it is a group's but the wrong sort cannot be told at all.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class WrongDoor : UdonSharpBehaviour
{
    public GameObject sign;

    private void Start()
    {
        sign.SetActive(false);
        SendCustomEventDelayedSeconds(nameof(_Look), 4f);
    }

    public override void OnPlayerJoined(VRCPlayerApi player)
    {
        SendCustomEventDelayedSeconds(nameof(_Look), 2f);
    }

    public void _Look()
    {
        sign.SetActive(Utilities.IsValid(Networking.InstanceOwner));
    }
}
