using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// A winter cabbage that is only ever in the mirror, some way behind whoever looks into it. It keeps still
/// for as long as it is watched. Each time they turn round to see, there is nothing there, and when they
/// turn back it is nearer. Stared at from close to, it goes, and comes again from far off. For each person
/// on their own; it is on the layer that only mirrors draw.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Lurker : UdonSharpBehaviour
{
    [Tooltip("The mirror, facing out along its z.")]
    public Transform glass;
    public Renderer shown;
    public AudioSource hum;
    [Tooltip("Metres behind them: where it begins, and as near as it comes.")]
    public float far = 6f;
    public float near = 1.1f;
    [Tooltip("Metres a second, while nobody watches.")]
    public float pace = 0.9f;
    public float stare = 3f;
    public float fade = 1.4f;
    public float rest = 12f;
    public LayerMask walls = 1 | 1 << 11;

    private MaterialPropertyBlock _block;
    private float _off;
    private float _stared;
    private float _fading;
    private float _back;
    private float _volume;

    private void Start()
    {
        _block = new MaterialPropertyBlock();
        _volume = hum.volume;
        _off = far;
        Fade(0f);
    }

    private void Update()
    {
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me)) return;
        VRCPlayerApi.TrackingData head = me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head);
        Vector3 from = glass.InverseTransformPoint(head.position);
        bool before = from.z > 0.2f && from.z < 6f && Mathf.Abs(from.x) < 3f;
        if (!before || Time.time < _back)
        {
            shown.enabled = false;
            hum.volume = 0f;
            if (!before) _off = far;
            return;
        }
        shown.enabled = true;

        bool watched = Vector3.Angle(head.rotation * Vector3.forward, glass.position - head.position) < 50f;
        if (!watched) _off = Mathf.MoveTowards(_off, near, pace * Time.deltaTime);
        // Over one shoulder, and never in the wall.
        Vector3 way = (glass.forward * _off + glass.right * 0.45f + Vector3.up * 0.15f).normalized;
        float room = _off + 0.3f;
        RaycastHit wall;
        if (Physics.Raycast(head.position, way, out wall, room, walls, QueryTriggerInteraction.Ignore)) room = wall.distance;
        transform.position = head.position + way * Mathf.Max(0.5f, room - 0.3f);
        transform.Rotate(3f * Time.deltaTime, 11f * Time.deltaTime, 0f, Space.World);
        hum.volume = _volume * Mathf.InverseLerp(far, near, _off) * (1f - _fading);

        if (_off > near + 0.05f) return;
        if (watched) _stared += Time.deltaTime;
        if (_stared < stare) return;
        _fading = Mathf.Min(1f, _fading + Time.deltaTime / fade);
        Fade(_fading);
        if (_fading < 1f) return;
        _back = Time.time + rest;
        _off = far;
        _stared = 0f;
        _fading = 0f;
        Fade(0f);
    }

    private void Fade(float gone)
    {
        _block.SetFloat("_Fade", gone);
        shown.SetPropertyBlock(_block);
    }
}
