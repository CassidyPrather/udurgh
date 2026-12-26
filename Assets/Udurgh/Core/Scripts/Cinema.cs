using UdonSharp;
using UdonSharp.Video;
using UnityEngine;
using VRCLightVolumes;

/// <summary>
/// One video player for the whole world and any number of screens. The picture reaches them all; the
/// sound comes out of whichever is in the room you are in, or through an open door from the one beyond, and
/// its colours fall on that room's walls.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Cinema : UdonSharpBehaviour
{
    public RoomDirector director;
    public Earshot ears;
    [Tooltip("One entry per screen in all of these.")]
    public VideoScreenHandler[] screens;
    public int[] rooms;
    [Tooltip("Holds the player's audio sources.")]
    public Transform voices;
    public LightVolumeTVGI spill;
    public Texture standby;

    private int _room = -2;
    private int _beyond = -2;
    private int _screen = -1;
    private float _next;

    private void Update()
    {
        if (Time.time < _next) return;
        _next = Time.time + 0.4f;
        if (director.here != _room || ears.room != _beyond)
        {
            _room = director.here;
            _beyond = ears.room;
            _screen = In(_room);
            Transform at = _screen < 0 ? null : screens[_screen].transform;
            if (at != null) voices.SetPositionAndRotation(at.position, at.rotation);
            else if (_beyond >= 0 && In(_beyond) >= 0)
            {
                _screen = In(_beyond);
                at = screens[_screen].transform;
                voices.SetPositionAndRotation(ears.Carry(at.position), ears.Turn(at.rotation));
            }
            // Out of earshot, still in step.
            else voices.position = new Vector3(0, -500, 0);
            spill.gameObject.SetActive(_screen >= 0);
        }
        if (_screen < 0) return;
        Texture on = screens[_screen].GetVideoTexture();
        spill.TargetRenderTexture = on != null ? on : standby;
    }

    private int In(int room)
    {
        for (int i = 0; i < rooms.Length; i++)
            if (rooms[i] == room) return i;
        return -1;
    }
}
