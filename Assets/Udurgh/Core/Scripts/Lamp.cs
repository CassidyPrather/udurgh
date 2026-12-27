using UdonSharp;
using UnityEngine;
using VRC.SDKBase;
using VRCLightVolumes;

/// <summary>
/// An electric light. A tap or a use switches it for everyone; a blow makes it flicker; water
/// shorts it for a few seconds. It drives an emissive material and, if given, a VRC Light Volumes
/// point light, never a realtime one.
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
    public bool on = true;
    [Tooltip("Leave off where a hand brushing past should not switch it.")]
    public bool tap = true;

    [UdonSynced] private bool _on;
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
        Level(_on ? 1f : 0f);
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
        if (tap && reactor.Had("Finger") && reactor.speed < 2.5f) Set(!_on);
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
        if (voice != null && click != null && Time.timeSinceLevelLoad > 3f) voice.PlayOneShot(click);
        Level(_on ? 1f : 0f);
    }

    public void Flicker(int times)
    {
        bool idle = _flickers <= 0;
        _flickers = times;
        if (idle) _Flick();
    }

    public void _Flick()
    {
        _flickers--;
        if (_flickers <= 0)
        {
            Level(_on ? 1f : 0f);
            return;
        }
        Level(_on ? Random.Range(0f, 1f) : Random.Range(0f, 0.25f));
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
