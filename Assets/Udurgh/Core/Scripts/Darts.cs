using UdonSharp;
using UnityEngine;
using VRC.SDK3.Components;
using VRC.SDKBase;

/// <summary>
/// Darts, down from 301. What counts is worked out from the darts that stand in the board, by DartRules, so nobody has
/// to agree on anything but what was left before. At a desk: click the board and a ring wanders about where you look;
/// each click after that throws a dart at it. With hands: throw one. The rack calls the darts home and passes the turn.
///
/// Its origin is the middle of the board, at the wall. +z is out of it, +x is on the left of whoever faces it.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Darts : UdonSharpBehaviour
{
    public Controls controls;
    public Transform[] darts;
    public VRC_Pickup[] pickups;
    public VRCObjectSync[] syncs;
    [Tooltip("Where each hangs in the rack.")]
    public Transform[] homes;
    [Tooltip("How far out the face of the board is.")]
    public float face = 0.0606f;
    [Tooltip("From the middle of a dart to its point, along its own -y.")]
    public float length = 0.085f;
    public Transform ring;
    [Tooltip("Hundreds, tens and ones for the first player, then for the second. They show 0 and turn about x.")]
    public Transform[] drums;
    [Tooltip("Stands beside the row of whoever throws.")]
    public Transform turn;
    public float rowHeight = 0.1f;
    public AudioSource voice;
    public AudioClip thud;
    public AudioClip click;
    public AudioClip win;

    [UdonSynced] private int _left = DartRules.From;
    [UdonSynced] private int _left2;
    [UdonSynced] private int _second;
    [UdonSynced] private bool _two;

    private VRCPlayerApi _me;
    private int _sum;
    private int _stuck;
    private bool _won;
    private float[] _shows;
    private float _turnAt;
    private bool _turning;
    private bool _aiming;
    private int _flying = -1;
    private float _time;
    private Vector3 _from, _to;
    private float _deaf;

    private void Start()
    {
        _me = Networking.LocalPlayer;
        _shows = new float[drums.Length];
        _turnAt = turn.localPosition.y;
        ring.gameObject.SetActive(false);
        DisableInteractive = !Utilities.IsValid(_me) || _me.IsUserInVR();
        // A turn may take longer than other things are left lying for.
        foreach (Transform dart in darts)
        {
            Relay relay = dart.GetComponent<Relay>();
            if (relay != null) relay.goesHome = 900f;
        }
        SendCustomEventDelayedSeconds(nameof(_Count), 3f);
        Turn();
    }

    // -- at a desk --------------------------------------------------------------------------------

    public override void Interact()
    {
        if (controls.game == this) return;
        controls.Take(this, transform, Vector3.zero, false);
        if (_aiming) return;
        _aiming = true;
        _Aim();
    }

    public void _Quit()
    {
        ring.gameObject.SetActive(false);
    }

    /// <summary>Runs only while the local player has clicked on the board and not gone away.</summary>
    public void _Aim()
    {
        _aiming = controls.game == this;
        if (!_aiming) return;
        SendCustomEventDelayedFrames(nameof(_Aim), 1);
        VRCPlayerApi.TrackingData head = _me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head);
        Vector3 from = transform.InverseTransformPoint(head.position), ray = transform.InverseTransformDirection(head.rotation * Vector3.forward);
        float far = ray.z < -0.05f ? (face - from.z) / ray.z : -1f;
        Vector2 at = new Vector2(from.x + ray.x * far, from.y + ray.y * far);
        bool on = far > 0.8f && at.magnitude < 0.6f;
        if (ring.gameObject.activeSelf != on) ring.gameObject.SetActive(on);
        if (!on) return;
        // A hand is never quite still. Wait for it.
        at += new Vector2(Mathf.Sin(Time.time * 1.9f), Mathf.Sin(Time.time * 2.7f + 1f)) * 0.030f;
        ring.localPosition = new Vector3(at.x, at.y, face + 0.012f);
    }

    public void _Press()
    {
        if (!ring.gameObject.activeSelf || _flying >= 0) return;
        int next = -1;
        for (int i = 0; i < darts.Length; i++)
            if (next < 0 && !pickups[i].IsHeld && Home(i)) next = i;
        if (next < 0)
        {
            _Collect();
            return;
        }
        if (_stuck == 0) _won = false;
        Networking.SetOwner(_me, darts[next].gameObject);
        syncs[next].SetKinematic(true);
        VRCPlayerApi.TrackingData head = _me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head);
        _from = head.position + head.rotation * new Vector3(0.18f, -0.12f, 0.35f);
        _to = transform.TransformPoint(new Vector3(ring.localPosition.x, ring.localPosition.y, face));
        _time = 0f;
        _flying = next;
        _Fly();
    }

    public void _Let()
    {
    }

    private bool Home(int i)
    {
        return (darts[i].position - homes[i].position).sqrMagnitude < 0.0016f;
    }

    public void _Fly()
    {
        _time += Time.deltaTime / 0.34f;
        float k = Mathf.Min(1f, _time);
        Vector3 ahead = _to - _from + Vector3.up * (0.6f - 1.2f * k);
        Quaternion turned = Quaternion.FromToRotation(Vector3.down, ahead);
        Vector3 point = Vector3.Lerp(_from, _to, k) + Vector3.up * (0.6f * k * (1f - k));
        Transform dart = darts[_flying];
        dart.SetPositionAndRotation(point - ahead.normalized * (length - 0.012f * k), turned);
        if (k < 1f)
        {
            SendCustomEventDelayedFrames(nameof(_Fly), 1);
            return;
        }
        _flying = -1;
        SendCustomNetworkEvent(VRC.Udon.Common.Interfaces.NetworkEventTarget.All, nameof(Landed));
    }

    public void Landed()
    {
        voice.PlayOneShot(thud);
        // What others threw takes a moment to arrive.
        SendCustomEventDelayedSeconds(nameof(_Count), 0.2f);
        SendCustomEventDelayedSeconds(nameof(_Count), 1f);
    }

    // -- by hand ----------------------------------------------------------------------------------

    /// <summary>From the Reactor on the board: something thrown has hit it.</summary>
    public void _Touched()
    {
        SendCustomEventDelayedSeconds(nameof(_Count), 0.5f);
        SendCustomEventDelayedSeconds(nameof(_Count), 1.5f);
    }

    // -- the score --------------------------------------------------------------------------------

    /// <summary>Looks at what stands in the board.</summary>
    public void _Count()
    {
        int sum = 0, stuck = 0;
        for (int i = 0; i < darts.Length; i++)
        {
            if (pickups[i].IsHeld || i == _flying) continue;
            Vector3 point = transform.InverseTransformPoint(darts[i].TransformPoint(0f, -length, 0f));
            if (Mathf.Abs(point.z - face) > 0.05f || point.x * point.x + point.y * point.y > 0.17f) continue;
            stuck++;
            sum += DartRules.Score(-point.x, point.y);
        }
        _sum = sum;
        _stuck = stuck;
        bool won = stuck > 0 && Left() == sum;
        if (won && !_won) voice.PlayOneShot(win);
        _won = won;
        Turn();
    }

    private int Left()
    {
        return _second == 1 ? _left2 : _left;
    }

    /// <summary>The rack: that was your turn.</summary>
    public void _Collect()
    {
        // The turn has just passed, and the last one's darts may still stand here. They are paid for.
        if (Time.time < _deaf) return;
        _Count();
        // Three on the floor are a turn as well.
        bool thrown = _stuck > 0;
        for (int i = 0; i < darts.Length; i++)
            if (!pickups[i].IsHeld && i != _flying && !Home(i)) thrown = true;
        if (thrown)
        {
            int left = DartRules.Left(Left(), _sum);
            if (_second == 1) _left2 = left;
            else _left = left;
            if (left == 0) Fresh(_two);
            else if (_two) _second = 1 - _second;
            Tell();
        }
        Gather();
    }

    private void Gather()
    {
        for (int i = 0; i < darts.Length; i++)
        {
            if (pickups[i].IsHeld || i == _flying || Home(i)) continue;
            Networking.SetOwner(_me, darts[i].gameObject);
            syncs[i].SetKinematic(true);
            syncs[i].FlagDiscontinuity();
            darts[i].SetPositionAndRotation(homes[i].position, homes[i].rotation);
        }
        _sum = 0;
        _stuck = 0;
        _won = false;
        voice.PlayOneShot(click);
        SendCustomEventDelayedSeconds(nameof(_Count), 0.5f);
    }

    public void _One()
    {
        Fresh(false);
        Tell();
        Gather();
    }

    public void _Two()
    {
        Fresh(true);
        Tell();
        Gather();
    }

    private void Fresh(bool two)
    {
        _two = two;
        _left = DartRules.From;
        _left2 = two ? DartRules.From : 0;
        _second = 0;
        _sum = 0;
    }

    private void Tell()
    {
        Networking.SetOwner(_me, gameObject);
        RequestSerialization();
        Turn();
    }

    public override void OnDeserialization()
    {
        if (_shows == null) return;
        // The darts go home by themselves, and not in the same moment.
        _deaf = Time.time + 1.5f;
        _sum = 0;
        Turn();
        SendCustomEventDelayedSeconds(nameof(_Count), 1f);
    }

    // -- the drums --------------------------------------------------------------------------------

    private void Turn()
    {
        if (_turning) return;
        _turning = true;
        _Turn();
    }

    /// <summary>Runs only while a drum has a way to go.</summary>
    public void _Turn()
    {
        int now = DartRules.Left(Left(), _sum), a = _second == 0 ? now : _left, b = _second == 1 ? now : _left2;
        _turning = false;
        for (int i = 0; i < _shows.Length; i++)
        {
            int n = i < 3 ? a : b, unit = i % 3;
            int digit = unit == 0 ? n / 100 : unit == 1 ? n / 10 % 10 : n % 10;
            float to = digit * 36f;
            if (Mathf.Abs(Mathf.DeltaAngle(_shows[i], to)) < 0.01f) continue;
            _shows[i] = Mathf.MoveTowardsAngle(_shows[i], to, Time.deltaTime * 220f);
            drums[i].localRotation = Quaternion.Euler(_shows[i], 0f, 0f);
            _turning = true;
        }
        Vector3 at = turn.localPosition;
        float height = _turnAt - _second * rowHeight;
        if (at.y != height)
        {
            at.y = Mathf.MoveTowards(at.y, height, Time.deltaTime * 0.3f);
            turn.localPosition = at;
            _turning = true;
        }
        if (_turning) SendCustomEventDelayedFrames(nameof(_Turn), 1);
    }
}
