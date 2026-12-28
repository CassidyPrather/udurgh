using UdonSharp;
using UnityEngine;
using VRC.SDK3.UdonNetworkCalling;
using VRC.SDKBase;

/// <summary>
/// Lets off pins, point first. One shot is a place and a way, told to everybody; each machine flies its own pin from
/// there and stands it in whatever it meets. A pin says what it is (Projectile, Weapon, Damage, DamageSharp) for as long
/// as it flies, and is harmless after that.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.NoVariableSync)]
public class Launcher : UdonSharpBehaviour
{
    [Tooltip("The end of it. Shoots along its z.")]
    public Transform muzzle;
    [Tooltip("The one that lies ready. Gone for a moment after each shot.")]
    public GameObject ready;
    [Tooltip("Points along their z, with the pivot at the point.")]
    public Transform[] pins;
    [Tooltip("What each says it is. On only in the air.")]
    public GameObject[] points;
    [Tooltip("On whichever pin has just hit something.")]
    public AudioSource tick;
    public AudioClip[] ticks;
    public AudioSource voice;
    public AudioClip twang;
    public float speed = 15f;
    public float falls = 3.5f;
    public float rests = 0.55f;
    public float stands = 25f;
    public float deep = 0.05f;
    public LayerMask stops = 1 | 1 << 11 | 1 << 17;

    [Tooltip("The galleries' glass, which has too many panes for each to listen.")]
    public Panes panes;

    private Vector3[] _going;
    private bool[] _mine;
    private float[] _till;
    private int _next;
    private float _ready;
    private bool _air;

    private void Start()
    {
        _going = new Vector3[pins.Length];
        _till = new float[pins.Length];
        _mine = new bool[pins.Length];
        for (int i = 0; i < pins.Length; i++) pins[i].gameObject.SetActive(false);
    }

    /// <summary>From the Relay on the pickup.</summary>
    public void _Use()
    {
        if (Time.time < _ready) return;
        _ready = Time.time + rests;
        SendCustomNetworkEvent(VRC.Udon.Common.Interfaces.NetworkEventTarget.All, nameof(Shot), muzzle.position, muzzle.forward);
    }

    [NetworkCallable(4)]
    public void Shot(Vector3 from, Vector3 way)
    {
        if (_going == null || way == Vector3.zero) return;
        int i = _next;
        _next = (_next + 1) % pins.Length;
        pins[i].SetPositionAndRotation(from, Quaternion.LookRotation(way));
        pins[i].gameObject.SetActive(true);
        points[i].SetActive(true);
        _going[i] = way.normalized * speed;
        _mine[i] = Utilities.IsValid(NetworkCalling.CallingPlayer) && NetworkCalling.CallingPlayer.isLocal;
        _till[i] = Time.time + 2.5f;
        voice.pitch = Random.Range(0.94f, 1.06f);
        voice.PlayOneShot(twang);
        ready.SetActive(false);
        SendCustomEventDelayedSeconds(nameof(_Load), rests * 0.8f);
        if (_air) return;
        _air = true;
        _Fly();
    }

    public void _Load()
    {
        ready.SetActive(true);
    }

    /// <summary>Runs only while a pin is in the air.</summary>
    public void _Fly()
    {
        _air = false;
        for (int i = 0; i < pins.Length; i++)
        {
            Vector3 v = _going[i];
            if (v == Vector3.zero) continue;
            if (Time.time > _till[i])
            {
                _going[i] = Vector3.zero;
                pins[i].gameObject.SetActive(false);
                continue;
            }
            Vector3 at = pins[i].position;
            v += Vector3.down * falls * Time.deltaTime;
            RaycastHit hit;
            if (Physics.Raycast(at - v.normalized * 0.05f, v, out hit, v.magnitude * Time.deltaTime + 0.05f, stops, QueryTriggerInteraction.Ignore))
            {
                // Everybody's pin hits. The one that counts is on the machine of whoever let it off.
                if (_mine[i] && panes != null) panes.Hit(hit.point, false);
                pins[i].position = hit.point + v.normalized * deep;
                _going[i] = Vector3.zero;
                _till[i] = Time.time + stands;
                SendCustomEventDelayedSeconds(nameof(_Tidy), stands + 0.1f);
                points[i].SetActive(false);
                tick.transform.position = hit.point;
                tick.PlayOneShot(ticks[Random.Range(0, ticks.Length)]);
                continue;
            }
            pins[i].SetPositionAndRotation(at + v * Time.deltaTime, Quaternion.LookRotation(v));
            _going[i] = v;
            _air = true;
        }
        if (_air) SendCustomEventDelayedFrames(nameof(_Fly), 1);
    }

    /// <summary>Puts away what has stood long enough.</summary>
    public void _Tidy()
    {
        for (int i = 0; i < pins.Length; i++)
            if (_going[i] == Vector3.zero && Time.time > _till[i]) pins[i].gameObject.SetActive(false);
    }
}
