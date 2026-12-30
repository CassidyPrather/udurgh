using System;
using TMPro;
using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>One clock of the commons countdown and the ball over it, for one midnight. It goes by the network's clock and sends
/// nothing. All of them set off the same fireworks: their midnights are an hour or more apart.</summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class CommonsNewYearCountdown : UdonSharpBehaviour
{
    [Tooltip("When it is midnight there, in hours after midnight UTC")] public int hoursAfterUtc;
    public TextMeshPro[] displays;
    public Transform rotor;
    public ParticleSystem[] fireworks;
    public float degreesPerSecond = 12f;
    [Tooltip("Waits at the top, and comes down through the last seconds")] public Transform ball;
    public float ballTop;
    public float ballBottom;
    public float dropSeconds = 60f;

    [Header("What is heard of the fireworks, in the order it comes")]
    public AudioSource voice;
    public AudioClip[] bangs;
    [Tooltip("Seconds after midnight")] public float[] bangAt;
    public float[] bangLoud;

    private int _nextBang;
    private float _began = -1f;
    private DateTime _midnightUtc;
    private float _nextTextUpdate;
    private int _lastSecondsLeft = -1;
    private bool _celebrated;
    private float _remaining;
    private float _remainingAsOf;
    private float _dropped = -1f;

    private void Start()
    {
        _midnightUtc = new DateTime(2027, 1, 1, hoursAfterUtc, 0, 0, DateTimeKind.Utc);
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
        if (elapsed >= _nextTextUpdate) ReadClock(elapsed);
        MoveBall(elapsed);
        if (_began >= 0f) Sound(elapsed - _began);
    }

    private void Sound(float since)
    {
        while (_nextBang < bangs.Length && since >= bangAt[_nextBang])
        {
            // Whoever was held up hears the rest on time, and not all of it at once.
            if (since - bangAt[_nextBang] < 0.3f && bangs[_nextBang] != null) voice.PlayOneShot(bangs[_nextBang], bangLoud[_nextBang]);
            _nextBang++;
        }
        if (_nextBang >= bangs.Length) _began = -1f;
    }

    /// <summary>Where the ball is follows from the time alone, so whoever comes in late sees it where everybody does.</summary>
    private void MoveBall(float elapsed)
    {
        if (ball == null) return;
        float left = _remaining - (elapsed - _remainingAsOf);
        float dropped = Mathf.Clamp01(1f - left / dropSeconds);
        if (dropped == _dropped) return;
        _dropped = dropped;
        Vector3 at = ball.localPosition;
        at.y = Mathf.Lerp(ballTop, ballBottom, dropped);
        ball.localPosition = at;
    }

    private void ReadClock(float elapsed)
    {
        DateTime now = Networking.GetNetworkDateTime();
        // The SDK can return an unset clock in a local preview or before the network clock is ready.
        if (now.Year < 2000) now = DateTime.UtcNow;
        double remaining = (_midnightUtc - now).TotalSeconds;
        _remaining = (float)remaining;
        _remainingAsOf = elapsed;
        int secondsLeft = remaining > 0 ? (int)Math.Ceiling(remaining) : 0;
        _nextTextUpdate = secondsLeft > 0 ? elapsed + 1.002f - now.Millisecond * 0.001f : elapsed + 10f;

        if (secondsLeft == 0 && _lastSecondsLeft > 0 && remaining > -8 && !_celebrated)
        {
            _celebrated = true;
            if (fireworks != null)
                foreach (ParticleSystem burst in fireworks)
                    if (burst != null) burst.Play();
            if (voice != null && bangs != null)
            {
                _nextBang = 0;
                _began = elapsed;
            }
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
