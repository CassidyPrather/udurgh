using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// Something to eat or drink. It carries ConsumableFood or ConsumableDrink, so avatars that react
/// to those do; held to a head it is bitten, a stage at a time, and comes back whole later. Water
/// from a kettle fills an empty cup straight away.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Edible : UdonSharpBehaviour
{
    public Reactor reactor;
    [Tooltip("Whole first, crumbs last. One is shown at a time.")]
    public GameObject[] stages;
    public ParticleSystem crumbs;
    public AudioSource voice;
    public AudioClip bite;
    public float returns = 30f;

    [UdonSynced] private byte _eaten;
    private byte _shown = 255;
    private float _bitten;

    private const float Stale = 300f;

    private void Start()
    {
        Look();
    }

    public void _Mine()
    {
        if (reactor.Had("Head")) Bite();
        else if (_eaten > 0 && (reactor.Had("Water") || reactor.Had("ConsumableDrink")))
        {
            Networking.SetOwner(Networking.LocalPlayer, gameObject);
            _Return();
        }
    }

    /// <summary>From the Relay on the pickup.</summary>
    public void _Use()
    {
        Bite();
    }

    private void Bite()
    {
        if (_eaten >= stages.Length - 1) return;
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        _eaten++;
        RequestSerialization();
        Look();
        Later();
    }

    /// <summary>Eaten up, it is back soon. With a bite or two out of it, once nobody has wanted the rest for a good while.</summary>
    private void Later()
    {
        _bitten = Time.time;
        if (_eaten >= stages.Length - 1) SendCustomEventDelayedSeconds(nameof(_Return), returns);
        else SendCustomEventDelayedSeconds(nameof(_Left), Stale);
    }

    public void _Left()
    {
        if (_eaten > 0 && Time.time > _bitten + Stale - 1f) _Return();
    }

    /// <summary>From the Restorer, to everybody; whoever has it does it.</summary>
    public void _Restore()
    {
        if (_eaten > 0) _Return();
    }

    public void _Return()
    {
        if (!Networking.IsOwner(gameObject)) return;
        _eaten = 0;
        RequestSerialization();
        Look();
    }

    public override void OnOwnershipTransferred(VRCPlayerApi player)
    {
        if (Utilities.IsValid(player) && player.isLocal && _eaten > 0) Later();
    }

    public override void OnDeserialization()
    {
        Look();
    }

    private void Look()
    {
        if (_eaten == _shown) return;
        bool bitten = _shown != 255 && _eaten > _shown;
        _shown = _eaten;
        for (int i = 0; i < stages.Length; i++)
            if (stages[i] != null) stages[i].SetActive(i == _eaten);
        if (!bitten) return;
        if (voice != null && bite != null) voice.PlayOneShot(bite);
        if (crumbs != null) crumbs.Emit(8);
    }
}
