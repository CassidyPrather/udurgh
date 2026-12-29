using UdonSharp;
using UnityEngine;
using VRC.SDK3.Components;
using VRC.SDKBase;
using VRC.SDK3.Dynamics.Contact.Components;
using VRC.Dynamics;

/// <summary>
/// Something to cook. Held over anything that says Fire it sizzles, and after a while it is done; left there it burns. Every
/// machine near it feels the heat for itself; how far along it is, is for whoever holds it to say, or stands nearest. Its
/// owner may be in another room, where none of this can be felt. What can be eaten is eaten in one go, raw or not, and is raw again a while later.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Cook : UdonSharpBehaviour
{
    [Tooltip("Raw, done, burnt. One is shown at a time.")]
    public GameObject[] looks;
    public VRC_Pickup pickup;
    [Tooltip("What feels the heat. The Relay turns it off for whoever is far away.")]
    public VRCContactReceiver feels;
    [Tooltip("Hears a head near by. Empty for what nobody eats.")]
    public Reactor reactor;
    [Tooltip("Seconds over the heat until it is done, and from then until it is burnt.")]
    public float takes = 12f;
    public float burns = 25f;
    [Tooltip("Seconds after it was eaten or burnt.")]
    public float returns = 45f;
    [Tooltip("Runs while it is over the heat.")]
    public AudioSource sizzle;
    public AudioSource voice;
    public AudioClip lands;
    public AudioClip bite;
    [Tooltip("Rises from it: steam, and smoke once it burns.")]
    public ParticleSystem steam;
    public ParticleSystem smoke;

    private const int Burnt = 2;
    private const int Gone = 3;
    private const float Step = 0.25f;

    [UdonSynced] private byte _state;
    private byte _shown = 255;
    private int _heat;
    private float _done;
    private float _due;
    private bool _going;
    // Where it was when it got hot. A flame that is put out while something lies on it may not say so.
    private Vector3 _over;

    private void Start()
    {
        Look();
    }

    public override void OnContactEnter(ContactEnterInfo info)
    {
        _heat++;
        _over = transform.position;
        if (_going || _state == Gone) return;
        _going = true;
        if (voice != null && lands != null) voice.PlayOneShot(lands, 0.7f);
        if (sizzle != null) sizzle.Play();
        SendCustomEventDelayedSeconds(nameof(_Tick), Step);
    }

    public override void OnContactExit(ContactExitInfo info)
    {
        _heat = Mathf.Max(0, _heat - 1);
    }

    private void OnDisable()
    {
        _heat = 0;
        _going = false;
        if (sizzle != null) sizzle.Stop();
    }

    /// <summary>Runs only while it is hot.</summary>
    public void _Tick()
    {
        if (!_going) return;
        // One that is turned off says nothing of what it was touching, and counts it again when it is back.
        if ((transform.position - _over).sqrMagnitude > 0.25f || feels != null && !feels.enabled) _heat = 0;
        if (_heat <= 0 || _state == Gone)
        {
            _going = false;
            if (sizzle != null) sizzle.Stop();
            return;
        }
        SendCustomEventDelayedSeconds(nameof(_Tick), Step);
        if (_state == Burnt)
        {
            if (smoke != null && Random.value < 0.3f) smoke.Emit(1);
        }
        else if (steam != null && Random.value < 0.35f) steam.Emit(1);
        if (_state >= Burnt || !Tends()) return;
        _done += Step;
        if (_done < (_state == 0 ? takes : burns)) return;
        _done = 0f;
        Become(_state + 1);
    }

    /// <summary>Whether it is this machine that says how far along it is.</summary>
    private bool Tends()
    {
        if (pickup.IsHeld) return Networking.IsOwner(pickup.gameObject);
        VRCPlayerApi[] people = new VRCPlayerApi[VRCPlayerApi.GetPlayerCount()];
        VRCPlayerApi.GetPlayers(people);
        VRCPlayerApi best = null;
        float least = 0f;
        foreach (VRCPlayerApi one in people)
        {
            if (!Utilities.IsValid(one)) continue;
            float off = (one.GetPosition() - transform.position).sqrMagnitude;
            if (best != null && off >= least) continue;
            best = one;
            least = off;
        }
        return best != null && best.isLocal;
    }

    private void Become(int state)
    {
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        _state = (byte)state;
        RequestSerialization();
        Look();
        if (state >= Burnt) Later();
    }

    private void Later()
    {
        _due = Time.time + returns - 0.1f;
        SendCustomEventDelayedSeconds(nameof(_Raw), returns);
    }

    public void _Raw()
    {
        if (_state < Burnt || Time.time < _due) return;
        // Not out of somebody's hand.
        if (pickup.IsHeld) Later();
        else _Restore();
    }

    /// <summary>From the Restorer, to everybody; whoever has it does it.</summary>
    public void _Restore()
    {
        if (!Networking.IsOwner(gameObject) || _state == 0) return;
        _done = 0f;
        Become(0);
    }

    public override void OnOwnershipTransferred(VRCPlayerApi player)
    {
        _done = 0f;
        if (Utilities.IsValid(player) && player.isLocal && _state >= Burnt) Later();
    }

    /// <summary>A head came near.</summary>
    public void _Mine()
    {
        if (reactor.Had("Head")) _Use();
    }

    /// <summary>From the Relay on the pickup.</summary>
    public void _Use()
    {
        if (reactor == null || _state == Gone) return;
        Become(Gone);
    }

    public override void OnDeserialization()
    {
        Look();
    }

    private void Look()
    {
        if (_state == _shown) return;
        bool eaten = _shown != 255 && _state == Gone;
        // There is nothing left to hold.
        if (_state == Gone)
        {
            if (pickup.IsHeld && Networking.IsOwner(pickup.gameObject)) pickup.Drop();
            pickup.pickupable = false;
        }
        else if (_shown == Gone) pickup.pickupable = true;
        _shown = _state;
        for (int i = 0; i < looks.Length; i++)
            if (looks[i] != null) looks[i].SetActive(i == _state);
        if (Time.timeSinceLevelLoad < 3f) return;
        if (eaten && voice != null && bite != null) voice.PlayOneShot(bite);
        if (_state == Burnt && smoke != null) smoke.Emit(10);
    }
}
