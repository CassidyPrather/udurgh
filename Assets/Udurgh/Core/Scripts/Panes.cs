using UdonSharp;
using UnityEngine;
using VRC.SDK3.UdonNetworkCalling;
using VRC.SDKBase;
using VRC.Udon.Common.Interfaces;

/// <summary>
/// The glass of the galleries: a great many panes and one script, because a synced object and a contact receiver for each
/// would cost more than the glass is worth. A few receivers go to whichever panes the local player is nearest to; what is
/// thrown or shot says for itself where it hit. Sharp things leave cracks first, blunt ones do not. What is cracked goes at a
/// real blow from a bare hand, or when somebody runs into it.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Panes : UdonSharpBehaviour
{
    public RoomDirector director;
    [Header("One entry to a pane in all of these")]
    [Tooltip("The middle of it. Its z goes through the glass.")]
    public Transform[] at;
    public Vector2[] size;
    public GameObject[] glass;
    public GameObject[] cracked;
    public GameObject[] broken;
    public Collider[] stops;

    [Header("They go where the player is. The Reactors tell _Struck0 and so on")]
    public Reactor[] ears;
    public ParticleSystem shards;
    public AudioSource voice;
    public AudioClip crackSound;
    [Tooltip("One of them each time.")]
    public AudioClip[] breakSounds;
    [Tooltip("Metres a second a bare hand must be moving to count as a blow. 0: hands do not break it.")]
    public float blow;
    public float mends = 900f;
    [Tooltip("Tells a blow from somebody brushing past.")]
    public Blows blows;

    [UdonSynced] private byte[] _state = new byte[0];
    private byte[] _shown;
    private Vector3[] _where;
    // Which pane each receiver is at.
    private int[] _by;
    private int _turn;
    private float _due;
    private int _last = -1;
    private float _lately;
    private Vector3 _hit;

    private void Start()
    {
        Look();  // the news may have come before this
    }

    private void Wake()
    {
        if (_shown != null) return;
        _shown = new byte[at.Length];
        _where = new Vector3[at.Length];
        for (int i = 0; i < at.Length; i++) _where[i] = at[i].position;
        _by = new int[ears.Length];
        for (int k = 0; k < _by.Length; k++) _by[k] = -1;
        if (_state == null || _state.Length != at.Length) _state = new byte[at.Length];
    }

    // A few panes a frame. The receivers stay with the nearest there are.
    private void Update()
    {
        if (director.here != 0) return;
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me)) return;
        Vector3 from = me.GetPosition() + Vector3.up;
        if (from.y < 4.5f) return;
        Wake();
        for (int n = 0; n < 16; n++)
        {
            _turn = (_turn + 1) % _where.Length;
            float off = (_where[_turn] - from).sqrMagnitude;
            if (off > 12f) continue;
            int furthest = -1;
            for (int k = 0; k < ears.Length; k++)
            {
                if (_by[k] == _turn)
                {
                    // It may be in a window that has been opened.
                    furthest = k;
                    break;
                }
                float away = _by[k] < 0 ? 1000f : (_where[_by[k]] - from).sqrMagnitude;
                if (away <= off) continue;
                off = away;
                furthest = k;
            }
            if (furthest < 0) continue;
            _by[furthest] = _turn;
            ears[furthest].transform.SetPositionAndRotation(at[_turn].position, at[_turn].rotation);
        }
    }

    public void _Struck0() { Felt(ears[0]); }
    public void _Struck1() { Felt(ears[1]); }
    public void _Struck2() { Felt(ears[2]); }
    public void _Struck3() { Felt(ears[3]); }

    private void Felt(Reactor ear)
    {
        int how = ear.Blow(blow);
        if (how > 0)
        {
            Hit(ear.at, how == 2);
            return;
        }
        if (blows == null || !ear.byPlayer) return;
        int which = Nearest(ear.at);
        if (which >= 0 && _state[which] == 1 && blows.Meant(ear.at, at[which].forward)) Hit(ear.at, true);
    }

    /// <summary>Which pane is here, of those there still are, or -1.</summary>
    private int Nearest(Vector3 point)
    {
        Wake();
        int best = -1;
        float least = 0.3f;
        for (int i = 0; i < at.Length; i++)
        {
            if (_state[i] == 2 || (at[i].position - point).sqrMagnitude > 9f) continue;
            Vector3 p = at[i].InverseTransformPoint(point);
            if (Mathf.Abs(p.x) > size[i].x * 0.5f + 0.06f || Mathf.Abs(p.y) > size[i].y * 0.5f + 0.06f || Mathf.Abs(p.z) >= least) continue;
            least = Mathf.Abs(p.z);
            best = i;
        }
        return best;
    }

    /// <summary>Something hit the glass here, if there is any here. On one machine only.</summary>
    public void Hit(Vector3 point, bool blunt)
    {
        int best = Nearest(point);
        if (best < 0) return;
        // What is thrown says where it hit, and the receiver has felt it too. That is one blow.
        if (!blunt && best == _last && Time.time < _lately) return;
        _last = best;
        _lately = Time.time + 0.3f;
        _hit = point;
        // Whoever has the script puts together what everybody breaks. If each took it over, two at once would undo each other.
        SendCustomNetworkEvent(NetworkEventTarget.All, nameof(Struck), best, blunt || _state[best] == 1 ? 2 : 1);
    }

    [NetworkCallable(20)]
    public void Struck(int which, int state)
    {
        Wake();
        if (which < 0 || which >= _state.Length || state > 2 || _state[which] >= state) return;
        _state[which] = (byte)state;
        Look();
        if (!Networking.IsOwner(gameObject)) return;
        RequestSerialization();
        MendLater();
    }

    private void MendLater()
    {
        _due = Time.time + mends - 0.1f;
        SendCustomEventDelayedSeconds(nameof(_Mend), mends);
    }

    public void _Mend()
    {
        if (Time.time >= _due) _Restore();
    }

    public void _Restore()
    {
        if (!Networking.IsOwner(gameObject)) return;
        Wake();
        _state = new byte[at.Length];
        RequestSerialization();
        Look();
    }

    public override void OnOwnershipTransferred(VRCPlayerApi player)
    {
        if (Utilities.IsValid(player) && player.isLocal) MendLater();
    }

    public override void OnDeserialization()
    {
        Look();
    }

    private void Look()
    {
        Wake();
        if (_state == null || _state.Length != at.Length) return;
        bool here = director.here == 0 && Time.timeSinceLevelLoad > 3f;
        for (int i = 0; i < at.Length; i++)
        {
            byte now = _state[i];
            if (now == _shown[i]) continue;
            bool worse = now > _shown[i];
            _shown[i] = now;
            glass[i].SetActive(now != 2);
            cracked[i].SetActive(now == 1);
            broken[i].SetActive(now == 2);
            stops[i].enabled = now != 2;
            if (!worse || !here) continue;
            voice.transform.position = at[i].position;
            voice.PlayOneShot(now == 2 ? breakSounds[Random.Range(0, breakSounds.Length)] : crackSound);
            // Whoever did it has the very place; everybody else has the pane.
            shards.transform.position = i == _last && Time.time < _lately ? _hit : at[i].position;
            shards.Emit(now == 2 ? 60 : 8);
        }
    }
}
