using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// Knows which room the local player is in, and draws that one and at most one other: the room behind
/// the door they stand at. rooms[0] is the commons, which is also the answer when nothing else fits.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class RoomDirector : UdonSharpBehaviour
{
    public Room[] rooms;
    [Tooltip("Seconds between looks at where the player is; doors do not wait for it.")]
    public float interval = 0.5f;

    [Tooltip("Everything that can be carried from room to room.")]
    public Relay[] things;

    [Tooltip("Which rooms are bolted.")]
    public Locks locks;

    public float walk = 2f;
    public float run = 4f;
    public float jump = 3f;

    [HideInInspector] public int here = -1;
    [Tooltip("The room that can be seen through an open door, or -1. The Portal says so.")]
    [HideInInspector] public int peek = -1;
    private Vector3 _through;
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
        int now = Find(at);
        if (here >= 0 && rooms[here].Under(at) && !rooms[now].Contains(at))
        {
            // Off the end of a pier, say. Back to the door they came in by, before there is nothing to see.
            Send(here, rooms[here].spawn.position, rooms[here].spawn.rotation);
            return;
        }
        // Whoever gets into a bolted room is out of it again before there is anything to see.
        if (locks != null && locks.Barred(now)) return;
        Enter(now);
        Things(at, 32);
    }

    /// <summary>Wakes what is near the player and lets the rest sleep, some at a time.</summary>
    private void Things(Vector3 from, int count)
    {
        count = Mathf.Min(count, things.Length);
        for (int i = 0; i < count; i++)
        {
            _thing = (_thing + 1) % things.Length;
            if (things[_thing] != null) things[_thing].Look(from, peek >= 0 ? _through : from);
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
        if (index != peek) rooms[index].Show(true);
        rooms[index].Air();
        if (before >= 0 && before != peek) rooms[before].Show(false);
    }

    /// <summary>Wakes the room behind an open door as well. at: that door's far side.</summary>
    public void Peek(int index, Vector3 at)
    {
        _through = at;
        if (index == peek) return;
        int before = peek;
        peek = index;
        if (before >= 0 && before != here) rooms[before].Show(false);
        if (index < 0) return;
        if (index != here) rooms[index].Show(true);
        VRCPlayerApi me = Networking.LocalPlayer;
        if (Utilities.IsValid(me)) Things(me.GetPosition(), things.Length);
    }

    /// <summary>The local player has walked through an open door. Both rooms stay awake.</summary>
    public void Step(int index)
    {
        peek = here;
        here = index;
        rooms[index].Air();
        _next = Time.time + interval;
    }

    /// <summary>Puts the local player at a point of a room, which is drawn before they get there.</summary>
    public void Send(int index, Vector3 position, Quaternion rotation)
    {
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me) || (locks != null && locks.Barred(index))) return;
        Enter(index);
        _next = Time.time + interval;
        me.TeleportTo(position, rotation, VRC_SceneDescriptor.SpawnOrientation.AlignPlayerWithSpawnPoint, false);
        Things(position, things.Length);
    }
}
