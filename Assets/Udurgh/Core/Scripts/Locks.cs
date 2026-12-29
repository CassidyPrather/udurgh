using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// What a bolted room is to everybody. Its door is shut on both sides, so nothing is seen or heard through it; mouse
/// holes, thrown things and homes stop at it. Whoever was inside when it was bolted may be there. Anybody else who gets
/// near it, however they did, is put back in the commons, and for their machine there is a black box round it: from
/// outside it hides who is in there, and a camera that is flown into it sees nothing else.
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
    [Tooltip("Metres round a bolted room where nobody else may be.")]
    public float berth = 25f;

    private bool[] _in;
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

    /// <summary>Whether somebody in there has shut it, to everybody.</summary>
    public bool Bolted(int room)
    {
        return room > 0 && room < bolts.Length && bolts[room] != null && bolts[room].Shut();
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

    /// <summary>From a bolt, on every machine.</summary>
    public void Changed(int room)
    {
        Wake();
        bool shut = Shut(room);
        VRCPlayerApi me = Networking.LocalPlayer;
        // Somebody who has just come into the world and is already in there was sent home before the news of the bolt came.
        _in[room] = !Missing(room) && shut && Utilities.IsValid(me) && director.rooms[room].Contains(me.GetPosition()) && Networking.CalculateServerDeltaTime(bolts[room].Since(), _came) > 0;
        if (outside[room] != null) outside[room].SetActive(shut);
        if (inside[room] != null) inside[room].SetActive(shut);
        if (shrouds[room] != null) shrouds[room].SetActive(Barred(room));
        homes.Point();
        _next = 0f;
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
