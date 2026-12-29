using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// An instrument. Whoever strikes it hears it. Whoever clicks it hears it play its part of a song, a few times through and
/// then no more. Every instrument reads the bar off the clock that everybody shares, so one that joins in is in time and in
/// tune with those that already play, on every machine; and a chord struck by hand is the one that the song is at.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Jam : UdonSharpBehaviour
{
    public AudioSource[] voices;
    public AudioClip[] clips;
    public float tempo = 112f;
    [Tooltip("Beats until it begins again, and how often it is played for one click.")]
    public float length = 32f;
    public int rounds = 2;
    [Header("The part: one entry per note in each of these, by when it comes")]
    public float[] beats;
    public int[] sounds;
    public float[] pitches;
    public float[] louds;
    [Tooltip("For keys: semitones over the lowest.")]
    public int[] notes;
    [Header("By hand")]
    public Reactor reactor;
    [Tooltip("What is struck at each bar: a clip.")]
    public int[] chords;
    [Tooltip("The middle of the lowest white key: x up the scale, y up, z away from who plays.")]
    public Transform low;
    public float wide = 0.0236f;
    public int whites = 36;
    [Tooltip("Semitones between recordings.")]
    public int step = 6;
    [Tooltip("Laid on a key that sounds.")]
    public Transform[] lit;
    public ParticleSystem bits;

    // Which beat of the shared clock it ends at. 0 while it is quiet.
    [UdonSynced] private double _ends;

    // How far before its time a note is given to the sound card, which then keeps the time itself.
    private const float Ahead = 0.15f;

    private bool _here;
    private bool _running;
    private double _zero;
    private float _settle;
    private int _next;
    private double _round;
    private int _turn;
    private float _loudest = -1f;
    private float[] _dark;
    private int _lamp;
    private bool _dims;

    public void _RoomEntered()
    {
        _here = true;
        Begin();
    }

    public void _RoomLeft()
    {
        _here = false;
    }

    public void _Play()
    {
        _here = true;
        double beat = Beat();
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        // It stops at the end of a round, so that all that play it stop together.
        _ends = _ends > beat ? 0d : (System.Math.Floor(beat / length) + rounds) * length;
        RequestSerialization();
        Begin();
    }

    public override void OnDeserialization()
    {
        Begin();
    }

    private double Beat()
    {
        return Networking.GetServerTimeInSeconds() * tempo / 60d;
    }

    private void Begin()
    {
        if (_running || !_here || _ends <= Beat()) return;
        _running = true;
        _zero = double.MaxValue;
        _settle = 0.12f;
        SendCustomEventDelayedFrames(nameof(_Step), 1);
    }

    public void _Step()
    {
        double now = Networking.GetServerTimeInSeconds();
        if (!_here || _ends <= now * tempo / 60d)
        {
            _running = false;
            return;
        }
        SendCustomEventDelayedFrames(nameof(_Step), 1);

        // The sound card's clock goes on a buffer at a time, and so is late by up to a buffer: the least difference is the true one.
        // It creeps up again, for a machine that has stuttered.
        _zero += Time.deltaTime * 0.002d;
        double apart = now - AudioSettings.dspTime;
        if (apart < _zero) _zero = apart;
        if (_settle > 0f)
        {
            _settle -= Time.deltaTime;
            if (_settle > 0f) return;
            double from = (now + 0.05d) * tempo / 60d;
            _round = System.Math.Floor(from / length);
            _next = 0;
            while (_next < beats.Length && _round * length + beats[_next] < from) _next++;
        }

        double until = (now + Ahead) * tempo / 60d;
        for (int i = 0; i < 24; i++)
        {
            if (_next >= beats.Length)
            {
                _next = 0;
                _round += 1d;
            }
            double beat = _round * length + beats[_next];
            if (beat > until || beat >= _ends) return;
            double when = beat * 60d / tempo;
            // After a stutter, what should have sounded long ago does not come all at once.
            if (when > now - 0.05d) Sound(sounds[_next], pitches[_next], louds[_next], when - _zero, notes.Length > 0 ? notes[_next] : -1);
            _next++;
        }
    }

    private void Sound(int clip, float pitch, float loud, double when, int note)
    {
        if (_loudest < 0f) _loudest = voices[0].volume;
        AudioSource voice = null;
        for (int i = 0; i < voices.Length && voice == null; i++)
        {
            _turn = (_turn + 1) % voices.Length;
            if (!voices[_turn].isPlaying) voice = voices[_turn];
        }
        if (voice == null)
        {
            _turn = (_turn + 1) % voices.Length;
            voice = voices[_turn];
            voice.Stop();
        }
        voice.clip = clips[clip];
        voice.pitch = pitch;
        voice.volume = _loudest * loud;
        if (when > 0d) voice.PlayScheduled(when);
        else voice.Play();
        if (bits != null && loud > 0.85f) bits.Emit(1);
        if (note >= 0) Light(note);
    }

    /// <summary>Something struck it.</summary>
    public void _Touched()
    {
        float loud = Mathf.Lerp(0.35f, 1f, Mathf.Clamp01(reactor.speed / 2f));
        if (low == null)
        {
            double beat = Beat() % length;
            if (beat < 0d) beat += length;
            int bar = Mathf.Clamp((int)(beat * chords.Length / length), 0, chords.Length - 1);
            Sound(chords[bar], 1f, loud, 0d, -1);
            return;
        }
        Vector3 at = low.InverseTransformPoint(reactor.at);
        float x = at.x / wide;
        int white = Mathf.Clamp(Mathf.RoundToInt(x), 0, whites - 1);
        int note = Semitones(white);
        // Black keys lie over the gaps, on the far half.
        int gap = Mathf.Clamp(Mathf.FloorToInt(x), 0, whites - 2);
        if (at.z > -0.02f && Mathf.Abs(x - gap - 0.5f) < 0.3f && Semitones(gap + 1) - Semitones(gap) == 2) note = Semitones(gap) + 1;
        int clip = Mathf.Clamp((note + step / 2) / step, 0, clips.Length - 1);
        Sound(clip, Mathf.Pow(2f, (note - clip * step) / 12f), loud, 0d, note);
    }

    private int Semitones(int white)
    {
        int k = white % 7;
        return white / 7 * 12 + k * 2 - (k > 2 ? 1 : 0);
    }

    private void Light(int note)
    {
        if (lit == null || lit.Length == 0) return;
        if (_dark == null) _dark = new float[lit.Length];
        int k = note % 12;
        bool black = k == 1 || k == 3 || k == 6 || k == 8 || k == 10;
        // From semitones back to where the key is, in white keys. A black one is half way to the next.
        float x = note / 12 * 7 + (k + (k > 4 ? 1 : 0)) * 0.5f;
        _lamp = (_lamp + 1) % lit.Length;
        lit[_lamp].position = low.TransformPoint(new Vector3(x * wide, black ? 0.0135f : 0.0008f, black ? 0.012f : -0.049f));
        lit[_lamp].gameObject.SetActive(true);
        _dark[_lamp] = Time.time + 0.22f;
        if (_dims) return;
        _dims = true;
        SendCustomEventDelayedSeconds(nameof(_Dim), 0.1f);
    }

    public void _Dim()
    {
        _dims = false;
        for (int i = 0; i < lit.Length; i++)
        {
            if (!lit[i].gameObject.activeSelf) continue;
            if (Time.time >= _dark[i]) lit[i].gameObject.SetActive(false);
            else _dims = true;
        }
        if (_dims) SendCustomEventDelayedSeconds(nameof(_Dim), 0.1f);
    }
}
