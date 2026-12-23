using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// Glass. A hard enough knock, or anything that carries Damage, Weapon or Projectile, cracks it;
/// a second breaks it. Everyone sees it broken, and it is swept up and whole again after a while.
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
    [Tooltip("Metres a second a bare hand must be moving to count as a blow.")]
    public float blow = 3.2f;
    public float mends = 45f;

    [UdonSynced] private byte _state;
    private byte _shown;
    private Vector3 _at;

    private void Start()
    {
        Look();
    }

    public void _Touched()
    {
        _at = reactor.at;
    }

    public void _Struck()
    {
        bool hard = reactor.Had("Damage") || reactor.Had("DamageBlunt") || reactor.Had("DamageSharp")
            || reactor.Had("Weapon") || reactor.Had("Projectile") || reactor.speed > blow;
        if (!hard || _state >= 2) return;
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        _state = (byte)(_state + 1);
        RequestSerialization();
        Change();
        if (_state == 2) SendCustomEventDelayedSeconds(nameof(_Mend), mends);
    }

    public void _Mend()
    {
        if (!Networking.IsOwner(gameObject) || _state == 0) return;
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
        if (Utilities.IsValid(player) && player.isLocal && _state == 2) SendCustomEventDelayedSeconds(nameof(_Mend), mends);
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
            if (_at != Vector3.zero) shards.transform.position = _at;
            shards.Emit(shardCount);
        }
    }

    private void Look()
    {
        if (whole != null) whole.SetActive(_state == 0);
        if (cracked != null) cracked.SetActive(_state == 1);
        if (broken != null) broken.SetActive(_state == 2);
        if (blocker != null) blocker.enabled = _state != 2;
    }
}
