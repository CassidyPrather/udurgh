using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// Somewhere to sit. It never moves, whatever it is part of: being swung about by something you are not
/// doing yourself makes people ill. A swing or a boat comes to rest while somebody is in it. There is nothing to sync, but
/// a station needs an object that is on the network, which with None it is not.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.NoVariableSync)]
public class Seat : UdonSharpBehaviour
{
    [Tooltip("What it is a seat in, if that moves. Held still for as long as somebody sits.")]
    public Swinger swinger;
    public Idle idle;

    private int _who = -1;

    public override void Interact()
    {
        Networking.LocalPlayer.UseAttachedStation();
    }

    public override void OnStationEntered(VRCPlayerApi player)
    {
        if (!Utilities.IsValid(player)) return;
        if (_who < 0) Hold(1);
        _who = player.playerId;
    }

    public override void OnStationExited(VRCPlayerApi player)
    {
        Rise();
    }

    public override void OnPlayerLeft(VRCPlayerApi player)
    {
        if (Utilities.IsValid(player) && player.playerId == _who) Rise();
    }

    // Nobody here is told who gets up while the room is asleep.
    private void OnDisable()
    {
        Rise();
    }

    // Nor who sat down before it woke.
    private void OnEnable()
    {
        if (swinger != null || idle != null) SendCustomEventDelayedSeconds(nameof(_Anybody), 0.5f);
    }

    public void _Anybody()
    {
        if (_who >= 0 || !gameObject.activeInHierarchy) return;
        VRCPlayerApi[] people = new VRCPlayerApi[VRCPlayerApi.GetPlayerCount()];
        VRCPlayerApi.GetPlayers(people);
        foreach (VRCPlayerApi one in people)
        {
            if (!In(one)) continue;
            _who = one.playerId;
            Hold(1);
            SendCustomEventDelayedSeconds(nameof(_Still), 1f);
            return;
        }
    }

    /// <summary>It may only have been somebody who stood there, and nobody says when they go.</summary>
    public void _Still()
    {
        if (_who < 0) return;
        if (In(VRCPlayerApi.GetPlayerById(_who))) SendCustomEventDelayedSeconds(nameof(_Still), 1f);
        else Rise();
    }

    private bool In(VRCPlayerApi one)
    {
        if (!Utilities.IsValid(one)) return false;
        Vector3 off = one.GetPosition() - transform.position;
        return off.x * off.x + off.z * off.z < 0.2f && Mathf.Abs(off.y) < 1f;
    }

    private void Rise()
    {
        if (_who < 0) return;
        _who = -1;
        Hold(-1);
    }

    private void Hold(int by)
    {
        if (swinger != null) swinger.Hold(by);
        if (idle != null) idle.Hold(by);
    }
}
