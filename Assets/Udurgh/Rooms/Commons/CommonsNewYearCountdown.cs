using System;
using TMPro;
using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>Keeps the commons countdown on a shared UTC deadline without sending sync events.</summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class CommonsNewYearCountdown : UdonSharpBehaviour
{
    public TextMeshPro[] displays;
    public Transform rotor;
    public ParticleSystem[] fireworks;
    public float degreesPerSecond = 12f;

    private DateTime _midnightUtc;
    private float _nextTextUpdate;
    private int _lastSecondsLeft = -1;
    private bool _celebrated;

    private void Start()
    {
        _midnightUtc = new DateTime(2027, 1, 1, 0, 0, 0, DateTimeKind.Utc);
    }

    private void OnEnable()
    {
        _nextTextUpdate = 0f;
    }

    private void Update()
    {
        if (rotor != null)
            rotor.Rotate(0f, degreesPerSecond * Time.deltaTime, 0f, Space.Self);

        float elapsed = Time.unscaledTime;
        if (elapsed < _nextTextUpdate) return;

        DateTime now = Networking.GetNetworkDateTime();
        // The SDK can return an unset clock in a local preview or before the network clock is ready.
        if (now.Year < 2000) now = DateTime.UtcNow;
        double remaining = (_midnightUtc - now).TotalSeconds;
        int secondsLeft = remaining > 0 ? (int)Math.Ceiling(remaining) : 0;
        _nextTextUpdate = secondsLeft > 0 ? elapsed + 1.002f - now.Millisecond * 0.001f : elapsed + 10f;

        if (secondsLeft == 0 && _lastSecondsLeft > 0 && remaining > -8 && !_celebrated)
        {
            _celebrated = true;
            if (fireworks != null)
                foreach (ParticleSystem burst in fireworks)
                    if (burst != null) burst.Play();
        }
        if (secondsLeft == _lastSecondsLeft) return;
        _lastSecondsLeft = secondsLeft;
        if (displays == null) return;

        string value = secondsLeft > 0 ? FormatRemaining(secondsLeft) : "HAPPY 2027";
        foreach (TextMeshPro display in displays)
            if (display != null) display.text = value;
    }

    private string FormatRemaining(int remaining)
    {
        int days = remaining / 86400;
        int hours = remaining / 3600 % 24;
        int minutes = remaining / 60 % 60;
        int seconds = remaining % 60;
        string clock = TwoDigits(hours) + ":" + TwoDigits(minutes) + ":" + TwoDigits(seconds);
        return days > 0 ? days.ToString() + "d " + clock : clock;
    }

    private string TwoDigits(int value)
    {
        return value < 10 ? "0" + value.ToString() : value.ToString();
    }
}
