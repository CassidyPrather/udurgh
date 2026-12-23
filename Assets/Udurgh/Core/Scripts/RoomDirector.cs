using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// Knows which room the local player is in, draws that one and no other, and moves them between
/// rooms. rooms[0] is the commons, which is also the answer when nothing else fits.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class RoomDirector : UdonSharpBehaviour
{
    public Room[] rooms;
    [Tooltip("Seconds between looks at where the player is; doors do not wait for it.")]
    public float interval = 0.5f;

    [Tooltip("Everything that can be carried from room to room.")]
    public Relay[] things;

    public float walk = 2f;
    public float run = 4f;
    public float jump = 3f;

    [HideInInspector] public int here = -1;
    private float _next;
    private int _thing;

    private void Start()
    {
        for (int i = 1; i < rooms.Length; i++) rooms[i].Show(false);
        Enter(0);
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me)) return;
        Things(me.GetPosition(), things.Length);
        me.SetWalkSpeed(walk);
        me.SetStrafeSpeed(walk);
        me.SetRunSpeed(run);
        me.SetJumpImpulse(jump);
    }

    private void Update()
    {
        if (Time.time < _next) return;
        _next = Time.time + interval;
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me)) return;
        Vector3 at = me.GetPosition();
        Enter(Find(at));
        Things(at, 16);
    }

    /// <summary>Wakes what is near the player and lets the rest sleep, some at a time.</summary>
    private void Things(Vector3 from, int count)
    {
        count = Mathf.Min(count, things.Length);
        for (int i = 0; i < count; i++)
        {
            _thing = (_thing + 1) % things.Length;
            if (things[_thing] != null) things[_thing].Look(from);
        }
    }

    /// <summary>The room a point is in. Respawns, stations and other people's portals all come through here.</summary>
    public int Find(Vector3 at)
    {
        if (here > 0 && rooms[here].Contains(at)) return here;
        for (int i = 1; i < rooms.Length; i++)
            if (rooms[i].Contains(at)) return i;
        return 0;
    }

    public int IndexOf(string id)
    {
        for (int i = 0; i < rooms.Length; i++)
            if (rooms[i].id == id) return i;
        return -1;
    }

    public void Enter(int index)
    {
        if (index == here || index < 0 || index >= rooms.Length) return;
        int before = here;
        here = index;
        rooms[index].Show(true);
        rooms[index].Air();
        if (before >= 0) rooms[before].Show(false);
    }

    /// <summary>Puts the local player at a point of a room, which is drawn before they get there.</summary>
    public void Send(int index, Vector3 position, Quaternion rotation)
    {
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me)) return;
        Enter(index);
        _next = Time.time + interval;
        me.TeleportTo(position, rotation, VRC_SceneDescriptor.SpawnOrientation.AlignPlayerWithSpawnPoint, false);
        Things(position, things.Length);
    }
}
