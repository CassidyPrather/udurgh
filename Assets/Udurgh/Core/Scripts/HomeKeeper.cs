using UdonSharp;
using UnityEngine;
using VRC.SDK3.Persistence;
using VRC.SDKBase;

/// <summary>
/// Remembers where each person wants to arrive. A home is a room and a place in it, saved in that
/// person's PlayerData, so it follows them to every instance of the world and survives the room
/// being moved. People without one arrive in the commons.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class HomeKeeper : UdonSharpBehaviour
{
    private const string RoomKey = "udurgh.home.room";
    private const string PlaceKey = "udurgh.home.place";
    private const string FacingKey = "udurgh.home.facing";

    public RoomDirector director;
    public HomeMat[] mats;
    [Tooltip("Lies where the local player arrives, and can be carried off somewhere else.")]
    public HomeToken token;
    [Tooltip("The scene's spawn point. It is moved to the player's home, so Respawn goes there as well.")]
    public Transform arrival;

    private bool _ready;
    private Vector3 _lobby;
    private Quaternion _lobbyFacing;
    private float _lately = -99f;

    // Default and Environment: what people stand on.
    private const int Floors = 1 | 1 << 11;

    private void Start()
    {
        _lobby = arrival.position;
        _lobbyFacing = arrival.rotation;
    }

    public override void OnPlayerRestored(VRCPlayerApi player)
    {
        if (!Utilities.IsValid(player) || !player.isLocal) return;
        _ready = true;
        if (Aim()) director.Send(director.Find(arrival.position), arrival.position, arrival.rotation);
        Tell();
    }

    /// <summary>
    /// Respawn goes home, and from home it goes to the lobby. Twice in a few seconds means home is no place to be, and
    /// goes there as well. The director still has the room they were in when they asked.
    /// </summary>
    public override void OnPlayerRespawn(VRCPlayerApi player)
    {
        if (!Utilities.IsValid(player) || !player.isLocal) return;
        bool again = Time.time - _lately < 6f;
        _lately = Time.time;
        if (LivesAt(_lobby)) return;
        if (again || director.here == director.Find(arrival.position)) SendCustomEventDelayedFrames(nameof(_Lobby), 1);
    }

    public void _Lobby()
    {
        director.Send(0, _lobby, _lobbyFacing);
    }

    /// <summary>
    /// Whether somebody can arrive there: inside the room, with floor underneath and air to stand up in. Rooms get
    /// rebuilt, and what people save in them does not move with that.
    /// </summary>
    public bool Fits(int index, Vector3 at)
    {
        Room room = director.rooms[index];
        Vector3 p = room.transform.InverseTransformPoint(at) - room.boundsCenter;
        if (Mathf.Abs(p.x) > room.boundsSize.x * 0.5f || Mathf.Abs(p.z) > room.boundsSize.z * 0.5f || Mathf.Abs(p.y) > room.boundsSize.y * 0.5f + 1f) return false;
        RaycastHit under;
        return Physics.Raycast(at + Vector3.up * 0.4f, Vector3.down, out under, 2.5f, Floors, QueryTriggerInteraction.Ignore)
            && under.normal.y > 0.6f
            // The bit of floor behind a door is not a place.
            && under.collider != null && under.collider.name != "step"
            && !Physics.CheckCapsule(at + Vector3.up * 0.5f, at + Vector3.up * 1.4f, 0.15f, Floors, QueryTriggerInteraction.Ignore);
    }

    /// <summary>Saves a spot, given in the world, as the local player's home.</summary>
    public void Settle(Vector3 position, Quaternion rotation)
    {
        if (!_ready) return;
        Room room = director.rooms[director.Find(position)];
        PlayerData.SetVector3(PlaceKey, room.transform.InverseTransformPoint(position));
        PlayerData.SetFloat(FacingKey, (Quaternion.Inverse(room.transform.rotation) * rotation).eulerAngles.y);
        PlayerData.SetString(RoomKey, room.id);
        arrival.SetPositionAndRotation(position, Quaternion.Euler(0f, rotation.eulerAngles.y, 0f));
        Tell();
    }

    public void Forget()
    {
        if (!_ready) return;
        PlayerData.SetString(RoomKey, "");
        arrival.SetPositionAndRotation(_lobby, _lobbyFacing);
        Tell();
    }

    public bool LivesAt(Vector3 position)
    {
        return (arrival.position - position).sqrMagnitude < 0.25f;
    }

    /// <summary>Moves the arrival point to the saved home. False if there is none, or its room is gone.</summary>
    private bool Aim()
    {
        VRCPlayerApi me = Networking.LocalPlayer;
        string id = PlayerData.GetString(me, RoomKey);
        if (string.IsNullOrEmpty(id)) return false;
        int index = director.IndexOf(id);
        if (index < 0) return false;
        Room room = director.rooms[index];
        Vector3 place = PlayerData.GetVector3(me, PlaceKey);
        Quaternion facing = room.transform.rotation * Quaternion.Euler(0f, PlayerData.GetFloat(me, FacingKey), 0f);
        Vector3 at = room.transform.TransformPoint(place);
        if (!Fits(index, at))
        {
            at = index > 0 ? room.spawn.position : _lobby;
            facing = index > 0 ? room.spawn.rotation : _lobbyFacing;
        }
        arrival.SetPositionAndRotation(at, facing);
        return true;
    }

    private void Tell()
    {
        foreach (HomeMat mat in mats)
            if (mat != null) mat.Look();
        if (token != null) token.Lie();
    }
}
