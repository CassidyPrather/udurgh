using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// Something that catches. Fire lights it; it burns for a while, handing Fire and Hot on to whatever is next to it, and
/// then there is a heap of ash. Water puts it out while it burns, and what has been wetted will not catch until it is dry.
/// The Restorer brings it back.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Burn : UdonSharpBehaviour
{
    public Reactor reactor;
    [Tooltip("All that goes with it.")]
    public GameObject[] whole;
    [Tooltip("What is left. May be nothing.")]
    public GameObject burnt;
    [Tooltip("The flames, their light, their sound and their VRC Contact Sender.")]
    public GameObject burning;
    [Tooltip("What goes black meanwhile.")]
    public Renderer[] skins;
    [Tooltip("What stops people and things while there is something to stop them. Filled in by RoomTools.")]
    public Collider[] solids;
    [Tooltip("Places to sit that go with it. Filled in by RoomTools.")]
    public GameObject[] seats;
    public ParticleSystem smoke;
    public AudioSource voice;
    public AudioClip catches;
    public AudioClip hisses;
    [Tooltip("Seconds.")]
    public float takes = 14f;
    public float damp = 60f;
    [Tooltip("Seconds that it is ash. 0 waits for the Restorer.")]
    public float returns;

    [UdonSynced] private byte _state;
    // By the server's clock.
    [UdonSynced] private double _dry;
    private byte _shown;
    private float _lit;
    private float _due;
    private bool _held;
    private MaterialPropertyBlock _block;
    private int _colour;

    private void Start()
    {
        // It may have been on fire before anybody here came in.
        _shown = _state;
        Look();
        if (_state != 1) return;
        _lit = Time.time;
        _Char();
    }

    public void _Mine()
    {
        double now = Networking.GetServerTimeInSeconds();
        if (reactor.Had("Water") || reactor.Had("Wet"))
        {
            // Rain goes on and on. Once in a while is enough to say so.
            if (_state == 2 || (_state == 0 && Damp(damp * 0.5f))) return;
            Networking.SetOwner(Networking.LocalPlayer, gameObject);
            _dry = now + damp;
            _state = 0;
            RequestSerialization();
            Change();
            return;
        }
        if (_state != 0 || _held || !reactor.Had("Fire")) return;
        // A flame on its way past does not do it.
        _held = true;
        SendCustomEventDelayedSeconds(nameof(_Catch), 0.6f);
    }

    public void _Catch()
    {
        _held = false;
        if (_state != 0) return;
        if (Damp(0f))
        {
            if (voice != null && hisses != null) voice.PlayOneShot(hisses, 0.5f);
            if (smoke != null) smoke.Emit(4);
            return;
        }
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        _state = 1;
        RequestSerialization();
        Change();
        Wait(takes);
    }

    /// <summary>Whether it is wet for longer than that. The server's clock may be below 0, and starts again from there.</summary>
    private bool Damp(float over)
    {
        return _dry != 0 && Networking.CalculateServerDeltaTime(_dry, Networking.GetServerTimeInSeconds()) > over;
    }

    private void Wait(float seconds)
    {
        _due = Time.time + seconds - 0.1f;
        SendCustomEventDelayedSeconds(nameof(_Next), seconds);
    }

    public void _Next()
    {
        if (!Networking.IsOwner(gameObject) || _state == 0 || Time.time < _due) return;
        if (_state == 2)
        {
            _Restore();
            return;
        }
        _state = 2;
        RequestSerialization();
        Change();
        if (returns > 0f) Wait(returns);
    }

    /// <summary>Whoever lit it has left, and it burns on.</summary>
    public override void OnOwnershipTransferred(VRCPlayerApi player)
    {
        if (!Utilities.IsValid(player) || !player.isLocal) return;
        if (_state == 1) Wait(takes);
        else if (_state == 2 && returns > 0f) Wait(returns);
    }

    /// <summary>From the Restorer, to everybody; whoever has it does it.</summary>
    public void _Restore()
    {
        if (!Networking.IsOwner(gameObject) || (_state == 0 && _dry == 0)) return;
        _state = 0;
        _dry = 0;
        RequestSerialization();
        Change();
    }

    public override void OnDeserialization()
    {
        Change();
    }

    private void Change()
    {
        if (_state == _shown) return;
        byte before = _shown;
        _shown = _state;
        Look();
        if (_state == 1)
        {
            _lit = Time.time;
            _Char();
        }
        else if (before == 1 && _state == 0 && smoke != null) smoke.Emit(16);
        if (Time.timeSinceLevelLoad < 3f || voice == null) return;
        if (_state == 1) voice.PlayOneShot(catches);
        else if (before == 1 && _state == 0) voice.PlayOneShot(hisses);
    }

    /// <summary>Blacker by the moment.</summary>
    public void _Char()
    {
        if (_state != 1) return;
        Black(1f - 0.93f * Mathf.Clamp01((Time.time - _lit) / takes));
        SendCustomEventDelayedSeconds(nameof(_Char), 0.25f);
    }

    private void Black(float left)
    {
        if (_block == null)
        {
            _block = new MaterialPropertyBlock();
            _colour = VRCShader.PropertyToID("_Color");
        }
        foreach (Renderer skin in skins)
        {
            if (skin == null) continue;
            Material[] wears = skin.sharedMaterials;
            for (int i = 0; i < wears.Length; i++)
            {
                if (wears[i] == null || !wears[i].HasProperty(_colour)) continue;
                Color was = wears[i].GetColor(_colour);
                skin.GetPropertyBlock(_block, i);
                _block.SetColor(_colour, new Color(was.r * left, was.g * left, was.b * left, was.a));
                skin.SetPropertyBlock(_block, i);
            }
        }
    }

    private void Look()
    {
        bool there = _state != 2;
        if (!there) Rise();
        foreach (GameObject one in whole) if (one != null) one.SetActive(there);
        if (solids != null) foreach (Collider one in solids) if (one != null) one.enabled = there;
        if (seats != null) foreach (GameObject one in seats) if (one != null) one.SetActive(there);
        if (burnt != null) burnt.SetActive(!there);
        burning.SetActive(_state == 1);
        if (_state == 0 && _block != null) Black(1f);
    }

    /// <summary>Nobody sits in a heap of ash.</summary>
    private void Rise()
    {
        VRCPlayerApi me = Networking.LocalPlayer;
        if (seats == null || !Utilities.IsValid(me)) return;
        foreach (GameObject one in seats)
        {
            if (one == null || !one.activeInHierarchy) continue;
            VRCStation chair = (VRCStation)one.GetComponent(typeof(VRCStation));
            if (chair != null && (me.GetPosition() - one.transform.position).sqrMagnitude < 1.5f) chair.ExitStation(me);
        }
    }
}
