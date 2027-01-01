using UdonSharp;
using UnityEngine;
using VRC.SDK3.Components;
using VRC.SDKBase;

/// <summary>
/// The claw machine. Steer, then drop. By ClawRules it holds whatever it comes down on the middle of, slips off what it
/// has by an ear, and lets go over the hole; the rabbit comes out at the flap. Whoever plays moves the claw and, while
/// it is held, the rabbit.
///
/// Its origin is the machine's, on the floor. +z is towards whoever plays, so their right is -x.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Claw : UdonSharpBehaviour
{
    public Controls controls;
    [Tooltip("The top of the stick.")]
    public Vector3 stick;
    [Tooltip("Runs along x on the rails.")]
    public Transform bridge;
    [Tooltip("Runs along z on the bridge.")]
    public Transform trolley;
    public Transform head;
    [Tooltip("From the trolley to the head. A metre long.")]
    public Transform rod;
    [Tooltip("Children of the head, that open by turning about their own x.")]
    public Transform[] prongs;
    public float opens = -24f;
    [Tooltip("How far the head goes down.")]
    public float drop = 0.42f;
    [Tooltip("From the head down to the middle of what it holds.")]
    public float under = 0.2f;

    public Transform[] prizes;
    [Tooltip("Where each sits when the room is built, whatever has happened to it since.")]
    public Transform[] homes;
    public VRC_Pickup[] pickups;
    public VRCObjectSync[] syncs;
    [Tooltip("Outside, in front of the flap.")]
    public Transform flap;
    public AudioSource voice;
    public AudioClip runs;
    public AudioClip grips;
    public AudioClip slips;
    public AudioClip wins;

    [Tooltip("Comes for whoever reaches through the glass.")]
    public Collector collector;

    [UdonSynced] private Vector2 _sent;
    [UdonSynced] private int _drops;
    [UdonSynced] private float _holds;
    [UdonSynced] private bool _taken;

    private VRCPlayerApi _me;
    private Vector2 _at;
    private int _seen = -1;
    private bool _mine;
    private float _t = -1f;
    private int _prize = -1;
    private Vector3 _hang;
    private Quaternion _turned;
    private bool _running;
    private float _next;
    private float[] _homeAt;
    private Vector3[] _home;
    private Quaternion[] _homeTurn;
    private float _headAt;
    private int _said;
    private int _stolen = -1;

    private void Start()
    {
        _me = Networking.LocalPlayer;
        _headAt = head.localPosition.y;
        _homeAt = new float[prizes.Length];
        _home = new Vector3[prizes.Length];
        _homeTurn = new Quaternion[prizes.Length];
        for (int i = 0; i < prizes.Length; i++)
        {
            _home[i] = homes[i].position;
            _homeTurn[i] = homes[i].rotation;
        }
        _at = _sent;
        if (_seen < 0) _seen = _drops;
        Show();
    }

    // -- playing ----------------------------------------------------------------------------------

    public override void Interact()
    {
        VRCPlayerApi who = Networking.GetOwner(gameObject);
        // One at a time.
        if (controls.game == this || !Utilities.IsValid(_me)) return;
        if (_taken && Utilities.IsValid(who) && !who.isLocal && (who.GetPosition() - transform.position).sqrMagnitude < 9f) return;
        // Nor while the last one's rabbit is on its way.
        if (_t > -1f && !Networking.IsOwner(gameObject)) return;
        Networking.SetOwner(_me, gameObject);
        _mine = true;
        _taken = true;
        RequestSerialization();
        controls.Take(this, transform, stick, true);
        Run();
    }

    /// <summary>From the Reactor on the button: a finger of the local player's.</summary>
    public void _Mine()
    {
        if (controls.game == this) _Press();
        else Interact();
    }

    public void _Quit()
    {
        if (!_mine) return;
        _sent = _at;
        _taken = false;
        RequestSerialization();
    }

    public void _Let()
    {
    }

    public void _Press()
    {
        if (_t > -1f) return;
        _prize = -1;
        _hang = Vector3.zero;
        float best = 0.3f;
        bool any = false;
        for (int i = 0; i < prizes.Length; i++)
        {
            if (pickups[i].IsHeld) continue;
            Vector3 p = transform.InverseTransformPoint(prizes[i].position);
            if (!Inside(p) || p.y > 1.3f) continue;
            any = true;
            float off = new Vector2(p.x - _at.x, p.z - _at.y).magnitude;
            if (off >= best) continue;
            best = off;
            _prize = i;
        }
        if (!any)
        {
            Refill();
            return;
        }
        _holds = _prize < 0 ? 0f : ClawRules.Holds(best);
        if (_holds == 0f) _prize = -1;
        _sent = _at;
        _drops++;
        _seen = _drops;
        RequestSerialization();
        Begin(0f);
    }

    /// <summary>From the prizes' Relays: the local player has picked one up. It ought to have come out at the flap.</summary>
    public void _Taken()
    {
        // From here on its Relay sees to it.
        for (int i = 0; i < prizes.Length; i++)
            if (Mine(i)) _homeAt[i] = 0f;
        for (int i = 0; i < prizes.Length; i++)
        {
            if (!Mine(i) || !Inside(transform.InverseTransformPoint(prizes[i].position))) continue;
            _stolen = i;
            if (_prize == i) _prize = -1;
            if (collector != null) collector._Wake();
            return;
        }
    }

    /// <summary>Whether what the local player stole is still out of the machine.</summary>
    public bool Missing()
    {
        if (_stolen < 0) return false;
        if (!pickups[_stolen].IsHeld && Inside(transform.InverseTransformPoint(prizes[_stolen].position))) _stolen = -1;
        return _stolen >= 0;
    }

    /// <summary>Out of the local player's hands and back in. What they gave to somebody else is somebody else's.</summary>
    public void Confiscate()
    {
        if (_stolen < 0) return;
        if (Mine(_stolen)) pickups[_stolen].Drop();
        // Being dropped wakes it; it can be put back once that is over.
        SendCustomEventDelayedSeconds(nameof(_Back), 0.3f);
    }

    public void _Back()
    {
        if (_stolen >= 0 && !pickups[_stolen].IsHeld) Return(_stolen);
        _stolen = -1;
    }

    private bool Mine(int i)
    {
        VRCPlayerApi who = pickups[i].currentPlayer;
        return pickups[i].IsHeld && Utilities.IsValid(who) && who.isLocal;
    }

    private bool Inside(Vector3 p)
    {
        return Mathf.Abs(p.x) < 0.52f && Mathf.Abs(p.z) < 0.43f && p.y > 0.75f && p.y < 1.95f;
    }

    private void Begin(float t)
    {
        _t = t;
        _said = 0;
        voice.PlayOneShot(runs);
        Run();
    }

    private void Refill()
    {
        for (int i = 0; i < prizes.Length; i++)
            if (!pickups[i].IsHeld) Return(i);
        voice.PlayOneShot(wins, 0.5f);
    }

    private void Return(int i)
    {
        _homeAt[i] = 0f;
        Networking.SetOwner(_me, prizes[i].gameObject);
        syncs[i].SetKinematic(true);
        syncs[i].FlagDiscontinuity();
        prizes[i].SetPositionAndRotation(_home[i], _homeTurn[i]);
    }

    /// <summary>Somebody else pressed at the same moment, and it is theirs.</summary>
    public override void OnOwnershipTransferred(VRCPlayerApi player)
    {
        if (!Utilities.IsValid(player) || player.isLocal) return;
        Lose();
    }

    private void Lose()
    {
        if (!_mine) return;
        _mine = false;
        if (_prize >= 0 && _hang != Vector3.zero && Networking.IsOwner(prizes[_prize].gameObject)) syncs[_prize].SetKinematic(false);
        _hang = Vector3.zero;
        _prize = -1;
        if (controls.game == this) controls.Leave();
    }

    public override void OnPlayerLeft(VRCPlayerApi player)
    {
        // What was theirs has gone to somebody else by then.
        SendCustomEventDelayedSeconds(nameof(_Gone), 1.5f);
    }

    /// <summary>Whoever left may have been playing, with a rabbit in the claw.</summary>
    public void _Gone()
    {
        if (_homeAt == null || !Utilities.IsValid(_me)) return;
        if (_taken && controls.game != this && Networking.IsOwner(gameObject))
        {
            _taken = false;
            RequestSerialization();
        }
        for (int i = 0; i < prizes.Length; i++)
        {
            if (_mine && i == _prize || pickups[i].IsHeld || !Networking.IsOwner(prizes[i].gameObject)) continue;
            Vector3 p = transform.InverseTransformPoint(prizes[i].position);
            bool hangs = prizes[i].GetComponent<Rigidbody>().isKinematic && (prizes[i].position - _home[i]).sqrMagnitude > 0.0004f;
            if (hangs && Mathf.Abs(p.x) < 0.52f && Mathf.Abs(p.z) < 0.43f && p.y > 0f && p.y < 1.95f) Return(i);
        }
    }

    public override void OnDeserialization()
    {
        if (_homeAt == null) return;
        if (!Networking.IsOwner(gameObject)) Lose();
        _mine = false;
        bool near = Utilities.IsValid(_me) && (_me.GetPosition() - transform.position).sqrMagnitude < 225f;
        if (_seen >= 0 && _seen != _drops && near)
        {
            _prize = -1;
            // The rabbit comes over the network a little later than this does.
            Begin(-0.25f);
        }
        _seen = _drops;
        if (near) Run();
        else
        {
            _at = _sent;
            Show();
        }
    }

    // -- moving -----------------------------------------------------------------------------------

    private void Run()
    {
        if (_running) return;
        _running = true;
        _Run();
    }

    /// <summary>Runs only while somebody plays, or the claw is on its way.</summary>
    public void _Run()
    {
        bool playing = controls.game == this;
        if (_t > -1f)
        {
            _t += Time.deltaTime;
            Sound();
            if (_mine && _prize >= 0) Carry();
            if (_t >= ClawRules.Done)
            {
                _t = -1f;
                _at = new Vector2(ClawRules.HoleX, ClawRules.HoleZ);
                _sent = _at;
            }
        }
        else if (playing)
        {
            Vector2 way = new Vector2(-controls.x, -controls.y);
            if (way.sqrMagnitude > 0.04f)
            {
                _at += Vector2.ClampMagnitude(way, 1f) * 0.30f * Time.deltaTime;
                _at = new Vector2(Mathf.Clamp(_at.x, -ClawRules.WideX, ClawRules.WideX), Mathf.Clamp(_at.y, -ClawRules.WideZ, ClawRules.WideZ));
                if (Time.time > _next && VRCPlayerApi.GetPlayerCount() > 1 && !Networking.IsClogged)
                {
                    _next = Time.time + 0.25f;
                    _sent = _at;
                    RequestSerialization();
                }
            }
        }
        else if (!_mine) _at = Vector2.MoveTowards(_at, _sent, Time.deltaTime * 0.45f);
        Show();
        _running = playing || _t > -1f || !_mine && _at != _sent;
        if (_running) SendCustomEventDelayedFrames(nameof(_Run), 1);
    }

    private void Sound()
    {
        if (_said == 0 && _t > 1.8f)
        {
            _said = 1;
            voice.PlayOneShot(_holds > 0f ? grips : slips, 0.6f);
        }
        else if (_said == 1 && _holds > 0f && _t > _holds)
        {
            _said = 2;
            voice.PlayOneShot(_holds > ClawRules.There ? wins : slips);
        }
    }

    private void Show()
    {
        float t = _t, over = t > 0f ? ClawRules.Across(t) : 0f, down = t > 0f ? ClawRules.Down(t) : 0f;
        float x = Mathf.Lerp(_at.x, ClawRules.HoleX, over), z = Mathf.Lerp(_at.y, ClawRules.HoleZ, over);
        Vector3 p = bridge.localPosition;
        p.x = x;
        bridge.localPosition = p;
        p = trolley.localPosition;
        p.x = x;
        p.z = z;
        trolley.localPosition = p;
        head.localPosition = new Vector3(x, _headAt - drop * down, z);
        rod.localPosition = p;
        rod.localScale = new Vector3(1f, p.y - _headAt + drop * down, 1f);
        float open = ClawRules.Open(t > 0f ? t : -1f) * opens;
        foreach (Transform one in prongs) one.localRotation = Quaternion.Euler(open, one.localEulerAngles.y, 0f);
    }

    // Only for whoever plays.
    private void Carry()
    {
        Transform prize = prizes[_prize];
        if (pickups[_prize].IsHeld)
        {
            _prize = -1;
            return;
        }
        if (_t < ClawRules.Shut) return;
        if (_hang == Vector3.zero)
        {
            Networking.SetOwner(_me, prize.gameObject);
            syncs[_prize].SetKinematic(true);
            _hang = head.InverseTransformPoint(prize.position);
            _turned = Quaternion.Inverse(head.rotation) * prize.rotation;
        }
        if (_t < _holds)
        {
            prize.SetPositionAndRotation(head.TransformPoint(_hang), head.rotation * _turned);
            return;
        }
        bool won = _holds > ClawRules.There;
        if (won && _t < _holds + 0.45f)
        {
            // Down the hole.
            prize.position += Vector3.down * Time.deltaTime * (0.3f + (_t - _holds) * 3f);
            return;
        }
        if (won)
        {
            syncs[_prize].FlagDiscontinuity();
            prize.SetPositionAndRotation(flap.position, flap.rotation);
            _homeAt[_prize] = Time.time + 119f;
            SendCustomEventDelayedSeconds(nameof(_Homes), 120f);
        }
        syncs[_prize].SetKinematic(false);
        if (won) prize.GetComponent<Rigidbody>().velocity = flap.forward * 0.7f;
        _hang = Vector3.zero;
        _prize = -1;
    }

    /// <summary>A rabbit that nobody has picked up goes back in. One that somebody has is its Relay's business.</summary>
    public void _Homes()
    {
        for (int i = 0; i < prizes.Length; i++)
        {
            if (_homeAt[i] == 0f || Time.time < _homeAt[i]) continue;
            _homeAt[i] = 0f;
            if (!pickups[i].IsHeld && Networking.IsOwner(prizes[i].gameObject)) Return(i);
        }
    }
}
