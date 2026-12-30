using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// The bolt on the inside of a room's door. Whoever is in the room can shoot it, and then the door is shut: see
/// Locks.cs for what that means. When nobody is left inside, it draws itself.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Bolt : UdonSharpBehaviour
{
    public Locks locks;
    [Tooltip("Of the director's rooms.")]
    public int room;
    [Tooltip("Slides along its own x.")]
    public Transform slide;
    public float travel = 0.05f;
    [Tooltip("Half one colour and half another. Turns about its own z.")]
    public Transform flag;
    public AudioSource voice;
    public AudioClip shoots;
    public AudioClip draws;

    [UdonSynced] private bool _shut;
    // By the server's clock.
    [UdonSynced] private double _since;
    // Nobody was in the cellar then, so whoever is there now went down from here.
    [UdonSynced] private bool _below;
    private bool _shown;
    private Vector3 _rest;
    private Quaternion _turn;
    private bool _started;
    private int _empty;

    private void Start()
    {
        Wake();
        SendCustomEventDelayedSeconds(nameof(_Look), 1f + room * 0.07f);
    }

    private void Wake()
    {
        if (_started) return;
        _started = true;
        if (slide != null) _rest = slide.localPosition;
        if (flag != null) _turn = flag.localRotation;
        InteractionText = "Bolt the door";
    }

    public bool Shut()
    {
        return _shut;
    }

    /// <summary>When it was shut. Whoever came into the world after that was not in the room.</summary>
    public double Since()
    {
        return _since;
    }

    public override void Interact()
    {
        // Nobody else is near enough, but a hand that reaches through a wall is still a hand.
        if (locks.director.here != room || locks.Barred(room)) return;
        Turn(!_shut);
    }

    private void Turn(bool shut)
    {
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        _shut = shut;
        _below = shut && locks.Vacant(room);
        _since = Networking.GetServerTimeInSeconds();
        RequestSerialization();
        Change();
    }

    public override void OnDeserialization()
    {
        Change();
    }

    private void Change()
    {
        Wake();
        if (_shown == _shut) return;
        _shown = _shut;
        _empty = 0;
        if (slide != null) slide.localPosition = _rest + slide.localRotation * Vector3.right * (_shut ? travel : 0f);
        if (flag != null) flag.localRotation = _turn * Quaternion.Euler(0f, 0f, _shut ? 180f : 0f);
        InteractionText = _shut ? "Draw the bolt" : "Bolt the door";
        locks.Changed(room);
        if (voice != null && locks.director.here == room && Time.timeSinceLevelLoad > 3f) voice.PlayOneShot(_shut ? shoots : draws);
    }

    /// <summary>Once a second, on the machine that has it: is anybody still in there?</summary>
    public void _Look()
    {
        SendCustomEventDelayedSeconds(nameof(_Look), 1f);
        Change();
        if (!_shut || !Networking.IsOwner(gameObject)) return;
        _empty = locks.Empty(room) && !(_below && !locks.Vacant(room)) ? _empty + 1 : 0;
        if (_empty >= 3) Turn(false);
    }
}
