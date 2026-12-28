using UdonSharp;
using UnityEngine;
using VRC.SDKBase;
using VRCLightVolumes;

/// <summary>
/// An electric light. A tap or a use switches it for everyone; a knock makes it flicker, and a real blow or anything
/// sharp puts it out for good, or until somebody asks the Restorer; water shorts it for a few seconds. It drives an emissive
/// material and, if given, a VRC Light Volumes point light, never a realtime one.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Lamp : UdonSharpBehaviour
{
    public Reactor reactor;
    public Renderer[] bulbs;
    [Tooltip("Which of each bulb's materials glows.")]
    public int slot;
    [ColorUsage(false, true)] public Color glow = Color.white;
    public PointLightVolumeInstance[] lights;
    public AudioSource voice;
    public AudioClip click;
    public AudioClip fizz;
    public ParticleSystem sparks;
    [Tooltip("Metres a second a bare hand must be moving to break it. 0: hands do not.")]
    public float blow;
    [Tooltip("Cannot be broken.")]
    public bool tough;
    public AudioClip pop;
    public ParticleSystem glass;
    public bool on = true;
    [Tooltip("Leave off where a hand brushing past should not switch it.")]
    public bool tap = true;

    [UdonSynced] private bool _on;
    [UdonSynced] private bool _broken;
    private bool _out;
    private float _level = -1f;
    private float[] _full;
    private MaterialPropertyBlock _block;
    private int _emission;
    private int _flickers;
    // Whether anybody has. It is sent with the other, which may be here before Start is.
    [UdonSynced] private bool _touched;
    private bool _started;

    private void Start()
    {
        Wake();
        _out = _broken;
        Level(Lit());
    }

    private float Lit()
    {
        return _on && !_broken ? 1f : 0f;
    }

    private void Wake()
    {
        if (_started) return;
        _started = true;
        _block = new MaterialPropertyBlock();
        _emission = VRCShader.PropertyToID("_EmissionColor");
        if (lights == null) lights = new PointLightVolumeInstance[0];
        _full = new float[lights.Length];
        for (int i = 0; i < lights.Length; i++) _full[i] = lights[i].Intensity;
        // As it was built, for everybody: nothing need ever arrive about a lamp that nobody has touched.
        if (!_touched) _on = on;
    }

    public override void Interact()
    {
        Set(!_on);
    }

    /// <summary>On every client: the parts that are only for show.</summary>
    public void _Touched()
    {
        if (reactor.Had("Water") || reactor.Had("Wet"))
        {
            if (voice != null && fizz != null) voice.PlayOneShot(fizz);
            if (sparks != null) sparks.Emit(20);
            Flicker(18);
        }
        else if (reactor.speed > 2.5f || reactor.Had("Damage") || reactor.Had("Projectile")) Flicker(8);
    }

    /// <summary>On the client of whoever did it.</summary>
    public void _Mine()
    {
        if (!tough && !_broken && reactor.Blow(blow) > 0)
        {
            Networking.SetOwner(Networking.LocalPlayer, gameObject);
            _broken = true;
            _touched = true;
            RequestSerialization();
            OnDeserialization();
        }
        else if (tap && reactor.Had("Finger") && reactor.speed < 2.5f) Set(!_on);
    }

    /// <summary>From the Restorer, to everybody; whoever has it does it.</summary>
    public void _Restore()
    {
        if (!_broken || !Networking.IsOwner(gameObject)) return;
        _broken = false;
        RequestSerialization();
        OnDeserialization();
    }

    public void Set(bool on_)
    {
        Wake();
        if (_on == on_) return;
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        _on = on_;
        _touched = true;
        RequestSerialization();
        OnDeserialization();
    }

    /// <summary>From what it goes with, which everybody hears of for themselves. Nothing is sent.</summary>
    public void Follow(bool on_)
    {
        Wake();
        if (_on == on_) return;
        _on = on_;
        _touched = true;
        OnDeserialization();
    }

    public override void OnDeserialization()
    {
        Wake();
        bool popped = _broken && !_out;
        _out = _broken;
        if (Time.timeSinceLevelLoad > 3f)
        {
            AudioClip heard = popped ? pop : click;
            if (voice != null && heard != null) voice.PlayOneShot(heard);
            if (popped && glass != null) glass.Emit(16);
            if (popped && sparks != null) sparks.Emit(20);
        }
        Level(Lit());
    }

    public void Flicker(int times)
    {
        if (_broken) return;
        bool idle = _flickers <= 0;
        _flickers = times;
        if (idle) _Flick();
    }

    public void _Flick()
    {
        _flickers--;
        if (_flickers <= 0)
        {
            Level(Lit());
            return;
        }
        if (_broken) Level(0f);
        else Level(_on ? Random.Range(0f, 1f) : Random.Range(0f, 0.25f));
        SendCustomEventDelayedSeconds(nameof(_Flick), Random.Range(0.04f, 0.16f));
    }

    private void Level(float level)
    {
        if (Mathf.Approximately(level, _level)) return;
        _level = level;
        if (bulbs != null)
            foreach (Renderer bulb in bulbs)
            {
                if (bulb == null) continue;
                bulb.GetPropertyBlock(_block, slot);
                _block.SetColor(_emission, glow * level);
                bulb.SetPropertyBlock(_block, slot);
            }
        for (int i = 0; i < lights.Length; i++)
            if (lights[i] != null) lights[i].Intensity = _full[i] * level;
    }
}
