using UdonSharp;
using UnityEngine;
using VRC.SDK3.Components;
using VRC.SDKBase;

/// <summary>
/// Glass, china, a crate. Something sharp cracks it and the next blow breaks it; something blunt
/// breaks it at once. Bare hands only do where the room says so, or where it is cracked already and the blow is meant. Everyone sees it broken, until it mends by itself or somebody asks the Restorer. One that is
/// carried about breaks where it lands.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Shatter : UdonSharpBehaviour
{
    public Reactor reactor;
    public GameObject whole;
    public GameObject cracked;
    public GameObject broken;
    public ParticleSystem shards;
    public int shardCount = 40;
    public AudioSource voice;
    public AudioClip crackSound;
    public AudioClip breakSound;
    public Collider blocker;
    [Tooltip("Metres a second a bare hand must be moving to count as a blow. 0: hands do not break it.")]
    public float blow;
    [Tooltip("Seconds. 0 waits for the Restorer.")]
    public float mends = 600f;
    [Tooltip("Tells a blow from somebody brushing past. Only for what has a cracked look.")]
    public Blows blows;
    [Tooltip("The way through it, in its own space. Zero for a thing that has no front.")]
    public Vector3 through;

    [Tooltip("What lies behind it. Nobody can take that while this is whole, and this does not mend while somebody has it.")]
    public Relay guarded;

    [Header("Only for something that is picked up")]
    public VRCPickup carried;
    public Relay relay;

    // Default and Environment: what pieces lie on.
    private const int Floors = 1 | 1 << 11 | 1 << 17;

    [UdonSynced] private byte _state;
    private byte _shown;
    private Vector3 _at;
    private float _due;

    private void Start()
    {
        // The news of it may have come before this. Not to note that would leave it broken here when it is mended.
        _shown = _state;
        Look();
    }

    public void _Touched()
    {
        _at = reactor.at;
    }

    public void _Struck()
    {
        // What it hangs on may have burnt.
        if (_state == 0 && whole != null && !whole.activeInHierarchy) return;
        int how = reactor.Blow(blow);
        if (how == 0 && _state == 1 && blows != null && reactor.byPlayer && blows.Meant(reactor.at, transform.TransformDirection(through))) how = 2;
        if (how > 0) Break(how == 2);
    }

    /// <summary>From the Relay, on the machine that has it: it has come down hard.</summary>
    public void _Fell()
    {
        _at = carried.transform.position;
        Break(true);
    }

    /// <summary>From what is there to break it.</summary>
    public void _Smash()
    {
        _at = shards != null ? shards.transform.position : transform.position;
        Break(true);
    }

    private void Break(bool all)
    {
        if (_state >= 2) return;
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        // Glass that has no cracked look goes all at once.
        _state = (byte)(!all && _state == 0 && cracked != null ? 1 : 2);
        RequestSerialization();
        Change();
        MendLater();
    }

    public void _Mend()
    {
        // A crack and then a break ask for this twice; only the later one counts.
        if (_state != 0 && Time.time >= _due) _Restore();
    }

    /// <summary>From the Restorer, to everybody; whoever has it does it.</summary>
    public void _Restore()
    {
        if (!Networking.IsOwner(gameObject) || _state == 0) return;
        if (guarded != null && guarded.pickup.IsHeld)
        {
            _due = Time.time + 29.9f;
            SendCustomEventDelayedSeconds(nameof(_Mend), 30f);
            return;
        }
        _state = 0;
        RequestSerialization();
        Change();
    }

    public override void OnDeserialization()
    {
        Change();
    }

    /// <summary>Whoever breaks glass and leaves takes the timer with them; the next owner starts it over.</summary>
    public override void OnOwnershipTransferred(VRCPlayerApi player)
    {
        if (Utilities.IsValid(player) && player.isLocal && _state != 0) MendLater();
    }

    private void MendLater()
    {
        if (mends <= 0f) return;
        _due = Time.time + mends - 0.1f;
        SendCustomEventDelayedSeconds(nameof(_Mend), mends);
    }

    private void Change()
    {
        if (_state == _shown) return;
        bool worse = _state > _shown;
        _shown = _state;
        Look();
        if (!worse || Time.timeSinceLevelLoad < 3f) return;
        AudioClip clip = _state == 2 ? breakSound : crackSound;
        if (voice != null && clip != null) voice.PlayOneShot(clip);
        if (_state == 2 && shards != null)
        {
            if (carried != null) shards.transform.position = carried.transform.position;
            else if (_at != Vector3.zero) shards.transform.position = _at;
            shards.Emit(shardCount);
        }
    }

    private void Look()
    {
        if (whole != null) whole.SetActive(_state == 0);
        if (cracked != null) cracked.SetActive(_state == 1);
        if (broken != null) broken.SetActive(_state == 2);
        if (blocker != null) blocker.enabled = _state != 2;
        if (guarded != null) guarded.Shut(_state != 2);
        if (carried == null) return;
        if (_state == 2)
        {
            carried.Drop();
            _Settle();
            // Where it stopped is not known everywhere at once.
            SendCustomEventDelayedSeconds(nameof(_Settle), 1f);
        }
        else if (!carried.pickupable && Networking.IsOwner(carried.gameObject)) relay._Return();
        carried.pickupable = _state != 2;
    }

    public void _Settle()
    {
        if (_state != 2 || broken == null) return;
        Vector3 at = carried.transform.position;
        RaycastHit under;
        if (Physics.Raycast(at + Vector3.up * 0.15f, Vector3.down, out under, 4f, Floors, QueryTriggerInteraction.Ignore)) at = under.point + Vector3.up * 0.003f;
        // The pieces hang on it.
        if (Networking.IsOwner(carried.gameObject)) relay.sync.SetKinematic(true);
        broken.transform.SetPositionAndRotation(at, Quaternion.Euler(0f, carried.transform.eulerAngles.y, 0f));
    }
}
