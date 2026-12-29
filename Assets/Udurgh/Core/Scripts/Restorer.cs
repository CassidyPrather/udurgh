using UdonSharp;
using UnityEngine;
using VRC.SDK3.UdonNetworkCalling;
using VRC.SDKBase;
using VRC.Udon.Common.Interfaces;

/// <summary>
/// Puts back whatever has been smashed, burnt, frozen or carried off. The one in the commons sees to the whole world, and each room
/// has one of its own by the door. Everybody is told, and each thing is seen to by the machine that has it.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.NoVariableSync)]
public class Restorer : UdonSharpBehaviour
{
    [Tooltip("Everything with a _Restore. WorldTools finds them.")]
    public UdonSharpBehaviour[] things;

    private const int Many = 40;
    private int _at = -1;
    private float _again;

    /// <summary>From the Press.</summary>
    public void _Restore()
    {
        if (Time.time < _again) return;
        _again = Time.time + 3f;
        SendCustomNetworkEvent(NetworkEventTarget.All, nameof(Restore));
    }

    [NetworkCallable(1)]
    public void Restore()
    {
        bool busy = _at >= 0;
        _at = 0;
        if (!busy) _Some();
    }

    public void _Some()
    {
        int end = Mathf.Min(_at + Many, things.Length);
        for (int i = _at; i < end; i++)
            if (things[i] != null) things[i].SendCustomEvent("_Restore");
        _at = end;
        if (_at < things.Length) SendCustomEventDelayedFrames(nameof(_Some), 1);
        else _at = -1;
    }
}
