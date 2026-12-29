using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// The house intercom. Press at any of its stations: four bells ring everywhere, the lamps go red, and until you press
/// again, walk off or run out of breath, everybody hears you wherever they are, over a crackling line.
/// VRChat gives no way to put a voice itself through a filter, so the line is a sound laid under it.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Intercom : UdonSharpBehaviour
{
    public Earshot ears;
    [Tooltip("In a bolted room it says nothing.")]
    public Locks locks;
    [Tooltip("Heard the same everywhere.")]
    public AudioSource voice;
    public AudioClip bells;
    public AudioClip over;
    [Tooltip("The line: a loop, heard the same everywhere.")]
    public AudioSource line;
    [Tooltip("One to a station. Lit while somebody is on.")]
    public GameObject[] lit;
    [Tooltip("When the bells have done, and you can speak.")]
    public float rings = 2.6f;
    public float longest = 60f;
    [Tooltip("Metres from where you pressed.")]
    public float leash = 2.5f;

    [UdonSynced] private int _who = -1;
    private int _heard = -1;
    private float _opens;
    private Vector3 _from;
    private float _until;

    private void Start()
    {
        foreach (GameObject lamp in lit) lamp.SetActive(false);
        Hear();
    }

    /// <summary>From the Press at each station.</summary>
    public void _Talk()
    {
        VRCPlayerApi me = Networking.LocalPlayer;
        if (_who == me.playerId)
        {
            Say(-1);
            return;
        }
        // One at a time.
        if (_who >= 0 && Utilities.IsValid(VRCPlayerApi.GetPlayerById(_who))) return;
        _from = me.GetPosition();
        _until = Time.time + longest;
        Say(me.playerId);
        SendCustomEventDelayedSeconds(nameof(_Watch), 0.5f);
    }

    public void _Watch()
    {
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me) || _who != me.playerId) return;
        if (Time.time > _until || (me.GetPosition() - _from).sqrMagnitude > leash * leash) Say(-1);
        else SendCustomEventDelayedSeconds(nameof(_Watch), 0.5f);
    }

    private void Say(int who)
    {
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        _who = who;
        RequestSerialization();
        Hear();
    }

    public override void OnDeserialization()
    {
        Hear();
    }

    public override void OnPlayerLeft(VRCPlayerApi player)
    {
        // Whose it is then is only settled a little later.
        if (_who >= 0) SendCustomEventDelayedSeconds(nameof(_Gone), 1.5f);
    }

    public void _Gone()
    {
        if (_who >= 0 && Networking.IsOwner(gameObject) && !Utilities.IsValid(VRCPlayerApi.GetPlayerById(_who))) Say(-1);
    }

    private void Hear()
    {
        if (_who == _heard) return;
        if (_heard >= 0)
        {
            line.Stop();
            ears.Lift(null);
        }
        _heard = _who;
        foreach (GameObject lamp in lit) lamp.SetActive(_heard >= 0);
        if (!Private()) voice.PlayOneShot(_heard >= 0 ? bells : over);
        if (_heard < 0) return;
        _opens = Time.time + rings - 0.05f;
        SendCustomEventDelayedSeconds(nameof(_Open), rings);
    }

    private bool Private()
    {
        return locks != null && locks.Private();
    }

    /// <summary>The bells have done. One that belongs to a call that is over already does nothing.</summary>
    public void _Open()
    {
        if (_heard < 0 || Time.time < _opens) return;
        VRCPlayerApi who = VRCPlayerApi.GetPlayerById(_heard);
        if (!Utilities.IsValid(who)) return;
        // Somebody may shoot a bolt, or draw one, while it goes on.
        bool shut = Private();
        if (shut && line.isPlaying)
        {
            line.Stop();
            ears.Lift(null);
        }
        else if (!shut && !line.isPlaying)
        {
            line.Play();
            if (!who.isLocal) ears.Lift(who);
        }
        _opens = Time.time + 0.45f;
        SendCustomEventDelayedSeconds(nameof(_Open), 0.5f);
    }
}
