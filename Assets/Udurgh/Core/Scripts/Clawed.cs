using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// Cloth that shows it when somebody has had their claws in it. The marks lie on it from the start, hidden; a hand that
/// is drawn over it, or a click, brings out the nearest that is not there yet. Whoever comes later sees them too, until
/// it has been left alone for long enough.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Clawed : UdonSharpBehaviour
{
    public Reactor reactor;
    [Tooltip("No more than 31.")]
    public GameObject[] marks;
    [Tooltip("Where each is, in this object's space.")]
    public Vector3[] places;
    public ParticleSystem threads;
    public AudioSource voice;
    public AudioClip[] clips;
    [Tooltip("Seconds after the last of them until it is mended.")]
    public float mends = 900f;

    [UdonSynced] private int _torn;
    private int _shown;
    private int _last;
    private float _due;
    private float _again;

    // A hand that only rests on it has no claws out.
    private const float Meant = 0.5f;
    private const float Reach = 0.75f;

    private void Start()
    {
        Look(false);
    }

    /// <summary>From the reactor, on the machine of whoever it was.</summary>
    public void _Mine()
    {
        if (reactor.speed > Meant) Tear(Nearest(transform.InverseTransformPoint(reactor.at), Vector3.zero));
    }

    public override void Interact()
    {
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me)) return;
        VRCPlayerApi.TrackingData head = me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head);
        Tear(Nearest(transform.InverseTransformPoint(head.position), transform.InverseTransformDirection(head.rotation * Vector3.forward)));
    }

    /// <summary>The nearest whole place to a point, or to a line of sight if there is one. -1: it is in ribbons there.</summary>
    private int Nearest(Vector3 from, Vector3 along)
    {
        int best = -1;
        float least = Reach;
        for (int i = 0; i < places.Length; i++)
        {
            if ((_torn & (1 << i)) != 0) continue;
            Vector3 off = places[i] - from;
            float far = (off - along * Vector3.Dot(off, along)).magnitude;
            if (far >= least) continue;
            least = far;
            best = i;
        }
        return best;
    }

    private void Tear(int which)
    {
        if (Time.time < _again) return;
        _again = Time.time + 0.25f;
        if (which < 0)
        {
            Scratch(0.6f);
            return;
        }
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        _torn |= 1 << which;
        RequestSerialization();
        Look(true);
        Later();
    }

    private void Later()
    {
        _due = Time.time + mends - 1f;
        SendCustomEventDelayedSeconds(nameof(_Mend), mends);
    }

    public void _Mend()
    {
        if (_torn != 0 && Time.time > _due) _Restore();
    }

    /// <summary>From the Restorer, to everybody; whoever has it does it.</summary>
    public void _Restore()
    {
        if (!Networking.IsOwner(gameObject) || _torn == 0) return;
        _torn = 0;
        RequestSerialization();
        Look(false);
    }

    public override void OnOwnershipTransferred(VRCPlayerApi player)
    {
        if (Utilities.IsValid(player) && player.isLocal && _torn != 0) Later();
    }

    public override void OnDeserialization()
    {
        Look(Time.timeSinceLevelLoad > 3f);
    }

    private void Look(bool heard)
    {
        int fresh = _torn & ~_shown;
        _shown = _torn;
        for (int i = 0; i < marks.Length; i++)
        {
            bool there = (_torn & (1 << i)) != 0;
            if (marks[i] != null && marks[i].activeSelf != there) marks[i].SetActive(there);
            if (!heard || (fresh & (1 << i)) == 0) continue;
            if (threads != null)
            {
                threads.transform.position = transform.TransformPoint(places[i]);
                threads.Emit(5);
            }
            Scratch(1f);
        }
    }

    private void Scratch(float loud)
    {
        if (voice == null || clips == null || clips.Length == 0 || !voice.isActiveAndEnabled) return;
        _last = (_last + 1) % clips.Length;
        voice.pitch = Random.Range(0.92f, 1.12f);
        voice.PlayOneShot(clips[_last], loud);
    }
}
