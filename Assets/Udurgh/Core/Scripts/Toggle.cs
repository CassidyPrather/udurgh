using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>Turns things on or off: a mirror for whoever asked, or something everybody shares.</summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Toggle : UdonSharpBehaviour
{
    public GameObject[] shown;
    public GameObject[] hidden;
    public bool on;
    [Tooltip("Off: only the person who pressed it sees the change.")]
    public bool everyone;
    public Reactor reactor;
    public AudioSource voice;
    public AudioClip click;

    [UdonSynced] private bool _on;
    // Whether anybody has. It is sent with the other, which may be here before Start is.
    [UdonSynced] private bool _touched;
    private bool _now;

    private void Start()
    {
        // As it was built, for everybody, until somebody touches it.
        if (!_touched) _on = on;
        _now = everyone ? _on : on;
        Look();
    }

    public override void Interact()
    {
        _now = !_now;
        if (everyone)
        {
            Networking.SetOwner(Networking.LocalPlayer, gameObject);
            _on = _now;
            _touched = true;
            RequestSerialization();
        }
        Look();
        if (voice != null && click != null) voice.PlayOneShot(click);
    }

    public void _Mine()
    {
        if (reactor.Had("Finger")) Interact();
    }

    public override void OnDeserialization()
    {
        if (!everyone || _now == _on) return;
        _now = _on;
        Look();
        if (voice != null && click != null) voice.PlayOneShot(click);
    }

    private void Look()
    {
        if (shown != null) foreach (GameObject one in shown) if (one != null) one.SetActive(_now);
        if (hidden != null) foreach (GameObject one in hidden) if (one != null) one.SetActive(!_now);
    }
}
