using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>A sash, a cupboard door, a lid: it swings open and shut for everybody, at a use or the touch of a finger. A drawer slides.</summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Hinge : UdonSharpBehaviour
{
    public Reactor reactor;
    [Tooltip("About its own pivot, in its own space, this many degrees.")]
    public Vector3 axis = Vector3.up;
    public float open = 75f;
    [Tooltip("For a drawer: metres it comes out, in its own space, and it does not turn")] public Vector3 slide;
    public float seconds = 0.7f;
    [Tooltip("Off while it moves, so that it shuts nobody in a wall.")]
    public Collider[] solids;
    public AudioSource voice;
    public AudioClip creak;
    public AudioClip shuts;

    [UdonSynced] private bool _open;
    private Quaternion _rest;
    private Vector3 _restAt;
    private bool _started;
    private bool _moving;
    private bool _shown;
    private float _at;

    private void Start()
    {
        Wake();
        // The news of it may have come before this.
        if (_shown == _open) return;
        _shown = _open;
        _at = _open ? 1f : 0f;
        Turn();
    }

    private void Wake()
    {
        if (_started) return;
        _started = true;
        _rest = transform.localRotation;
        _restAt = transform.localPosition;
    }

    public override void Interact()
    {
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        _open = !_open;
        RequestSerialization();
        Change();
    }

    public void _Mine()
    {
        if (reactor.Had("Finger")) Interact();
    }

    public override void OnDeserialization()
    {
        Change();
    }

    private void Change()
    {
        Wake();
        if (_shown == _open) return;
        _shown = _open;
        if (Time.timeSinceLevelLoad < 3f)
        {
            _at = _open ? 1f : 0f;
            Turn();
            return;
        }
        if (voice != null && creak != null) voice.PlayOneShot(creak);
        if (_moving) return;
        _moving = true;
        foreach (Collider one in solids) if (one != null) one.enabled = false;
        _Step();
    }

    public void _Step()
    {
        float to = _open ? 1f : 0f;
        _at = Mathf.MoveTowards(_at, to, Time.deltaTime / seconds);
        Turn();
        if (_at != to)
        {
            SendCustomEventDelayedFrames(nameof(_Step), 1);
            return;
        }
        _moving = false;
        foreach (Collider one in solids) if (one != null) one.enabled = true;
        if (!_open && voice != null && shuts != null) voice.PlayOneShot(shuts, 0.6f);
    }

    private void Turn()
    {
        float by = Mathf.SmoothStep(0f, 1f, _at);
        if (slide != Vector3.zero) transform.localPosition = _restAt + _rest * slide * by;
        else transform.localRotation = _rest * Quaternion.AngleAxis(open * by, axis);
    }
}
