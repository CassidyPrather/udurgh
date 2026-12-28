using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>A sash, a cupboard door, a lid: it swings open and shut for everybody, at a use or the touch of a finger.</summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Hinge : UdonSharpBehaviour
{
    public Reactor reactor;
    [Tooltip("About its own pivot, in its own space, this many degrees.")]
    public Vector3 axis = Vector3.up;
    public float open = 75f;
    public float seconds = 0.7f;
    [Tooltip("Off while it moves, so that it shuts nobody in a wall.")]
    public Collider[] solids;
    public AudioSource voice;
    public AudioClip creak;
    public AudioClip shuts;

    [UdonSynced] private bool _open;
    private Quaternion _rest;
    private bool _started;
    private bool _moving;
    private bool _shown;
    private float _at;

    private void Start()
    {
        Wake();
    }

    private void Wake()
    {
        if (_started) return;
        _started = true;
        _rest = transform.localRotation;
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
        transform.localRotation = _rest * Quaternion.AngleAxis(open * Mathf.SmoothStep(0f, 1f, _at), axis);
    }
}
