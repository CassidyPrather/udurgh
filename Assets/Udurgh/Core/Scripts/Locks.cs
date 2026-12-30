using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// What a bolted room is to everybody. Its door is shut on both sides, so nothing is seen or heard through it; mouse
/// holes, thrown things and homes stop at it. Whoever was inside when it was bolted may be there. Anybody else who gets
/// near it, however they did, is put back in the commons, and for their machine there is a black box round it: from
/// outside it hides who is in there, and a camera that is flown into it sees nothing else.
/// What lies under a room, and has no door of its own, is bolted along with it. Whoever was down there may stay, or leave
/// for the commons, but not come up.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Locks : UdonSharpBehaviour
{
    public RoomDirector director;
    public HomeKeeper homes;
    [Header("One entry to a room in all of these; a room that cannot be bolted has none")]
    public Bolt[] bolts;
    [Tooltip("The black box. Udurgh/Shroud.")]
    public GameObject[] shrouds;
    [Tooltip("The closed door, on the gallery and on the inside.")]
    public GameObject[] outside;
    public GameObject[] inside;
    [Tooltip("Rooms that headsets and phones do not have, because the download would be too large. There they are bolted for good.")]
    public int[] missing;
    [Tooltip("What lies under each room: a room without a door that a hole in this one leads to. -1: nothing does.")]
    public int[] cellars;
    [Tooltip("Metres round a bolted room where nobody else may be.")]
    public float berth = 25f;

    private bool[] _in;
    // The bolted room that a cellar goes along with, or -1. The first to be bolted has it.
    private int[] _over;
    private double _came;
    private float _next;
    private readonly VRCPlayerApi[] _people = new VRCPlayerApi[100];

    private void Start()
    {
        Wake();
        foreach (int room in missing)
            if (Missing(room)) Changed(room);
    }

    private void Wake()
    {
        if (_in != null) return;
        _in = new bool[bolts.Length];
        _over = new int[bolts.Length];
        for (int i = 0; i < _over.Length; i++) _over[i] = -1;
        _came = Networking.GetServerTimeInSeconds();
    }

    private bool Missing(int room)
    {
#if UNITY_ANDROID || UNITY_IOS
        foreach (int one in missing)
            if (one == room) return true;
#endif
        return false;
    }

    /// <summary>Whether its door is shut.</summary>
    public bool Shut(int room)
    {
        return Missing(room) || Bolted(room);
    }

    /// <summary>Whether somebody has shut it to everybody, from in there or from the room over it.</summary>
    public bool Bolted(int room)
    {
        Wake();
        return Own(room) || (room > 0 && room < _over.Length && _over[room] >= 0);
    }

    private bool Own(int room)
    {
        return room > 0 && room < bolts.Length && bolts[room] != null && bolts[room].Shut();
    }

    /// <summary>Whether a hole between these two rooms is stopped up for the local player.</summary>
    public bool Stopped(int from, int to)
    {
        if (!Shut(from) && !Shut(to)) return false;
        // Up and down between a room and its cellar, for those who were in the room.
        if ((_over[from] == to || _over[to] == from) && _in[from] && _in[to]) return false;
        // Out of a cellar that somebody else has shut.
        return Shut(to) || Own(from) || Missing(from);
    }

    /// <summary>Whether the local player has no business in there.</summary>
    public bool Barred(int room)
    {
        if (!Shut(room)) return false;
        Wake();
        return !_in[room];
    }

    /// <summary>Whether the local player is in a bolted room.</summary>
    public bool Private()
    {
        return Shut(director.here);
    }

    public bool Empty(int room)
    {
        int count = Mathf.Min(VRCPlayerApi.GetPlayerCount(), _people.Length);
        VRCPlayerApi.GetPlayers(_people);
        for (int i = 0; i < count; i++)
            if (Utilities.IsValid(_people[i]) && director.rooms[room].Contains(_people[i].GetPosition())) return false;
        return true;
    }

    /// <summary>Whether a room has a cellar, with nobody in it.</summary>
    public bool Vacant(int over)
    {
        return over < cellars.Length && cellars[over] > 0 && Empty(cellars[over]);
    }

    /// <summary>From a bolt, on every machine.</summary>
    public void Changed(int room)
    {
        Wake();
        bool shut = Shut(room);
        VRCPlayerApi me = Networking.LocalPlayer;
        // Somebody who has just come into the world and is already in there was sent home before the news of the bolt came.
        _in[room] = !Missing(room) && shut && Utilities.IsValid(me) && director.rooms[room].Contains(me.GetPosition()) && Networking.CalculateServerDeltaTime(bolts[room].Since(), _came) > 0;
        if (_over[room] >= 0 && !Own(room) && _in[_over[room]]) _in[room] = true;
        if (outside[room] != null) outside[room].SetActive(shut);
        if (inside[room] != null) inside[room].SetActive(shut);
        if (shrouds[room] != null) shrouds[room].SetActive(Barred(room));
        if (room < cellars.Length && cellars[room] > 0) Below(cellars[room]);
        homes.Point();
        _next = 0f;
    }

    /// <summary>Whom a cellar goes along with, now that a room over it has been bolted or opened.</summary>
    private void Below(int cellar)
    {
        int over = _over[cellar];
        if (over < 0 || !Own(over))
        {
            over = -1;
            for (int i = 1; i < cellars.Length && over < 0; i++)
                if (cellars[i] == cellar && Own(i)) over = i;
        }
        if (over == _over[cellar]) return;
        // Whoever bolted it from inside before that keeps it to themselves.
        bool own = Own(cellar) && _in[cellar];
        _over[cellar] = over;
        if (over >= 0 && !Own(cellar))
        {
            VRCPlayerApi me = Networking.LocalPlayer;
            _in[cellar] = _in[over] || (Utilities.IsValid(me) && director.rooms[cellar].Contains(me.GetPosition()) && Networking.CalculateServerDeltaTime(bolts[over].Since(), _came) > 0);
        }
        else _in[cellar] = own;
        if (shrouds[cellar] != null) shrouds[cellar].SetActive(Barred(cellar));
    }

    /// <summary>Whether somebody who has left this room is only next door: up from its cellar, or down in it.</summary>
    private bool Nearby(int room, Vector3 at)
    {
        for (int i = 1; i < _over.Length; i++)
        {
            int other = i == room ? _over[i] : _over[i] == room ? i : -1;
            if (other >= 0 && _in[other] && (director.rooms[other].Contains(at) || (director.here == other && director.rooms[other].Under(at)))) return true;
        }
        return false;
    }

    private void Update()
    {
        if (Time.time < _next) return;
        _next = Time.time + 0.2f;
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me) || _in == null) return;
        Vector3 at = me.GetPosition();
        Vector3 head = me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head).position;
        for (int i = 1; i < bolts.Length; i++)
        {
            if (!Shut(i)) continue;
            if (_in[i])
            {
                if (director.rooms[i].Contains(at)) continue;
                // Off the edge of it. The director puts them back at its door.
                if (director.here == i && director.rooms[i].Under(at)) continue;
                if (Nearby(i, at)) continue;
                // Gone is gone: from here on they are one of the others.
                _in[i] = false;
                shrouds[i].SetActive(true);
                homes.Point();
            }
            if (!Near(i, at) && !Near(i, head)) continue;
            // Next door is next door.
            if (director.here != i && director.here > 0 && director.rooms[director.here].Contains(at)) continue;
            homes.Out();
            return;
        }
    }

    private bool Near(int room, Vector3 world)
    {
        Room one = director.rooms[room];
        Vector3 p = one.transform.InverseTransformPoint(world) - one.boundsCenter;
        return Mathf.Abs(p.x) < one.boundsSize.x * 0.5f + berth
            && Mathf.Abs(p.y) < one.boundsSize.y * 0.5f + berth
            && Mathf.Abs(p.z) < one.boundsSize.z * 0.5f + berth;
    }
}
