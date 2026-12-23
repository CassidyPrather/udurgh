using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// A guest with an engine. Anything Consumable at the grille goes down with a rev and a notch on
/// the fuel gauge; the last of the courses gets the long one. A pat on the bodywork gets the horn.
/// The grille also carries a Head tag, which is what makes the food disappear.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Guest : UdonSharpBehaviour
{
    public Reactor grille;
    public Transform needle;
    public Vector3 empty = new Vector3(0f, 0f, 70f);
    public Vector3 full = new Vector3(0f, 0f, -70f);
    public int courses = 8;
    public AudioSource voice;
    public AudioClip rev;
    public AudioClip horn;
    public Transform body;

    private int _eaten;
    private float _again;
    private float _shake;
    private bool _running;
    private Vector3 _rest;

    private void Start()
    {
        _rest = body.localPosition;
        needle.localRotation = Quaternion.Euler(empty);
    }

    public void _Touched()
    {
        if (Time.time < _again) return;
        _again = Time.time + 1.5f;
        _eaten = _eaten >= courses ? 1 : _eaten + 1;
        voice.pitch = _eaten >= courses ? 0.85f : 1.05f;
        voice.PlayOneShot(rev, _eaten >= courses ? 1f : 0.6f);
        Shake(_eaten >= courses ? 3f : 1.6f);
    }

    public void _Pat()
    {
        if (Time.time < _again) return;
        _again = Time.time + 1.5f;
        voice.pitch = 1f;
        voice.PlayOneShot(horn, 0.5f);
        Shake(0.3f);
    }

    private void Shake(float seconds)
    {
        _shake = Time.time + seconds;
        if (_running) return;
        _running = true;
        SendCustomEventDelayedFrames(nameof(_Step), 1);
    }

    public void _Step()
    {
        float left = _shake - Time.time;
        Quaternion to = Quaternion.Euler(Vector3.Lerp(empty, full, (float)_eaten / courses));
        needle.localRotation = Quaternion.Slerp(needle.localRotation, to, Time.deltaTime * 3f);
        if (left <= 0f && Quaternion.Angle(needle.localRotation, to) < 0.5f)
        {
            body.localPosition = _rest;
            _running = false;
            return;
        }
        float a = Mathf.Clamp01(left) * 0.004f;
        body.localPosition = _rest + new Vector3(Mathf.Sin(Time.time * 71f), Mathf.Sin(Time.time * 93f), 0f) * a;
        SendCustomEventDelayedFrames(nameof(_Step), 1);
    }
}
