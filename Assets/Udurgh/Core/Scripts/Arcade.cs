using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// One arcade machine. The game is in ArcadeRules and is only worked out by whoever plays; others who stand by get
/// what is on the screen a few times a second. While nobody plays it shows the picture that was baked with the room.
///
/// Its origin is the middle of the deck. +z is towards whoever plays.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Arcade : UdonSharpBehaviour
{
    private const int Packed = ArcadeRules.Tiles + ArcadeRules.Things * 3 + 3;

    public int kind;
    public Controls controls;
    [Tooltip("The top of the stick.")]
    public Vector3 stick;
    [Tooltip("Lies just in front of the printed one.")]
    public MeshRenderer screen;
    [Tooltip("Hidden/Udurgh/ArcadeDots")]
    public Material dots;
    public Color night = Color.black;
    public AudioSource voice;
    public AudioClip start;
    public AudioClip tick;
    public AudioClip good;
    public AudioClip bad;
    public AudioClip over;

    [UdonSynced] private byte[] _sent = new byte[0];
    [UdonSynced] private int _best;

    private float[] _s, _tiles, _things;
    private Vector4[] _drawn, _to;
    private float _scroll;
    private RenderTexture _picture;
    private MaterialPropertyBlock _block;
    private bool _playing;
    private bool _pressed;
    private bool _watching;
    private bool _ended;
    private float _seenAt = -99f;
    private float _next;

    private void Ready()
    {
        if (_s != null) return;
        _s = new float[ArcadeRules.Size];
        _tiles = new float[ArcadeRules.Tiles];
        _things = new float[ArcadeRules.Things * 4];
        _drawn = new Vector4[ArcadeRules.Things];
        _to = new Vector4[ArcadeRules.Things];
        _block = new MaterialPropertyBlock();
    }

    // -- playing ----------------------------------------------------------------------------------

    public override void Interact()
    {
        if (controls.game == this) return;
        VRCPlayerApi me = Networking.LocalPlayer, who = Networking.GetOwner(gameObject);
        if (!Utilities.IsValid(me)) return;
        // One at a time.
        if (Time.time < _seenAt + 2f && Utilities.IsValid(who) && !who.isLocal) return;
        Networking.SetOwner(me, gameObject);
        controls.Take(this, transform, stick, true);
        Ready();
        _watching = false;
        Begin();
        if (_playing) return;
        _playing = true;
        SendCustomEventDelayedFrames(nameof(_Frame), 1);
    }

    private void Begin()
    {
        ArcadeRules.Start(kind, _s, _tiles, _things, Time.time * 0.137f + Random.value);
        _pressed = false;
        _ended = false;
        voice.pitch = 1f;
        voice.PlayOneShot(start);
    }

    /// <summary>From the Reactor on the buttons: a finger of the local player's.</summary>
    public void _Mine()
    {
        if (controls.game == this) _Press();
        else Interact();
    }

    public void _Press()
    {
        _pressed = true;
    }

    public void _Let()
    {
    }

    /// <summary>The controls have been let go of.</summary>
    public void _Quit()
    {
        if (!_playing) return;
        _playing = false;
        Keep();
        _sent = new byte[0];
        RequestSerialization();
        Dark();
    }

    /// <summary>Runs only while the local player plays.</summary>
    public void _Frame()
    {
        if (!_playing) return;
        SendCustomEventDelayedFrames(nameof(_Frame), 1);
        float ended = _s[ArcadeRules.Over];
        if (ended > 1f && _pressed)
        {
            Keep();
            Begin();
        }
        else if (ended > 12f)
        {
            controls.Leave();
            return;
        }
        ArcadeRules.Step(kind, _s, _tiles, _things, Mathf.Min(Time.deltaTime, 0.05f), controls.x, controls.y, _pressed, controls.held);
        _pressed = false;
        int heard = (int)_s[ArcadeRules.Heard];
        _s[ArcadeRules.Heard] = 0f;
        if (heard != 0)
        {
            voice.pitch = heard == ArcadeRules.Good ? Random.Range(1f, 1.25f) : 1f;
            voice.PlayOneShot(heard == ArcadeRules.Tick ? tick : heard == ArcadeRules.Good ? good : bad, heard == ArcadeRules.Tick ? 0.35f : 0.6f);
        }
        if (_s[ArcadeRules.Over] > 0f && !_ended)
        {
            _ended = true;
            Keep();
            voice.pitch = 1f;
            voice.PlayOneShot(over, 0.8f);
        }
        ArcadeRules.Number(_tiles, 12, Mathf.Max(_best, _s[ArcadeRules.Score]), ArcadeRules.Gold);
        for (int i = 0; i < ArcadeRules.Things; i++)
            _drawn[i] = new Vector4(_things[i * 4], _things[i * 4 + 1], _things[i * 4 + 2], _things[i * 4 + 3]);
        // Only the moon slides by.
        _scroll = kind == ArcadeRules.MoonHop ? _s[ArcadeRules.A] : 0f;
        Draw();
        // On a connection that cannot keep up, what moves waits for its turn. What was decided is sent in any case.
        if (Time.time < _next || VRCPlayerApi.GetPlayerCount() < 2 || Networking.IsClogged) return;
        _next = Time.time + 0.2f;
        Send();
    }

    private void Keep()
    {
        _best = Mathf.Max(_best, (int)_s[ArcadeRules.Score]);
    }

    // -- watching ---------------------------------------------------------------------------------

    private void Send()
    {
        if (_sent == null || _sent.Length != Packed) _sent = new byte[Packed];
        for (int i = 0; i < ArcadeRules.Tiles; i++) _sent[i] = (byte)(int)_tiles[i];
        int n = ArcadeRules.Tiles;
        for (int i = 0; i < ArcadeRules.Things; i++)
        {
            _sent[n] = (byte)Mathf.Clamp((int)_things[i * 4], 0, 255);
            _sent[n + 1] = (byte)Mathf.Clamp((int)_things[i * 4 + 1], 0, 255);
            _sent[n + 2] = (byte)(int)(_things[i * 4 + 2] + 32f * _things[i * 4 + 3]);
            n += 3;
        }
        _sent[n] = (byte)(int)(_scroll * 16f);
        RequestSerialization();
    }

    /// <summary>Somebody else pressed at the same moment, and it is theirs.</summary>
    public override void OnOwnershipTransferred(VRCPlayerApi player)
    {
        if (_playing && Utilities.IsValid(player) && !player.isLocal) controls.Leave();
    }

    public override void OnDeserialization()
    {
        if (_playing || _sent == null) return;
        VRCPlayerApi me = Networking.LocalPlayer;
        if (_sent.Length != Packed)
        {
            _seenAt = -99f;
            return;
        }
        if (!Utilities.IsValid(me) || (me.GetPosition() - transform.position).sqrMagnitude > 100f) return;
        Ready();
        _seenAt = Time.time;
        for (int i = 0; i < ArcadeRules.Tiles; i++) _tiles[i] = _sent[i];
        int n = ArcadeRules.Tiles;
        for (int i = 0; i < ArcadeRules.Things; i++)
        {
            int what = _sent[n + 2];
            _to[i] = new Vector4(_sent[n], _sent[n + 1], what % 32, what / 32);
            n += 3;
        }
        _scroll = _sent[n] / 16f;
        if (_watching) return;
        _watching = true;
        _Watch();
    }

    /// <summary>Runs only while there is somebody else's game to see.</summary>
    public void _Watch()
    {
        if (!_watching) return;
        if (Time.time > _seenAt + 2f)
        {
            _watching = false;
            Dark();
            return;
        }
        SendCustomEventDelayedFrames(nameof(_Watch), 1);
        for (int i = 0; i < ArcadeRules.Things; i++)
        {
            Vector4 at = _drawn[i], to = _to[i];
            // The same thing, a fifth of a second on; or another, which is there at once.
            bool same = at.z == to.z && Mathf.Abs(at.x - to.x) + Mathf.Abs(at.y - to.y) < 30f;
            _drawn[i] = same ? Vector4.MoveTowards(at, to, ((to - at).magnitude * 9f + 4f) * Time.deltaTime) : to;
        }
        Draw();
    }

    // -- the screen -------------------------------------------------------------------------------

    private void Draw()
    {
        if (_picture == null)
        {
            _picture = new RenderTexture(272, 204, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            _picture.useMipMap = true;
            _picture.autoGenerateMips = true;
            _picture.filterMode = FilterMode.Trilinear;
            _picture.wrapMode = TextureWrapMode.Clamp;
            _picture.anisoLevel = 4;
            _picture.Create();
        }
        // All the machines draw with one material, one after the other.
        dots.SetFloatArray("_UdonTiles", _tiles);
        dots.SetVectorArray("_UdonThings", _drawn);
        dots.SetFloat("_UdonScroll", _scroll);
        dots.SetColor("_UdonNight", night);
        VRCGraphics.Blit(Texture2D.blackTexture, _picture, dots);
        if (screen.gameObject.activeSelf) return;
        screen.GetPropertyBlock(_block);
        _block.SetTexture("_MainTex", _picture);
        screen.SetPropertyBlock(_block);
        screen.gameObject.SetActive(true);
    }

    private void Dark()
    {
        screen.gameObject.SetActive(false);
        if (_picture == null) return;
        _picture.Release();
        _picture = null;
    }
}
