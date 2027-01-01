using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// What comes for people who put a hand through the glass of the claw machine. It moves only while its prey is not
/// looking, a little faster all the time, and glass and walls are to it what they were to them. Everybody sees it;
/// it wants one person. It goes away if the rabbit goes back in the machine. If it gets there first it takes the
/// rabbit back itself, and stands its prey in front of the machine to think about it.
/// Whoever is hunted owns it and moves it.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Collector : UdonSharpBehaviour
{
    public RoomDirector director;
    public Claw claw;
    [Tooltip("Stands on its feet, facing +z.")]
    public Transform body;
    public GameObject shown;
    [Tooltip("Where it leaves people.")]
    public Transform bench;
    public AudioSource motor;
    public AudioSource voice;
    public AudioClip wakes;
    public AudioClip takes;
    public AudioClip leaves;
    [Tooltip("Seconds before it is there at all, and before it follows into another room.")]
    public float patience = 5f;
    public float slowest = 1.1f;
    public float fastest = 3.7f;
    [Tooltip("What it gains in a second of walking.")]
    public float gains = 0.045f;
    public float arm = 0.95f;
    public LayerMask walls = 1 | 1 << 11;

    [UdonSynced] private int _prey = -1;
    [UdonSynced] private Vector3 _sent;
    [UdonSynced] private bool _here;

    private int _seen = -1;
    private bool _hunting;
    private bool _following;
    private float _pace;
    private float _next;
    private float _comes;
    private float _volume;
    private Vector3 _was;

    private void Start()
    {
        _volume = motor.volume;
        motor.volume = 0f;
        shown.SetActive(false);
        Look();
    }

    /// <summary>From the Claw, on the machine of whoever did it.</summary>
    public void _Wake()
    {
        if (_prey >= 0 && Utilities.IsValid(VRCPlayerApi.GetPlayerById(_prey))) return;
        VRCPlayerApi me = Networking.LocalPlayer;
        Networking.SetOwner(me, gameObject);
        _prey = me.playerId;
        _here = false;
        _pace = slowest;
        _comes = Time.time + patience;
        RequestSerialization();
        voice.transform.position = claw.transform.position + Vector3.up * 1.4f;
        voice.PlayOneShot(wakes);
        Look();
        if (_hunting) return;
        _hunting = true;
        _Hunt();
    }

    // -- for whoever is hunted --------------------------------------------------------------------

    public void _Hunt()
    {
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me) || _prey != me.playerId)
        {
            _hunting = false;
            return;
        }
        SendCustomEventDelayedFrames(nameof(_Hunt), 1);
        if (!claw.Missing())
        {
            End(false);
            return;
        }
        Vector3 feet = me.GetPosition();
        VRCPlayerApi.TrackingData head = me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head);
        Vector3 gaze = head.rotation * Vector3.forward;
        if (!_here || (body.position - feet).sqrMagnitude > 900f)
        {
            // Out of their sight, then back into their lives.
            if (_here)
            {
                _here = false;
                _comes = Time.time + patience;
                RequestSerialization();
                Look();
            }
            if (Time.time < _comes) return;
            gaze.y = 0f;
            body.position = feet - gaze.normalized * 8f;
            _sent = body.position;
            _here = true;
            RequestSerialization();
            Look();
            return;
        }

        Vector3 chest = body.position + Vector3.up * 1.2f;
        bool watched = Vector3.Angle(gaze, chest - head.position) < 58f
            && !Physics.Linecast(head.position, chest, walls, QueryTriggerInteraction.Ignore);
        if (!watched)
        {
            _pace = Mathf.Min(fastest, _pace + gains * Time.deltaTime);
            body.position = Vector3.MoveTowards(body.position, feet, _pace * Time.deltaTime);
            Face(feet);
        }
        Hum(!watched);
        if (Time.time >= _next && body.position != _sent && !Networking.IsClogged)
        {
            _next = Time.time + 0.2f;
            _sent = body.position;
            RequestSerialization();
        }
        Vector3 off = body.position - feet;
        off.y = 0f;
        if (off.magnitude < arm) End(true);
    }

    private void End(bool caught)
    {
        _prey = -1;
        _here = false;
        _hunting = false;
        RequestSerialization();
        SendCustomNetworkEvent(VRC.Udon.Common.Interfaces.NetworkEventTarget.All, caught ? nameof(Took) : nameof(Left));
        Look();
        claw.Confiscate();
        if (caught) director.Send(director.Find(bench.position), bench.position, bench.rotation);
    }

    public void Took()
    {
        voice.transform.position = body.position + Vector3.up;
        voice.PlayOneShot(takes);
    }

    public void Left()
    {
        voice.transform.position = body.position + Vector3.up;
        voice.PlayOneShot(leaves);
    }

    // -- for everybody --------------------------------------------------------------------------

    public override void OnDeserialization()
    {
        Look();
    }

    public override void OnPlayerLeft(VRCPlayerApi player)
    {
        // Whose it is then is only settled a little later.
        if (_prey >= 0) SendCustomEventDelayedSeconds(nameof(_Gone), 1.5f);
    }

    public void _Gone()
    {
        if (_prey < 0 || !Networking.IsOwner(gameObject) || Utilities.IsValid(VRCPlayerApi.GetPlayerById(_prey))) return;
        _prey = -1;
        _here = false;
        RequestSerialization();
        Look();
    }

    private void Look()
    {
        bool out_ = _prey >= 0 && _here;
        if (out_ && !shown.activeSelf) body.position = _sent;
        if (shown.activeSelf != out_)
        {
            motor.volume = 0f;
            shown.SetActive(out_);
        }
        if (!out_ || Networking.IsOwner(gameObject) || _following) return;
        _following = true;
        _Follow();
    }

    /// <summary>Runs only while it is about, for those it is not after.</summary>
    public void _Follow()
    {
        if (!shown.activeSelf || Networking.IsOwner(gameObject))
        {
            _following = false;
            return;
        }
        SendCustomEventDelayedFrames(nameof(_Follow), 1);
        _was = body.position;
        if ((_sent - _was).sqrMagnitude > 25f) body.position = _sent;
        else body.position = Vector3.MoveTowards(_was, _sent, fastest * 1.2f * Time.deltaTime);
        VRCPlayerApi prey = VRCPlayerApi.GetPlayerById(_prey);
        bool moves = (body.position - _was).sqrMagnitude > 0f;
        if (moves && Utilities.IsValid(prey)) Face(prey.GetPosition());
        Hum(moves);
    }

    private void Face(Vector3 at)
    {
        Vector3 to = at - body.position;
        to.y = 0f;
        if (to.sqrMagnitude > 0.01f) body.rotation = Quaternion.LookRotation(to);
    }

    private void Hum(bool on)
    {
        motor.volume = Mathf.MoveTowards(motor.volume, on ? _volume : 0f, Time.deltaTime * (on ? 1.5f : 8f));
    }
}
