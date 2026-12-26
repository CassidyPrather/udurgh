using UdonSharp;
using UnityEngine;
using VRC.SDKBase;
using VRC.Udon.Common;

/// <summary>
/// What the local player's hands and keys do while they are at a game. A game asks for them with Take, reads x, y and
/// held, and hears _Press, _Let and, once they are gone again, _Quit. Feet can be held, so that the keys that walk can
/// steer; the view never is. Jumping, looking away, walking off or respawning all let go.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Controls : UdonSharpBehaviour
{
    [HideInInspector] public UdonSharpBehaviour game;
    [HideInInspector] public float x;
    [HideInInspector] public float y;
    [HideInInspector] public bool held;

    private Transform _at;
    private Vector3 _stick;
    private bool _pins;
    private bool _watching;
    private bool _gripping;
    private HandType _hand;
    private float _since;
    private float _away;

    /// <summary>at: what they face, its +Z towards them. stick: the top of a stick on it, for a hand to take hold of.</summary>
    public void Take(UdonSharpBehaviour who, Transform at, Vector3 stick, bool pins)
    {
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me)) return;
        Leave();
        game = who;
        _at = at;
        _stick = stick;
        _pins = pins;
        _since = Time.time;
        _away = 0f;
        if (pins) me.Immobilize(true);
        if (_watching) return;
        _watching = true;
        SendCustomEventDelayedSeconds(nameof(_Watch), 0.2f);
    }

    public void Leave()
    {
        UdonSharpBehaviour was = game;
        game = null;
        x = 0f;
        y = 0f;
        held = false;
        _gripping = false;
        if (was == null) return;
        if (_pins && Utilities.IsValid(Networking.LocalPlayer)) Networking.LocalPlayer.Immobilize(false);
        was.SendCustomEvent("_Quit");
    }

    public void _Watch()
    {
        _watching = game != null;
        if (!_watching) return;
        SendCustomEventDelayedSeconds(nameof(_Watch), 0.2f);
        VRCPlayerApi.TrackingData head = Networking.LocalPlayer.GetTrackingData(VRCPlayerApi.TrackingDataType.Head);
        Vector3 to = _at.position - head.position;
        // Up and down does not count: a deck is well below the eyes.
        Vector3 ahead = head.rotation * Vector3.forward;
        to.y = 0f;
        ahead.y = 0f;
        _away = Vector3.Angle(to, ahead) > 75f ? _away + 0.2f : 0f;
        if (to.magnitude > (_pins ? 2.2f : 4.5f) || _away > 0.7f) Leave();
    }

    public override void OnPlayerRespawn(VRCPlayerApi player)
    {
        if (player.isLocal) Leave();
    }

    public override void InputJump(bool value, UdonInputEventArgs args)
    {
        if (value && game != null && _pins) Leave();
    }

    public override void InputMoveHorizontal(float value, UdonInputEventArgs args)
    {
        if (game != null && !_gripping) x = value;
    }

    public override void InputMoveVertical(float value, UdonInputEventArgs args)
    {
        if (game != null && !_gripping) y = value;
    }

    public override void InputUse(bool value, UdonInputEventArgs args)
    {
        // The press that started it is not one of the game's.
        if (game == null || Time.time < _since + 0.25f || value == held) return;
        held = value;
        game.SendCustomEvent(value ? "_Press" : "_Let");
    }

    public override void InputGrab(bool value, UdonInputEventArgs args)
    {
        if (game == null || _stick == Vector3.zero || !Networking.LocalPlayer.IsUserInVR()) return;
        if (!value)
        {
            if (!_gripping || args.handType != _hand) return;
            _gripping = false;
            x = 0f;
            y = 0f;
            return;
        }
        _hand = args.handType;
        if (_gripping || Hand().magnitude > 0.13f) return;
        _gripping = true;
        _Lean();
    }

    /// <summary>The stick goes where the hand does.</summary>
    public void _Lean()
    {
        if (!_gripping || game == null) return;
        Vector3 hand = Hand();
        x = Mathf.Clamp(-hand.x / 0.06f, -1f, 1f);
        y = Mathf.Clamp(-hand.z / 0.06f, -1f, 1f);
        SendCustomEventDelayedFrames(nameof(_Lean), 1);
    }

    private Vector3 Hand()
    {
        VRCPlayerApi.TrackingDataType which = _hand == HandType.LEFT ? VRCPlayerApi.TrackingDataType.LeftHand : VRCPlayerApi.TrackingDataType.RightHand;
        return _at.InverseTransformPoint(Networking.LocalPlayer.GetTrackingData(which).position) - _stick;
    }
}
