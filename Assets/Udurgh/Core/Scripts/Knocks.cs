using UdonSharp;
using UnityEngine;
using VRC.SDK3.UdonNetworkCalling;
using VRC.SDKBase;
using VRC.Udon.Common.Interfaces;

/// <summary>
/// The sound of things landing. Only the machine that has a thing knows when it hits something, so it tells everybody else
/// where and how hard. One of these serves the whole world.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.NoVariableSync)]
public class Knocks : UdonSharpBehaviour
{
    [Tooltip("They take turns, so that a mug and its spoon can both be heard.")]
    public AudioSource[] voices;
    [Tooltip("Three to a kind, in the order of RoomRig.Landing.")]
    public AudioClip[] clips;

    private const int Each = 3;
    private int _turn;
    private float _next;

    /// <summary>hard: metres a second.</summary>
    public void Say(Vector3 at, int kind, float hard)
    {
        // A box of things that is tipped out need not have each of them heard.
        if (Time.time < _next) return;
        _next = Time.time + 0.06f;
        SendCustomNetworkEvent(NetworkEventTarget.All, nameof(Knock), at, kind, hard);
    }

    [NetworkCallable(16)]
    public void Knock(Vector3 at, int kind, float hard)
    {
        int first = kind * Each;
        VRCPlayerApi me = Networking.LocalPlayer;
        if (kind < 0 || first + Each > clips.Length || !Utilities.IsValid(me) || (me.GetPosition() - at).sqrMagnitude > 400f) return;
        AudioSource voice = voices[_turn];
        _turn = (_turn + 1) % voices.Length;
        voice.transform.position = at;
        voice.pitch = Random.Range(0.93f, 1.07f);
        voice.PlayOneShot(clips[first + Random.Range(0, Each)], Mathf.Lerp(0.12f, 1f, Mathf.Clamp01((hard - 0.6f) / 5f)));
    }
}
