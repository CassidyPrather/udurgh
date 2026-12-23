using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>Turns, bobs or sways for ever, on each client by itself. Only while its room is being drawn.</summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Idle : UdonSharpBehaviour
{
    [Tooltip("Degrees a second.")]
    public Vector3 spin;
    [Tooltip("Metres, up and down and to the sides.")]
    public Vector3 bob;
    [Tooltip("Degrees, back and forth.")]
    public Vector3 rock;
    public float period = 4f;
    public float offset;

    private Vector3 _at;
    private Quaternion _facing;
    private Renderer _shown;
    private bool _started;

    private void Start()
    {
        _at = transform.localPosition;
        _facing = transform.localRotation;
        _shown = GetComponent<Renderer>();
        _started = true;
    }

    private void Update()
    {
        if (!_started || (_shown != null && !_shown.isVisible)) return;
        float a = (Time.time / period + offset) * 2f * Mathf.PI;
        transform.localPosition = _at + new Vector3(bob.x * Mathf.Sin(a * 0.7f), bob.y * Mathf.Sin(a), bob.z * Mathf.Cos(a * 0.6f));
        transform.localRotation = Quaternion.Euler(rock * Mathf.Sin(a * 0.9f)) * _facing * Quaternion.Euler(spin * Time.time);
    }
}
