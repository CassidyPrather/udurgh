using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// Hangs, and swings when touched: lamps, baubles, signs, branches. A damped spring about its
/// pivot that costs nothing once it has settled.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Swinger : UdonSharpBehaviour
{
    public Reactor reactor;
    [Tooltip("What moves. Its origin is the hook, and it is at rest as it stands.")]
    public Transform body;
    public float stiffness = 30f;
    public float damping = 1.6f;
    public float push = 60f;
    public float limit = 40f;
    [Tooltip("Whether it hangs from its pivot (a lamp) or stands on it (a plant).")]
    public bool hangs = true;

    private Quaternion _rest;
    private Vector3 _lean, _rate;
    private bool _running;

    private void Start()
    {
        _rest = body.localRotation;
    }

    public void _Touched()
    {
        Vector3 v = body.parent != null ? body.parent.InverseTransformDirection(reactor.velocity) : reactor.velocity;
        v = Vector3.ClampMagnitude(v, 4f);
        float way = hangs ? 1f : -1f;
        Kick(new Vector3(-v.z, 0f, v.x) * push * way);
    }

    /// <summary>Degrees a second, about its parent's x and z.</summary>
    public void Kick(Vector3 rate)
    {
        _rate += rate;
        if (_running) return;
        _running = true;
        SendCustomEventDelayedFrames(nameof(_Step), 1);
    }

    public void _Step()
    {
        float dt = Mathf.Min(Time.deltaTime, 0.033f);
        _rate += (-stiffness * _lean - damping * _rate) * dt;
        _lean = Vector3.ClampMagnitude(_lean + _rate * dt, limit);
        body.localRotation = Quaternion.Euler(_lean) * _rest;
        if (_lean.sqrMagnitude < 0.01f && _rate.sqrMagnitude < 0.05f)
        {
            _lean = Vector3.zero;
            _rate = Vector3.zero;
            body.localRotation = _rest;
            _running = false;
            return;
        }
        SendCustomEventDelayedFrames(nameof(_Step), 1);
    }
}
