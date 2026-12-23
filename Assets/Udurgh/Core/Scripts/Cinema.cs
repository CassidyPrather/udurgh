using UdonSharp;
using UdonSharp.Video;
using UnityEngine;
using VRCLightVolumes;

/// <summary>
/// One video player for the whole world and any number of screens. The picture reaches them all; the
/// sound comes out of whichever is in the room you are in, and its colours fall on that room's walls.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Cinema : UdonSharpBehaviour
{
    public RoomDirector director;
    [Tooltip("One entry per screen in all of these.")]
    public VideoScreenHandler[] screens;
    public int[] rooms;
    [Tooltip("Holds the player's audio sources.")]
    public Transform voices;
    public LightVolumeTVGI spill;
    public Texture standby;

    private int _room = -2;
    private int _screen = -1;
    private float _next;

    private void Update()
    {
        if (Time.time < _next) return;
        _next = Time.time + 0.4f;
        if (director.here != _room)
        {
            _room = director.here;
            _screen = -1;
            for (int i = 0; i < rooms.Length; i++)
                if (rooms[i] == _room) _screen = i;
            // Out of earshot, still in step.
            if (_screen < 0) voices.position = new Vector3(0, -500, 0);
            else voices.SetPositionAndRotation(screens[_screen].transform.position, screens[_screen].transform.rotation);
            spill.gameObject.SetActive(_screen >= 0);
        }
        if (_screen < 0) return;
        Texture on = screens[_screen].GetVideoTexture();
        spill.TargetRenderTexture = on != null ? on : standby;
    }
}
