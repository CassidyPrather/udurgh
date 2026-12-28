using UdonSharp;
using UnityEngine;
using VRC.SDK3.Persistence;
using VRC.SDKBase;

/// <summary>
/// The room before the first one. Everybody comes into the world in it for as long as it takes to hear what they have
/// set, and most are gone again before they have seen it. Those who asked for it stay until they open the door, and can
/// see to their avatar meanwhile. Each person's stands somewhere else, so nobody meets anybody in it.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Doorstep : UdonSharpBehaviour
{
    // Comforts.Doorstep.
    private const string Key = "udurgh.comfort.4";
    public RoomDirector director;
    public HomeKeeper homes;
    [Tooltip("Of the director's rooms.")]
    public int index;
    [Tooltip("Metres from one person's to the next.")]
    public float apart = 60f;

    private bool _waits;
    private bool _gone;

    private void Start()
    {
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me)) return;
        Room room = director.rooms[index];
        int slot = me.playerId % 64;
        room.transform.position += new Vector3((slot % 8) * apart, 0f, -(slot / 8) * apart);
        homes.arrival.SetPositionAndRotation(room.spawn.position, room.spawn.rotation);
        SendCustomEventDelayedFrames(nameof(_Come), 1);
        SendCustomEventDelayedSeconds(nameof(_Late), 12f);
    }

    public void _Come()
    {
        if (!_gone) director.Send(index, director.rooms[index].spawn.position, director.rooms[index].spawn.rotation);
    }

    public override void OnPlayerRestored(VRCPlayerApi player)
    {
        if (!Utilities.IsValid(player) || !player.isLocal) return;
        int kept;
        if (PlayerData.TryGetInt(player, Key, out kept) && kept == 1) _waits = true;
        else _Enter();
    }

    /// <summary>What people have set never came. Nobody is to be shut in for that.</summary>
    public void _Late()
    {
        if (!_waits) _Enter();
    }

    /// <summary>From the front door.</summary>
    public void _Enter()
    {
        if (_gone) return;
        _gone = true;
        homes.Arrive();
    }
}
