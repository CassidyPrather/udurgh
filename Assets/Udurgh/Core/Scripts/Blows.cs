using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// Whether the local player means it. Glass that is cracked already goes at a blow or a shove, and not because somebody brushed
/// past it, turned round, or had a hand up as they walked. So a hand is measured where it is in the room that its owner
/// really stands in, which walking and turning in the world do not touch, and only what goes into the glass counts. The other way is to run at it.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Blows : UdonSharpBehaviour
{
    [Tooltip("Metres a second into the glass, kept up for as long as a blow takes.")]
    public float hand = 2.3f;
    [Tooltip("Metres a second into it for a whole body. Walking is 2, running 4.")]
    public float body = 2.9f;
    [Tooltip("How much of its way has to be into the glass, not along it.")]
    public float straight = 0.65f;

    // The last third of a second.
    private const int Many = 32;
    private const float Every = 0.0105f;
    private float[] _when;
    private Vector3[] _left;
    private Vector3[] _right;
    private Vector3[] _going;
    private int _next;
    private bool _hands;

    private void Start()
    {
        Wake();
    }

    private void Wake()
    {
        if (_when != null) return;
        _left = new Vector3[Many];
        _right = new Vector3[Many];
        _going = new Vector3[Many];
        _when = new float[Many];
        for (int i = 0; i < Many; i++) _when[i] = -10f;
    }

    // It has to know what came before the blow, so it cannot wait for one.
    private void Update()
    {
        int last = (_next + Many - 1) % Many;
        if (_when == null || Time.time - _when[last] < Every) return;
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me)) return;
        _when[_next] = Time.time;
        _going[_next] = me.GetVelocity();
        _hands = me.IsUserInVR();
        if (_hands)
        {
            VRCPlayerApi.TrackingData ground = me.GetTrackingData(VRCPlayerApi.TrackingDataType.Origin);
            Quaternion back = Quaternion.Inverse(ground.rotation);
            _left[_next] = back * (me.GetTrackingData(VRCPlayerApi.TrackingDataType.LeftHand).position - ground.position);
            _right[_next] = back * (me.GetTrackingData(VRCPlayerApi.TrackingDataType.RightHand).position - ground.position);
        }
        _next = (_next + 1) % Many;
    }

    /// <summary>
    /// Whether that was on purpose. at: where it was touched. through: the way through it, either way round, or zero for a thing
    /// that has no front, where any way will do.
    /// </summary>
    public bool Meant(Vector3 at, Vector3 through)
    {
        Wake();
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me)) return false;
        Vector3 from = at - me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head).position;
        Vector3 way = through == Vector3.zero ? from.normalized : through.normalized;
        if (Vector3.Dot(way, from) < 0f) way = -way;

        Vector3 off = at - me.GetPosition();
        off.y = 0f;
        if (off.sqrMagnitude < 1.4f)
            for (int i = 0; i < Many; i++)
                // It has stopped them by now, so it is what they were doing a moment ago.
                if (Time.time - _when[i] < 0.3f && Vector3.Dot(_going[i], way) > body) return true;
        if (!_hands) return false;

        VRCPlayerApi.TrackingData ground = me.GetTrackingData(VRCPlayerApi.TrackingDataType.Origin);
        Quaternion back = Quaternion.Inverse(ground.rotation);
        Vector3 there = back * (at - ground.position), into = through == Vector3.zero ? Vector3.zero : back * way;
        int now = (_next + Many - 1) % Many;
        float left = (_left[now] - there).sqrMagnitude, right = (_right[now] - there).sqrMagnitude;
        // An elbow counts as well, but not somebody else's fist.
        if (Mathf.Min(left, right) > 0.36f) return false;
        return Struck(left < right ? _left : _right, into);
    }

    /// <summary>
    /// Whether this hand went far enough, fast enough, for a while. A hand that was lost and found again leaps from one place
    /// to another in a single step; one that hits something is on its way in between too.
    /// </summary>
    private bool Struck(Vector3[] hands, Vector3 into)
    {
        for (int a = 0; a < Many; a++)
        {
            int last = (_next + Many - 1 - a) % Many;
            if (Time.time - _when[last] > 0.2f) return false;
            for (int b = a + 2; b < Many; b++)
            {
                int first = (_next + Many - 1 - b) % Many;
                float took = _when[last] - _when[first];
                if (took < 0.065f) continue;
                if (took > 0.13f) break;
                Vector3 went = hands[last] - hands[first];
                float far = went.magnitude;
                Vector3 way = into == Vector3.zero ? went / Mathf.Max(far, 0.0001f) : into;
                float deep = Vector3.Dot(went, way);
                if (deep < hand * took || deep < far * straight) continue;
                int half = (_next + Many - 1 - (a + b) / 2) % Many;
                float part = Vector3.Dot(hands[half] - hands[first], way) / deep;
                if (part > 0.15f && part < 0.85f) return true;
            }
        }
        return false;
    }
}
