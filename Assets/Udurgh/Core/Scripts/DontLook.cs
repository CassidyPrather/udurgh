using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// The phantom orchestra. Behind a door left ajar somebody is playing; look at the door and it is
/// shut, and nobody is. Look away for long enough and they start again. Each person has their own.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class DontLook : UdonSharpBehaviour
{
    [Tooltip("The door. Its own Y turns: 0 is shut.")]
    public Transform leaf;
    public float ajar = 24f;
    [Tooltip("The light behind it, switched off with the music.")]
    public GameObject light;
    public AudioSource orchestra;
    public AudioSource voice;
    public AudioClip slam;
    public AudioClip creak;
    [Tooltip("What has to be in plain sight for it to count as looking.")]
    public Transform mark;
    public LayerMask walls = 1;
    public float angle = 32f;
    public float reach = 22f;
    [Tooltip("Seconds of nobody looking before they dare to go on.")]
    public float nerve = 7f;
    [Tooltip("How much of it comes through a wall.")]
    public float through = 0.25f;

    private bool _playing;
    private float _quiet;
    private float _turned;
    private float _volume;
    private float _next;
    private bool _behind;

    private void Start()
    {
        _volume = orchestra.volume;
        _quiet = nerve;
        light.SetActive(false);
        orchestra.volume = 0f;
    }

    // The hall was asleep while its people were in some room, and a sound does not go on by itself after that.
    private void OnEnable()
    {
        if (_playing) orchestra.Play();
    }

    private void Update()
    {
        if (Looked())
        {
            _quiet = 0f;
            if (_playing)
            {
                _playing = false;
                orchestra.Pause();
                orchestra.volume = 0f;
                light.SetActive(false);
                voice.PlayOneShot(slam);
            }
        }
        else _quiet += Time.deltaTime;

        if (!_playing && _quiet > nerve)
        {
            _playing = true;
            orchestra.Play();
            light.SetActive(true);
            voice.PlayOneShot(creak, 0.4f);
        }
        if (_playing) orchestra.volume = Mathf.MoveTowards(orchestra.volume, Behind() ? _volume * through : _volume, Time.deltaTime * 0.3f);
        float to = _playing ? ajar : 0f;
        if (Mathf.Approximately(_turned, to)) return;
        _turned = Mathf.MoveTowards(_turned, to, Time.deltaTime * (_playing ? 9f : 260f));
        leaf.localRotation = Quaternion.Euler(0f, _turned, 0f);
    }

    // Whether there is a wall, a floor or a pane between them and the local player's ears.
    private bool Behind()
    {
        if (Time.time < _next) return _behind;
        _next = Time.time + 0.3f;
        VRCPlayerApi me = Networking.LocalPlayer;
        if (Utilities.IsValid(me)) _behind = Physics.Linecast(me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head).position, mark.position, walls, QueryTriggerInteraction.Ignore);
        return _behind;
    }

    private bool Looked()
    {
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me)) return false;
        VRCPlayerApi.TrackingData head = me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head);
        Vector3 to = mark.position - head.position;
        if (to.sqrMagnitude > reach * reach) return false;
        if (Vector3.Angle(head.rotation * Vector3.forward, to) > angle) return false;
        return !Physics.Linecast(head.position, mark.position, walls, QueryTriggerInteraction.Ignore);
    }
}
