using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// Keeps a pickup on a chain, and hangs the chain between the two. The pickup's Relay is told how far it may go by nobody else:
/// a hand that pulls harder than that is left holding nothing. Each machine lays the links itself, from where the thing is.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Tether : UdonSharpBehaviour
{
    public Relay relay;
    [Tooltip("Where the chain starts. Its other end is the eye, in the space of the thing.")]
    public Transform anchor;
    public Vector3 eye;
    public float length = 0.6f;
    public Transform[] links;
    [Tooltip("What it is there to break. The Use button does it too, for whoever has no hand to swing.")]
    public Shatter glass;
    public float reach = 0.9f;

    private Transform _thing;
    private Vector3 _was;
    private Quaternion _turn;

    private void Start()
    {
        _thing = relay.transform;
    }

    /// <summary>From the Relay.</summary>
    public void _Use()
    {
        if (glass != null && (glass.transform.position - _thing.position).sqrMagnitude < reach * reach) glass._Smash();
    }

    public override void PostLateUpdate()
    {
        if (_thing.position == _was && _thing.rotation == _turn) return;
        if (Networking.IsOwner(_thing.gameObject)) Hold();
        _was = _thing.position;
        _turn = _thing.rotation;
        Lay(_thing);
    }

    private void Hold()
    {
        Vector3 away = _thing.TransformPoint(eye) - anchor.position;
        float far = away.magnitude;
        if (far <= length) return;
        Vector3 way = away / far;
        bool held = relay.pickup.IsHeld;
        if (held && far > length * 1.6f) relay.pickup.Drop();
        _thing.position -= way * (far - length);
        if (held || relay.body.isKinematic) return;
        // It swings, and less each time.
        Vector3 v = relay.body.velocity;
        float out_ = Vector3.Dot(v, way);
        if (out_ > 0f) v -= way * out_;
        relay.body.velocity = v * 0.985f;
    }

    /// <summary>
    /// A hanging chain is as good as a parabola. How deep it hangs follows from how much of it there is, and the links are laid
    /// from both ends, so that what does not come out even is at the bottom.
    /// </summary>
    public void Lay(Transform thing)
    {
        Vector3 from = anchor.position, away = thing.TransformPoint(eye) - from;
        int n = links.Length;
        float up = away.y, far = away.magnitude;
        Vector3 flat = new Vector3(away.x, 0f, away.z);
        float wide = flat.magnitude;
        Vector3 side = wide > 0.001f ? new Vector3(-flat.z, 0f, flat.x) / wide : anchor.right;
        float deep = 0f;
        if (far < length)
        {
            float low = 0f, high = length;
            for (int i = 0; i < 12; i++)
            {
                deep = (low + high) * 0.5f;
                if (deep < 0.0005f) break;
                float along = (Arc(wide, up + 4f * deep) - Arc(wide, up - 4f * deep)) / (8f * deep);
                if (along > length) high = deep;
                else low = deep;
            }
        }
        float each = Mathf.Max(length, far) / n;
        for (int end = 0; end < 2; end++)
        {
            float t = end, sign = end == 0 ? 1f : -1f;
            int half = end == 0 ? (n + 1) / 2 : n / 2;
            for (int i = 0; i < half; i++)
            {
                // Half a link to its middle, and half a link on.
                t += sign * each * 0.5f / Speed(wide, up, deep, t);
                float slope = up - 4f * deep * (1f - 2f * t);
                Vector3 way = new Vector3(flat.x, slope, flat.z).normalized;
                Vector3 at = from + flat * t + Vector3.up * (up * t - 4f * deep * t * (1f - t));
                int k = end == 0 ? i : n - 1 - i;
                links[k].SetPositionAndRotation(at, Quaternion.LookRotation(k % 2 == 0 ? side : Vector3.Cross(way, side), way));
                t += sign * each * 0.5f / Speed(wide, up, deep, t);
            }
        }
    }

    private float Speed(float wide, float up, float deep, float t)
    {
        float slope = up - 4f * deep * (1f - 2f * t);
        return Mathf.Max(0.02f, Mathf.Sqrt(wide * wide + slope * slope));
    }

    private float Arc(float wide, float slope)
    {
        float all = Mathf.Sqrt(wide * wide + slope * slope);
        if (wide < 0.001f) return 0.5f * slope * all;
        float steep = Mathf.Abs(slope) / wide;
        return 0.5f * (slope * all + Mathf.Sign(slope) * wide * wide * Mathf.Log(steep + Mathf.Sqrt(steep * steep + 1f)));
    }
}
