using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// A map of the building that lights up where somebody is. It tells that a room has people in it and never who or how
/// many. A bolted room looks like an empty one, since whoever bolted it does not care to be found, and the doorstep is
/// not on it at all. Everybody's machine knows where everybody is, so nothing is sent.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Whereabouts : UdonSharpBehaviour
{
    public RoomDirector director;
    [Tooltip("What is shown while there is somebody, and where that is: a door, the folder of a room without one, or a floor of the commons (G, L1, L2).")]
    public GameObject[] marks;
    public string[] keys;
    [Header("Filled in when the world is put together")]
    [Tooltip("The room's number, 0 for the commons, -1 for none")]
    public int[] rooms;
    [Tooltip("For the commons: between which heights")]
    public Vector2[] between;
    public float every = 1f;

    private float _next;
    private readonly VRCPlayerApi[] _people = new VRCPlayerApi[100];

    private void OnEnable()
    {
        _next = 0f;
    }

    private void Update()
    {
        if (Time.time < _next || director == null) return;
        _next = Time.time + every;
        int count = Mathf.Min(VRCPlayerApi.GetPlayerCount(), _people.Length);
        VRCPlayerApi.GetPlayers(_people);
        for (int m = 0; m < marks.Length; m++)
        {
            bool found = false;
            int room = rooms[m];
            if (room >= 0 && !(director.locks != null && director.locks.Bolted(room)))
                for (int i = 0; i < count && !found; i++)
                {
                    if (!Utilities.IsValid(_people[i])) continue;
                    Vector3 at = _people[i].GetPosition();
                    found = director.rooms[room].Contains(at) && (room > 0 || (at.y >= between[m].x && at.y < between[m].y));
                }
            if (marks[m].activeSelf != found) marks[m].SetActive(found);
        }
    }
}
