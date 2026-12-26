using System;
using UdonSharp;
using UnityEngine;

/// <summary>Hands that say what time it is where each person really is. Clockwise is about +Z, for somebody looking at the face.</summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Clock : UdonSharpBehaviour
{
    [Tooltip("Each points at twelve as it was made.")]
    public Transform hour;
    public Transform minute;
    public Transform second;

    private Quaternion _hour, _minute, _second;
    private float _next;

    private void Start()
    {
        _hour = hour.localRotation;
        _minute = minute.localRotation;
        _second = second.localRotation;
    }

    private void Update()
    {
        if (Time.time < _next) return;
        DateTime now = DateTime.Now;
        // As the next second starts, not some time in the middle of it.
        _next = Time.time + 1.001f - now.Millisecond * 0.001f;
        float s = now.Second, m = now.Minute + s / 60f, h = now.Hour % 12 + m / 60f;
        second.localRotation = _second * Quaternion.Euler(0f, 0f, s * 6f);
        minute.localRotation = _minute * Quaternion.Euler(0f, 0f, m * 6f);
        hour.localRotation = _hour * Quaternion.Euler(0f, 0f, h * 30f);
    }
}
