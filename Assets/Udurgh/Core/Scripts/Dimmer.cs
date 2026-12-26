using UdonSharp;
using UnityEngine;
using VRC.SDKBase;
using VRCLightVolumes;

/// <summary>
/// Turns down a whole room, baked light and all, a step at a time and for everybody in it. The shaders are told how
/// much through one number that they all read, so this is only for a room that cannot be seen from any other.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Dimmer : UdonSharpBehaviour
{
    [Tooltip("How bright each step is. The first is as it was baked.")]
    public float[] levels = { 1f, 0.3f, 0.08f };
    [Tooltip("What is turned to show which step it is, if anything.")]
    public Transform knob;
    public Vector3 turn = new Vector3(0f, 0f, 40f);
    public Reactor reactor;
    public AudioSource voice;
    public AudioClip click;
    [Tooltip("Filled in when the world is put together: what lights avatars and whatever moves.")]
    public LightVolumeInstance air;

    [UdonSynced] private int _step;
    private int _shown;
    private float _now = 1f;
    private bool _here;
    private bool _fading;
    private int _dim;
    private Quaternion _knob;
    private float _full = 1f;
    private bool _started;

    private void Start()
    {
        Wake();
        Look();
    }

    private void Wake()
    {
        if (_started) return;
        _started = true;
        _dim = VRCShader.PropertyToID("_UdonDim");
        if (knob != null) _knob = knob.localRotation;
        if (air != null) _full = air.Intensity;
    }

    public override void Interact()
    {
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        _step = (_step + 1) % levels.Length;
        RequestSerialization();
        Look();
    }

    public void _Mine()
    {
        if (reactor.Had("Finger")) Interact();
    }

    public override void OnDeserialization()
    {
        Look();
    }

    public void _RoomEntered()
    {
        Wake();
        _here = true;
        _now = levels[_step];
        Tell();
    }

    public void _RoomLeft()
    {
        Wake();
        _here = false;
        Tell();
    }

    private void Look()
    {
        Wake();
        if (_step != _shown && _here && voice != null && click != null) voice.PlayOneShot(click);
        _shown = _step;
        if (knob != null) knob.localRotation = _knob * Quaternion.Euler(turn * _step);
        if (_here && !_fading) _Fade();
    }

    public void _Fade()
    {
        _fading = _here && !Mathf.Approximately(_now, levels[_step]);
        if (!_here) return;
        // By as much of what there is each time, which is what looks even.
        _now = Mathf.Lerp(_now, levels[_step], Time.deltaTime * 6f);
        if (Mathf.Abs(_now - levels[_step]) < 0.004f) _now = levels[_step];
        Tell();
        if (_fading) SendCustomEventDelayedFrames(nameof(_Fade), 1);
    }

    private void Tell()
    {
        VRCShader.SetGlobalFloat(_dim, _here ? 1f - _now : 0f);
        if (air != null) air.SetIntensity(_here ? _full * _now : _full);
    }
}
