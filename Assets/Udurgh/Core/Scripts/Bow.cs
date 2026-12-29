using UdonSharp;
using UnityEngine;
using VRC.SDK3.UdonNetworkCalling;
using VRC.SDKBase;
using VRC.Udon.Common.Interfaces;
using VRCLightVolumes;

/// <summary>
/// A bow that shoots light. Hold Use to draw it and let go to loose; let go too soon and it only twinkles. A shot is a place, a way and how far it was
/// drawn, told to everybody, and each machine sends its own beam from there. It goes through glass, which does not survive it,
/// and stops at the first thing that is solid, as hard as something blunt. Now and then it leaves a small fire there.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.NoVariableSync)]
public class Bow : UdonSharpBehaviour
{
    [Tooltip("Where the light starts. Shoots along its z.")]
    public Transform muzzle;
    [Tooltip("The arrow, there only while it is drawn. It goes back along z with the string.")]
    public Transform arrow;
    public LineRenderer cord;
    [Tooltip("The middle of the string when nobody pulls it.")]
    public Vector3 rest;
    public float pull = 0.36f;
    [Tooltip("Seconds until it is drawn all the way.")]
    public float draws = 0.9f;
    public float rests = 0.35f;

    [Header("The beam")]
    [Tooltip("The shader makes its shape. It is not under the bow, which goes on moving.")]
    public Renderer ray;
    [Tooltip("What it says it is. Its y points along the beam, and it is this long.")]
    public Transform head;
    public float longish = 1.6f;
    public float speed = 70f;
    public float reach = 45f;
    public LayerMask stops = 1 | 1 << 11 | 1 << 17;
    public ParticleSystem stars;
    public ParticleSystem petals;
    public PointLightVolumeInstance glow;
    [Tooltip("Fire, for as long as it takes to catch.")]
    public GameObject ember;
    [Tooltip("How often a full shot leaves one.")]
    public float fires = 0.3f;

    [Header("Sounds")]
    public AudioSource voice;
    public AudioSource there;
    public AudioClip drawn;
    public AudioClip loosed;
    public AudioClip fizzle;
    public AudioClip lands;

    [Tooltip("The galleries' glass, which has too many panes for each to listen.")]
    public Panes panes;

    private const float Lasts = 0.75f;
    private const int Things = 1 << 13;
    private bool _drawing;
    private bool _busy;
    private bool _held;
    private float _since;
    private float _ready;
    private Vector3 _from;
    private Vector3 _way;
    private float _gone;
    private float _shot = -10f;
    private float _cools;
    private int _by = -1;
    private float _power;
    private bool _flies;
    private bool _mine;
    private bool _hot;
    private int _through;
    private int _frames;
    private float _bright;
    private MaterialPropertyBlock _block;
    private int _shape;

    private void Start()
    {
        Wake();
    }

    private void Wake()
    {
        if (_block != null) return;
        _block = new MaterialPropertyBlock();
        _shape = VRCShader.PropertyToID("_Shape");
        _bright = glow.Intensity;
        glow.Intensity = 0f;
        ray.enabled = false;
        head.gameObject.SetActive(false);
        ember.SetActive(false);
        arrow.gameObject.SetActive(false);
        Cord(0f);
    }

    /// <summary>From the Relay on the pickup.</summary>
    public void _Use()
    {
        if (_held || Time.time < _ready) return;
        _held = true;
        _since = Time.time;
        SendCustomNetworkEvent(NetworkEventTarget.All, nameof(Draw));
    }

    /// <summary>From the Relay: let go of the string, or of the whole bow.</summary>
    public void _Loose()
    {
        if (!_held) return;
        _held = false;
        _ready = Time.time + rests;
        float power = Mathf.Clamp01((Time.time - _since) / draws);
        if (power < 0.35f)
        {
            SendCustomNetworkEvent(NetworkEventTarget.All, nameof(Ease));
            return;
        }
        SendCustomNetworkEvent(NetworkEventTarget.All, nameof(Shot), muzzle.position, muzzle.forward, power, Random.value < fires * power);
        VRCPlayerApi me = Networking.LocalPlayer;
        if (Utilities.IsValid(me) && me.IsUserInVR())
        {
            me.PlayHapticEventInHand(VRC_Pickup.PickupHand.Left, 0.12f, 0.8f, 90f);
            me.PlayHapticEventInHand(VRC_Pickup.PickupHand.Right, 0.12f, 0.8f, 90f);
        }
    }

    [NetworkCallable(6)]
    public void Draw()
    {
        Wake();
        VRCPlayerApi by = NetworkCalling.CallingPlayer;
        _by = Utilities.IsValid(by) ? by.playerId : -1;
        _drawing = true;
        _since = Time.time;
        arrow.gameObject.SetActive(true);
        voice.clip = drawn;
        voice.Play();
        Run();
    }

    [NetworkCallable(6)]
    public void Ease()
    {
        Wake();
        Slack();
        voice.PlayOneShot(fizzle, 0.5f);
        stars.transform.position = muzzle.position;
        stars.Emit(5);
    }

    private void Slack()
    {
        _drawing = false;
        voice.Stop();
        arrow.gameObject.SetActive(false);
        Cord(0f);
    }

    [NetworkCallable(6)]
    public void Shot(Vector3 from, Vector3 way, float power, bool hot)
    {
        Wake();
        Slack();
        if (way == Vector3.zero) return;
        VRCPlayerApi by = NetworkCalling.CallingPlayer;
        _mine = Utilities.IsValid(by) && by.isLocal;
        _from = from;
        _way = way.normalized;
        _power = Mathf.Clamp01(power);
        _hot = hot;
        _gone = 0f;
        _through = 0;
        _frames = 0;
        _shot = Time.time;
        _flies = true;
        ray.transform.SetPositionAndRotation(from, Quaternion.LookRotation(_way));
        ray.enabled = true;
        voice.PlayOneShot(loosed);
        // It has to be seen to arrive, or it was always there and has hit nothing.
        head.SetPositionAndRotation(from + Vector3.down * 25f, Quaternion.FromToRotation(Vector3.up, _way));
        head.gameObject.SetActive(true);
        glow.transform.position = from;
        Run();
    }

    private void Run()
    {
        if (_busy) return;
        _busy = true;
        _Step();
    }

    /// <summary>Runs only while it is drawn or something is in the air.</summary>
    public void _Step()
    {
        _busy = false;
        if (_drawing)
        {
            float t = Mathf.Clamp01((Time.time - _since) / draws);
            Cord(1f - (1f - t) * (1f - t));
            _busy = true;
            // Nobody holds it for as long as this.
            if (Time.time - _since > 60f) Slack();
        }
        float age = Time.time - _shot;
        if (age < Lasts + 0.1f)
        {
            _busy = true;
            if (_flies) Fly();
            else if (head.gameObject.activeSelf && ++_frames > 3) head.gameObject.SetActive(false);
            _block.SetVector(_shape, new Vector4(age, _gone, 0.55f + 0.65f * _power, Lasts));
            ray.SetPropertyBlock(_block);
            glow.Intensity = _bright * _power * Mathf.Clamp01(1f - age / Lasts);
        }
        else if (ray.enabled)
        {
            ray.enabled = false;
            head.gameObject.SetActive(false);
            glow.Intensity = 0f;
        }
        if (_busy) SendCustomEventDelayedFrames(nameof(_Step), 1);
    }

    private void Fly()
    {
        float left = Mathf.Min(speed * Mathf.Min(Time.deltaTime, 0.05f), reach - _gone);
        bool stopped = false;
        for (int i = 0; i < 8 && left > 0f; i++)
        {
            RaycastHit hit;
            if (!Physics.Raycast(_from + _way * _gone, _way, out hit, left, stops, QueryTriggerInteraction.Ignore))
            {
                _gone += left;
                break;
            }
            if (hit.collider != null && _through < 8 && Glass(hit.collider.name))
            {
                _through++;
                if (_mine && panes != null) panes.Hit(hit.point, true);
                float by = hit.distance + 0.07f;
                _gone += by;
                left -= by;
                continue;
            }
            _gone += hit.distance;
            stopped = true;
            Land(hit.point, hit.normal);
            break;
        }
        // What it says reaches back from the front of it, over all that it went past since the last frame.
        head.position = _from + _way * (_gone + 0.05f - longish * 0.5f);
        glow.transform.position = _from + _way * Mathf.Max(0f, _gone - 0.3f);
        if (!stopped && _gone < reach) return;
        _flies = false;
        _frames = 0;
        if (_mine) Push();
    }

    /// <summary>A pane of the galleries, or something that Shatter looks after: both are named for what they are.</summary>
    private bool Glass(string what)
    {
        return what.StartsWith("pane ") || what.EndsWith(" keeper");
    }

    private void Land(Vector3 at, Vector3 off)
    {
        at += off * 0.04f;
        stars.transform.SetPositionAndRotation(at, Quaternion.FromToRotation(Vector3.up, off));
        stars.Emit(Mathf.CeilToInt(14 + 26 * _power));
        petals.transform.SetPositionAndRotation(at, Quaternion.FromToRotation(Vector3.up, off));
        petals.Emit(Mathf.CeilToInt(4 + 10 * _power));
        there.transform.position = at;
        there.PlayOneShot(lands, 0.4f + 0.6f * _power);
        if (!_hot) return;
        ember.transform.position = at;
        ember.SetActive(true);
        _cools = Time.time + 1.7f;
        SendCustomEventDelayedSeconds(nameof(_Cool), 1.8f);
    }

    public void _Cool()
    {
        if (Time.time >= _cools) ember.SetActive(false);
    }

    public override void OnPlayerLeft(VRCPlayerApi player)
    {
        if (_drawing && (!Utilities.IsValid(player) || player.playerId == _by)) Slack();
    }

    /// <summary>What was in its way and could be picked up is knocked along. By whoever shot it, for everybody.</summary>
    private void Push()
    {
        RaycastHit[] hits = Physics.SphereCastAll(_from + _way * 0.5f, 0.14f, _way, Mathf.Max(0f, _gone - 0.5f), Things, QueryTriggerInteraction.Ignore);
        int many = 0;
        foreach (RaycastHit hit in hits)
        {
            if (hit.collider == null) continue;
            Relay thing = hit.collider.GetComponent<Relay>();
            if (thing == null) continue;
            thing.Shove(_way * (2.5f + 3f * _power) + Vector3.up * 1.2f);
            if (++many >= 6) return;
        }
    }

    /// <summary>The string, and the arrow on it. 1 is as far as it goes.</summary>
    private void Cord(float back)
    {
        Vector3 at = rest + Vector3.back * pull * back;
        cord.SetPosition(1, at);
        arrow.localPosition = at;
        arrow.localScale = new Vector3(1f, 1f, Mathf.Lerp(0.25f, 1f, back));
    }
}
