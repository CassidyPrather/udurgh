using UdonSharp;
using UnityEngine;
using VRC.SDKBase;
using VRC.Udon.Common;

/// <summary>
/// Chess or draughts, by BoardRules. At a desk: click a piece, then a square. With hands: pinch a piece and put it down.
/// Whoever is at the board may move for the side whose turn it is. Everybody holds the same sixty-four numbers, and the
/// pieces go to wherever those say, so somebody who joins late finds the game as it stands.
///
/// Its origin is the middle of the board, on top. +x is the way side 0 plays, +z is column 7.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class GameBoard : UdonSharpBehaviour
{
    public int game;
    public float cell = 0.088f;
    [Tooltip("In the order in which their squares come at the start.")]
    public Transform[] men;
    public MeshFilter[] skins;
    [Tooltip("What a pawn or a man turns into, for each side.")]
    public Mesh[] crowned;
    [Tooltip("Where each stands once it has been taken.")]
    public Vector3[] beside;
    [Tooltip("Lie where the lifted piece may go. For whoever lifted it.")]
    public Transform[] dots;
    [Tooltip("Lies in front of whoever is to move.")]
    public Transform turn;
    public AudioSource voice;
    public AudioClip down;
    public AudioClip take;
    public AudioClip refuse;
    public AudioClip ring;
    public AudioClip end;

    [UdonSynced] private byte[] _sent = new byte[0];

    private int[] _b, _old;
    private bool _undo;
    private int[] _first, _is, _on;
    private int[] _man;
    private Mesh[] _plain;
    private bool _gliding;
    private bool _checked;
    private bool _heard;
    private float _liftedAt;
    private bool _pinching;
    private HandType _hand;
    private VRCPlayerApi _me;
    private int _count;

    private void Start()
    {
        _me = Networking.LocalPlayer;
        _count = men.Length;
        _b = new int[BoardRules.Size];
        _old = new int[BoardRules.Size];
        _first = new int[_count];
        _is = new int[_count];
        _on = new int[_count];
        _man = new int[64];
        _plain = new Mesh[_count];
        BoardRules.Set(game, _b);
        int n = 0;
        for (int s = 0; s < 64 && n < _count; s++)
        {
            if (_b[s] == 0) continue;
            _first[n] = _b[s];
            _is[n] = _b[s];
            _on[n] = s;
            _plain[n] = skins[n].sharedMesh;
            n++;
        }
        // In VR there are hands for it.
        DisableInteractive = !Utilities.IsValid(_me) || _me.IsUserInVR();
        if (_sent != null && _sent.Length > 0) Read();
        Settle(true);
    }

    // -- at a desk --------------------------------------------------------------------------------

    public override void Interact()
    {
        if (Busy()) return;
        VRCPlayerApi.TrackingData head = _me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head);
        Vector3 from = transform.InverseTransformPoint(head.position), along = transform.InverseTransformDirection(head.rotation * Vector3.forward);
        int up = _b[BoardRules.Lifted] - 1, own = -1, to = -1;
        float near = 0.05f, near2 = 0.055f;
        for (int s = 0; s < 64; s++)
        {
            float low = Off(from, along, Middle(s)), high = Off(from, along, Middle(s) + Vector3.up * (game == BoardRules.Chess ? 0.06f : 0.012f));
            if (_b[s] != 0)
            {
                if (_b[s] >> 3 == _b[BoardRules.Turn] && Mathf.Min(low, high) < near)
                {
                    near = Mathf.Min(low, high);
                    own = s;
                }
                low = Mathf.Min(low, high);
            }
            if (up >= 0 && low < near2 && BoardRules.May(game, _b, up, s))
            {
                near2 = low;
                to = s;
            }
        }
        if (to >= 0) Move(up, to);
        else if (own >= 0 && own != up) Lift(own);
        else if (up >= 0) Lift(-1);
    }

    /// <summary>How far a line passes from a point.</summary>
    private float Off(Vector3 from, Vector3 along, Vector3 point)
    {
        Vector3 to = point - from;
        return (to - along * Vector3.Dot(to, along)).magnitude;
    }

    // -- by hand ----------------------------------------------------------------------------------

    public override void InputGrab(bool value, UdonInputEventArgs args)
    {
        Pinch(value, args.handType);
    }

    public override void InputUse(bool value, UdonInputEventArgs args)
    {
        Pinch(value, args.handType);
    }

    private void Pinch(bool value, HandType hand)
    {
        if (!DisableInteractive || !Utilities.IsValid(_me) || value && _pinching || !value && (!_pinching || hand != _hand)) return;
        if (value)
        {
            if ((_me.GetPosition() - transform.position).sqrMagnitude > 9f) return;
            Vector3 at = Finger(hand);
            if (at.y < -0.04f || at.y > 0.2f || Mathf.Abs(at.x) > 0.42f || Mathf.Abs(at.z) > 0.42f || Busy()) return;
            int s = Under(at);
            if (s < 0 || _b[s] == 0 || _b[s] >> 3 != _b[BoardRules.Turn] || !Lift(s)) return;
            _hand = hand;
            _pinching = true;
            _me.PlayHapticEventInHand(hand == HandType.LEFT ? VRC_Pickup.PickupHand.Left : VRC_Pickup.PickupHand.Right, 0.04f, 0.4f, 120f);
            return;
        }
        _pinching = false;
        int from = _b[BoardRules.Lifted] - 1, to = Under(Finger(hand));
        if (from < 0) return;
        if (to >= 0 && BoardRules.May(game, _b, from, to)) Move(from, to);
        else Lift(-1);
    }

    private Vector3 Finger(HandType hand)
    {
        bool left = hand == HandType.LEFT;
        Vector3 at = _me.GetBonePosition(left ? HumanBodyBones.LeftIndexDistal : HumanBodyBones.RightIndexDistal);
        // Not everybody has fingers.
        if (at == Vector3.zero) at = _me.GetTrackingData(left ? VRCPlayerApi.TrackingDataType.LeftHand : VRCPlayerApi.TrackingDataType.RightHand).position;
        return transform.InverseTransformPoint(at);
    }

    private int Under(Vector3 at)
    {
        int row = Mathf.FloorToInt(at.x / cell + 4f), column = Mathf.FloorToInt(at.z / cell + 4f);
        return row < 0 || row > 7 || column < 0 || column > 7 ? -1 : row * 8 + column;
    }

    // -- the game ---------------------------------------------------------------------------------

    /// <summary>Whether somebody else at the board has a piece in their hand.</summary>
    private bool Busy()
    {
        if (!Utilities.IsValid(_me)) return true;
        if (_b[BoardRules.Lifted] == 0 || Networking.IsOwner(gameObject) || Time.time > _liftedAt + 25f) return false;
        VRCPlayerApi who = Networking.GetOwner(gameObject);
        return Utilities.IsValid(who) && (who.GetPosition() - transform.position).sqrMagnitude < 9f;
    }

    private bool Lift(int square)
    {
        if (square >= 0 && !BoardRules.Free(game, _b, square))
        {
            voice.PlayOneShot(refuse, 0.5f);
            return false;
        }
        _b[BoardRules.Lifted] = square + 1;
        Send();
        Dots(square);
        return true;
    }

    private void Move(int from, int to)
    {
        BoardRules.Play(game, _b, from, to);
        _undo = false;
        // A man that has more to take stays in the hand.
        bool more = game == BoardRules.Draughts && _b[BoardRules.Passing] != 0 && !DisableInteractive;
        if (more) _b[BoardRules.Lifted] = _b[BoardRules.Passing];
        Send();
        Dots(more ? to : -1);
    }

    /// <summary>The bell: everything back to the start, or, if nobody has moved since, back to how it was.</summary>
    public void _Ring()
    {
        if (Busy()) return;
        voice.PlayOneShot(ring);
        for (int i = 0; i < BoardRules.Size; i++)
        {
            int was = _b[i];
            _b[i] = _old[i];
            _old[i] = was;
        }
        if (!_undo) BoardRules.Set(game, _b);
        _undo = !_undo;
        _b[BoardRules.Lifted] = 0;
        _old[BoardRules.Lifted] = 0;
        Send();
        Dots(-1);
    }

    private void Dots(int from)
    {
        int n = 0;
        for (int s = 0; s < 64 && from >= 0; s++)
        {
            if (n == dots.Length || !BoardRules.May(game, _b, from, s)) continue;
            // In front of a piece rather than under it.
            dots[n].localPosition = Middle(s) + (_b[s] == 0 ? Vector3.zero : new Vector3(_b[BoardRules.Turn] == 0 ? -0.036f : 0.036f, 0f, 0.030f));
            dots[n].gameObject.SetActive(true);
            n++;
        }
        for (; n < dots.Length; n++) dots[n].gameObject.SetActive(false);
    }

    private void Send()
    {
        Networking.SetOwner(_me, gameObject);
        int size = BoardRules.Size;
        if (_sent == null || _sent.Length != size * 2 + 1) _sent = new byte[size * 2 + 1];
        for (int i = 0; i < size; i++)
        {
            _sent[i] = (byte)_b[i];
            _sent[size + i] = (byte)_old[i];
        }
        _sent[size * 2] = (byte)(_undo ? 1 : 0);
        RequestSerialization();
        Settle(false);
    }

    private void Read()
    {
        int size = BoardRules.Size;
        if (_sent.Length != size * 2 + 1) return;
        for (int i = 0; i < size; i++)
        {
            _b[i] = _sent[i];
            _old[i] = _sent[size + i];
        }
        _undo = _sent[size * 2] == 1;
    }

    public override void OnDeserialization()
    {
        if (_b == null || _sent == null) return;
        Read();
        _pinching = false;
        _liftedAt = Time.time;
        Dots(-1);
        Settle(!Near());
    }

    private bool Near()
    {
        return Utilities.IsValid(_me) && (_me.GetPosition() - transform.position).sqrMagnitude < 225f;
    }

    // -- the pieces -------------------------------------------------------------------------------

    private Vector3 Middle(int square)
    {
        return new Vector3(((square >> 3) - 3.5f) * cell, 0f, ((square & 7) - 3.5f) * cell);
    }

    private bool Fits(int man, int what)
    {
        return _first[man] == what || (_first[man] & 7) == 1 && what == (_first[man] & 8) + (game == BoardRules.Chess ? BoardRules.Queen : BoardRules.Crowned);
    }

    /// <summary>Finds a piece for every square that should have one, and sends them there.</summary>
    private void Settle(bool atOnce)
    {
        int before = 0, after = 0;
        bool moved = false;
        for (int s = 0; s < 64; s++) _man[s] = -1;
        for (int i = 0; i < _count; i++)
        {
            int s = _on[i];
            if (s < 0) continue;
            before++;
            if (_b[s] == _is[i]) _man[s] = i;
            else _on[i] = -2;
        }
        for (int s = 0; s < 64; s++)
        {
            if (_b[s] == 0) continue;
            after++;
            if (_man[s] >= 0) continue;
            // The nearest that has just left its own; failing that, one from beside the board.
            float best = 999f;
            int found = -1;
            for (int i = 0; i < _count; i++)
            {
                if (_on[i] >= 0 || !Fits(i, _b[s])) continue;
                float cost = (men[i].localPosition - Middle(s)).magnitude + (_on[i] == -1 ? 10f : 0f) + (_first[i] == _b[s] ? 0f : 1f);
                if (cost >= best) continue;
                best = cost;
                found = i;
            }
            if (found < 0) continue;
            moved = true;
            _man[s] = found;
            _on[found] = s;
            _is[found] = _b[s];
            skins[found].sharedMesh = _first[found] == _b[s] ? _plain[found] : crowned[_b[s] >> 3];
        }
        for (int i = 0; i < _count; i++)
        {
            if (_on[i] != -2) continue;
            _on[i] = -1;
            _is[i] = 0;
            skins[i].sharedMesh = _plain[i];
        }
        if (moved && !atOnce)
        {
            voice.pitch = Random.Range(0.95f, 1.05f);
            voice.PlayOneShot(after < before ? take : down, 0.8f);
            if (_b[BoardRules.Over] != 0 && !_heard) voice.PlayOneShot(end);
        }
        _heard = _b[BoardRules.Over] != 0;
        _checked = game == BoardRules.Chess && BoardRules.Checked(_b, _b[BoardRules.Turn]);
        if (atOnce)
        {
            Glide(true);
            return;
        }
        if (_gliding) return;
        _gliding = true;
        _Glide();
    }

    /// <summary>Runs only while something is on its way.</summary>
    public void _Glide()
    {
        _gliding = Glide(false) || _pinching;
        if (_gliding) SendCustomEventDelayedFrames(nameof(_Glide), 1);
    }

    private bool Glide(bool atOnce)
    {
        bool any = false;
        float step = atOnce ? 99f : Time.deltaTime;
        int up = _b[BoardRules.Lifted] - 1, over = _b[BoardRules.Over], side = _b[BoardRules.Turn];
        for (int i = 0; i < _count; i++)
        {
            Transform man = men[i];
            int s = _on[i];
            Vector3 to = s < 0 ? beside[i] : Middle(s), at = man.localPosition;
            float lean = 0f;
            if (s >= 0 && s == up) to = _pinching ? Finger(_hand) - Vector3.up * 0.05f : to + Vector3.up * 0.05f;
            else if (s >= 0 && game == BoardRules.Chess && (_is[i] & 7) == BoardRules.King && (over == 3 || _is[i] >> 3 == side && _checked))
            {
                // A king in check leans back, and one that has lost lies down.
                lean = over != 0 ? 84f : 13f;
                to.y = over != 0 ? 0.020f : 0.004f;
            }
            if (s >= 0 && s == up && _pinching) at = to;
            else if (at != to)
            {
                float dx = to.x - at.x, dz = to.z - at.z, far = Mathf.Sqrt(dx * dx + dz * dz), go = step * Mathf.Max(0.5f, far * 7f);
                if (far <= go)
                {
                    at.x = to.x;
                    at.z = to.z;
                    at.y = Mathf.MoveTowards(at.y, to.y, step * 0.45f);
                }
                else
                {
                    at.x += dx / far * go;
                    at.z += dz / far * go;
                    // Over the heads of the others.
                    at.y = Mathf.MoveTowards(at.y, to.y + Mathf.Min(0.14f, (far - go) * 1.2f), step * 1.2f);
                }
                if (at != to) any = true;
            }
            man.localPosition = at;
            Quaternion leans = Quaternion.Euler(0f, 0f, i * 2 < _count ? lean : -lean);
            if (man.localRotation == leans) continue;
            man.localRotation = Quaternion.RotateTowards(man.localRotation, leans, step * 160f);
            any = true;
        }
        Vector3 rest = turn.localPosition, mine = rest;
        mine.x = Mathf.Abs(rest.x) * (side == 0 ? -1f : 1f);
        turn.localPosition = Vector3.MoveTowards(rest, mine, step * 2f);
        return any || rest != mine;
    }
}
