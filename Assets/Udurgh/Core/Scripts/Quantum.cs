using UdonSharp;
using UnityEngine;
using VRC.SDKBase;
using VRC.Udon.Common.Interfaces;

/// <summary>
/// A thing that stays put only while somebody sees it, after Quantum in Wirenook World. Everyone who
/// draws it (an eye, a mirror, a camera) tells the owner so, twice a second. When nobody has for
/// <see cref="patience"/> seconds the owner moves it to another of <see cref="places"/>, which may be
/// in another room.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Quantum : UdonSharpBehaviour
{
    public Transform body;
    public Renderer shown;
    public Transform[] places;
    public RoomDirector director;
    public float patience = 45f;

    [UdonSynced] private int _place;
    private int _placed = -1;
    private int _room;
    private float _lastSeen;
    private float _lastTold;
    private float _next;

    private void Start()
    {
        Place();
    }

    private void Update()
    {
        if (Time.time < _next) return;
        _next = Time.time + 0.1f;
        bool near = _room == director.here || _room == director.peek;
        if (shown.enabled != near) shown.enabled = near;
        bool drawn = near && shown.isVisible;
        float now = Time.time;
        bool mine = Networking.IsOwner(gameObject);
        if (drawn)
        {
            if (mine) _lastSeen = now;
            else if (now - _lastTold > 0.5f)
            {
                _lastTold = now;
                SendCustomNetworkEvent(NetworkEventTarget.Owner, nameof(Seen));
            }
        }
        if (!mine || places.Length < 2 || drawn || now - _lastSeen < patience) return;
        _lastSeen = now;
        _place = (_place + Random.Range(1, places.Length)) % places.Length;
        RequestSerialization();
        Place();
    }

    public void Seen()
    {
        _lastSeen = Time.time;
    }

    /// <summary>Whoever has it now does not know who has been looking.</summary>
    public override void OnOwnershipTransferred(VRCPlayerApi player)
    {
        _lastSeen = Time.time;
    }

    public override void OnDeserialization()
    {
        Place();
    }

    private void Place()
    {
        if (places.Length == 0 || _place == _placed) return;
        _placed = _place;
        Transform at = places[Mathf.Clamp(_place, 0, places.Length - 1)];
        body.SetPositionAndRotation(at.position, at.rotation);
        _room = director.Find(at.position);
    }
}
