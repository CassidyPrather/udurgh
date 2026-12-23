using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// A flower that opens to whoever reaches for it and closes again when it has been let alone.
/// Water keeps it open longer; fire and freezing shut it at once.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Bloom : UdonSharpBehaviour
{
    public Reactor reactor;
    public Transform[] petals;
    [Tooltip("Degrees each petal folds, about its own x, between shut and open.")]
    public float shut;
    public float open = 70f;
    public float opens = 1.6f;
    public float stays = 7f;
    public Transform heart;

    private Quaternion[] _rest;
    private float _now, _until;
    private bool _running;

    private void Start()
    {
        _rest = new Quaternion[petals.Length];
        for (int i = 0; i < petals.Length; i++) _rest[i] = petals[i].localRotation;
        Pose();
    }

    public void _Touched()
    {
        if (reactor.Had("Fire") || reactor.Had("Hot") || reactor.Had("Freezer") || reactor.Had("Freezing")) _until = 0f;
        else _until = Time.time + (reactor.Had("Water") || reactor.Had("Wet") ? stays * 4f : stays);
        if (_running || _rest == null) return;
        _running = true;
        _Step();
    }

    public void _Step()
    {
        float to = Time.time < _until ? 1f : 0f;
        _now = Mathf.MoveTowards(_now, to, Time.deltaTime / (to > 0f ? opens : opens * 2.5f));
        Pose();
        _running = _now > 0f || to > 0f;
        if (!_running) return;
        // Once it is open there is nothing to do but wait.
        if (_now >= 1f) SendCustomEventDelayedSeconds(nameof(_Step), 0.25f);
        else SendCustomEventDelayedFrames(nameof(_Step), 1);
    }

    private void Pose()
    {
        float ease = _now * _now * (3f - 2f * _now);
        for (int i = 0; i < petals.Length; i++)
        {
            float late = Mathf.Clamp01(ease * 1.4f - 0.4f * i / petals.Length);
            petals[i].localRotation = _rest[i] * Quaternion.Euler(Mathf.Lerp(shut, open, late), 0f, 0f);
        }
        if (heart != null) heart.localScale = Vector3.one * Mathf.Lerp(0.35f, 1f, ease);
    }
}
