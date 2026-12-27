using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// A candle, a stove ring, a campfire. Fire or Hot lights it, Water, Wet, Wind, Cold or Freezer
/// puts it out (hot water is still water), and using it does either. While it burns its own sender carries Fire and Hot, so
/// one flame lights the next, and other people's avatars feel it.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Flame : UdonSharpBehaviour
{
    public Reactor reactor;
    [Tooltip("The flame itself, its halo and its VRC Contact Sender.")]
    public GameObject burning;
    [Tooltip("A wisp of smoke, let go when it goes out.")]
    public ParticleSystem smoke;
    public AudioSource voice;
    public AudioClip catches;
    public AudioClip hisses;
    public bool lit = true;
    [Tooltip("If set, it lights itself again after this many seconds.")]
    public float relights;
    [Tooltip("Optional: a light that goes with it.")]
    public Lamp lamp;

    [UdonSynced] private bool _lit;
    // Whether anybody has. It is sent with the other, which may be here before Start is.
    [UdonSynced] private bool _touched;
    private bool _shown;

    private void Start()
    {
        // As it was built, for everybody, until somebody touches it.
        if (!_touched) _lit = lit;
        _shown = _lit;
        Look();
    }

    public void _Mine()
    {
        if (reactor.Had("Water") || reactor.Had("Wet") || reactor.Had("Wind")
            || reactor.Had("Cold") || reactor.Had("Freezer")) Set(false);
        else if (reactor.Had("Fire") || reactor.Had("Hot")) Set(true);
    }

    public override void Interact()
    {
        Set(!_lit);
    }

    public void Set(bool on)
    {
        if (_lit == on) return;
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        _lit = on;
        _touched = true;
        RequestSerialization();
        OnDeserialization();
        if (!on && relights > 0f) SendCustomEventDelayedSeconds(nameof(_Relight), relights);
    }

    /// <summary>Whoever put it out has left, and it is for somebody else to light it again.</summary>
    public override void OnOwnershipTransferred(VRCPlayerApi player)
    {
        if (relights > 0f && !_lit && Utilities.IsValid(player) && player.isLocal) SendCustomEventDelayedSeconds(nameof(_Relight), relights);
    }

    public void _Relight()
    {
        if (Networking.IsOwner(gameObject)) Set(true);
    }

    public override void OnDeserialization()
    {
        if (_shown == _lit) return;
        _shown = _lit;
        Look();
        if (Time.timeSinceLevelLoad < 3f) return;
        AudioClip clip = _lit ? catches : hisses;
        if (voice != null && clip != null) voice.PlayOneShot(clip);
        if (!_lit && smoke != null) smoke.Emit(6);
    }

    private void Look()
    {
        if (burning != null) burning.SetActive(_lit);
        if (lamp != null) lamp.Follow(_lit);
    }
}
