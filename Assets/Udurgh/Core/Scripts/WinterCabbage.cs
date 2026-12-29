using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// A winter cabbage, after Wirenook World's: a Calabi-Yau manifold that drifts by overhead now and
/// then, and is not to be looked at. For each person on their own: stared at, it fades away; seen
/// and then lost from sight, it is gone at once; and gone, it stays gone until its next crossing.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class WinterCabbage : UdonSharpBehaviour
{
    public Renderer shown;
    public AudioSource hum;
    [Tooltip("Where a crossing starts and ends, in the room's own space.")]
    public Vector3 from;
    public Vector3 to;
    [Tooltip("Seconds from one crossing to the next, seconds each takes, and how far into the cycle this one is.")]
    public float period = 900f;
    public float crossing = 240f;
    public float offset;
    public Vector3 spin = new Vector3(3f, 11f, 0f);
    [Tooltip("Degrees from straight ahead that count as staring, for how many seconds, and how long it takes to go.")]
    public float gaze = 7f;
    public float stare = 2.5f;
    public float fade = 1.4f;

    private MaterialPropertyBlock _block;
    private int _gone = -1;
    private bool _out;
    private bool _seen;
    private float _stared;
    private float _fading;

    private void Start()
    {
        _block = new MaterialPropertyBlock();
        Show(false);
    }

    private void Update()
    {
        double now = Networking.GetServerTimeInSeconds() + offset;
        // The server's clock may be below 0.
        int number = (int)System.Math.Floor(now / period);
        float into = (float)(now - number * (double)period);
        bool due = into < crossing && number != _gone;
        if (due != _out) Show(due);
        if (!due) return;

        transform.localPosition = Vector3.Lerp(from, to, into / crossing) + Vector3.up * Mathf.Sin(into * 0.4f) * 0.4f;
        transform.localRotation = Quaternion.Euler(spin * into);

        bool drawn = shown.isVisible;
        if (drawn) _seen = true;
        else if (_seen)
        {
            _gone = number;
            return;
        }
        if (_fading > 0f)
        {
            _fading += Time.deltaTime / fade;
            Fade(_fading);
            if (_fading >= 1f) _gone = number;
            return;
        }
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!drawn || !Utilities.IsValid(me)) return;
        VRCPlayerApi.TrackingData head = me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head);
        bool staring = Vector3.Angle(head.rotation * Vector3.forward, transform.position - head.position) < gaze;
        _stared = Mathf.Max(0f, _stared + (staring ? Time.deltaTime : -2f * Time.deltaTime));
        if (_stared >= stare) _fading = 0.001f;
    }

    private void OnEnable()
    {
        if (_out && hum != null) hum.Play();
    }

    private void Fade(float gone)
    {
        _block.SetFloat("_Fade", Mathf.Clamp01(gone));
        shown.SetPropertyBlock(_block);
    }

    private void Show(bool on)
    {
        _out = on;
        _seen = false;
        _stared = 0f;
        _fading = 0f;
        Fade(0f);
        shown.enabled = on;
        if (hum == null) return;
        if (on) hum.Play();
        else hum.Stop();
    }
}
