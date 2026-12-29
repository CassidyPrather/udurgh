using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// What comes through an open door. Every loop in the world has a double, which plays in time with it from
/// where it would be if the two rooms really touched; and people on the other side are heard from as far off
/// as they would be. The <see cref="Portal"/> says which door is open and how near it the player is.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Earshot : UdonSharpBehaviour
{
    public RoomDirector director;
    [Header("One entry per loop in all of these")]
    public AudioSource[] loops;
    [Tooltip("Only ever heard through a door.")]
    public AudioSource[] doubles;
    [Tooltip("The room the loop is in.")]
    public int[] rooms;

    // What VRChat gives a voice that nobody has touched.
    private const float Gain = 15f;
    private const float Far = 25f;

    [HideInInspector] public int room = -1;
    private Transform _here;
    private Transform _there;
    private Quaternion _turn;
    private readonly int[] _on = new int[12];
    private int _many;
    private float _next;
    private readonly VRCPlayerApi[] _people = new VRCPlayerApi[100];
    // By player id, which goes up with everybody who comes in.
    private readonly bool[] _near = new bool[4096];
    private VRCPlayerApi _up;

    /// <summary>A door stands open: here on this side of it, there on the other.</summary>
    public void Open(Transform here, Transform there, int index)
    {
        Shut();
        room = index;
        _here = here;
        _there = there;
        _turn = here.rotation * Quaternion.Euler(0f, 180f, 0f) * Quaternion.Inverse(there.rotation);
        for (int i = 0; i < loops.Length && _many < _on.Length; i++)
        {
            if (rooms[i] != index || loops[i] == null) continue;
            Vector3 at = loops[i].transform.position;
            if (Vector3.Distance(at, there.position) > loops[i].maxDistance) continue;
            doubles[i].transform.position = Carry(at);
            doubles[i].volume = 0f;
            doubles[i].gameObject.SetActive(true);
            _on[_many++] = i;
        }
        _next = 0f;
    }

    public void Shut()
    {
        for (int i = 0; i < _many; i++)
        {
            doubles[_on[i]].Stop();
            doubles[_on[i]].gameObject.SetActive(false);
        }
        _many = 0;
        room = -1;
        int count = People();
        for (int i = 0; i < count; i++) Plain(_people[i]);
    }

    /// <summary>A point of the far room, as it lies from here through the door.</summary>
    public Vector3 Carry(Vector3 far)
    {
        return _here.position + _turn * (far - _there.position);
    }

    public Quaternion Turn(Quaternion far)
    {
        return _turn * far;
    }

    /// <summary>Every frame while a door is open. much: 1 on the threshold, 0 where nothing gets this far.</summary>
    public void Hear(Vector3 head, float much)
    {
        if (room < 0) return;
        for (int i = 0; i < _many; i++)
        {
            AudioSource from = loops[_on[i]];
            AudioSource to = doubles[_on[i]];
            if (!from.isPlaying)
            {
                if (to.isPlaying) to.Stop();
                continue;
            }
            if (!to.isPlaying)
            {
                to.pitch = from.pitch;
                to.Play();
                to.timeSamples = from.timeSamples;
            }
            to.volume = from.volume * much;
        }
        if (Time.time < _next) return;
        _next = Time.time + 0.2f;
        Voices(head, much);
    }

    // A voice comes out of the person, who is really hundreds of metres off. So it is told to carry that far, and to lose
    // as much on the way as it would from the other side of the door. The rooms stand so that the hall is behind the door of
    // each of them, and whoever is in a room hears the hall from there. Where the person is really off to some other side
    // (the hall hears every room from the north), the voice is spread, up to coming from all round.
    private void Voices(Vector3 head, float much)
    {
        int count = People();
        float mine = Vector3.Distance(head, _here.position);
        for (int i = 0; i < count; i++)
        {
            VRCPlayerApi one = _people[i];
            if (!Utilities.IsValid(one) || one.isLocal || one == _up) continue;
            Vector3 at = one.GetPosition();
            float walk = mine + Vector3.Distance(at, _there.position);
            if (walk > Far || much <= 0f || !director.rooms[room].Contains(at))
            {
                Plain(one);
                continue;
            }
            _near[one.playerId % _near.Length] = true;
            float off = Mathf.Max(0f, Vector3.Distance(at, head) - walk);
            one.SetVoiceDistanceFar(off + Far);
            one.SetVoiceDistanceNear(off);
            float astray = Vector3.Angle(at - head, _here.position + Vector3.up * 1.4f - head);
            one.SetVoiceVolumetricRadius(off * Mathf.Clamp01((astray - 15f) / 60f));
            one.SetVoiceGain(Gain * much);
            // Which would muffle whoever is a long way off, as they are.
            one.SetVoiceLowpass(false);
        }
    }

    /// <summary>From the Intercom: this one is heard everywhere, from nowhere in particular. Null for nobody.</summary>
    public void Lift(VRCPlayerApi one)
    {
        VRCPlayerApi before = _up;
        _up = one;
        if (Utilities.IsValid(before))
        {
            _near[before.playerId % _near.Length] = true;
            Plain(before);
        }
        if (!Utilities.IsValid(one) || one.isLocal) return;
        one.SetVoiceVolumetricRadius(1000f);
        one.SetVoiceDistanceNear(100000f);
        one.SetVoiceDistanceFar(1000000f);
        one.SetVoiceGain(Gain * 0.8f);
        one.SetVoiceLowpass(false);
    }

    private void Plain(VRCPlayerApi one)
    {
        if (!Utilities.IsValid(one) || one.isLocal || one == _up || !_near[one.playerId % _near.Length]) return;
        _near[one.playerId % _near.Length] = false;
        one.SetVoiceVolumetricRadius(0f);
        one.SetVoiceDistanceNear(0f);
        one.SetVoiceDistanceFar(Far);
        one.SetVoiceGain(Gain);
        one.SetVoiceLowpass(true);
    }

    private int People()
    {
        int count = Mathf.Min(VRCPlayerApi.GetPlayerCount(), _people.Length);
        if (count > 0) VRCPlayerApi.GetPlayers(_people);
        return count;
    }
}
