using UdonSharp;
using UnityEngine;
using VRC.SDK3.Persistence;
using VRC.SDKBase;

/// <summary>
/// What each person has set for themselves: whether furniture stops them, whether chairs can be sat in, how loud the
/// rooms are, whether doors stand open and whether they come straight in (the Doorstep reads that for itself). Kept in their PlayerData, so it is the same in every instance. Nobody else
/// is touched by it. Furniture that is off is on the Walkthrough layer: a cup still stands on it, and people pass.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Comforts : UdonSharpBehaviour
{
    public const int Solid = 0, Seats = 1, Hush = 2, Doors = 3, Doorstep = 4;
    private const string Key = "udurgh.comfort.";
    private const int Walkthrough = 17;

    [Tooltip("One of each, in the order above.")]
    public ComfortSwitch[] switches;
    [Tooltip("How many places each has.")]
    public int[] places = { 2, 2, 3, 2, 2 };
    [Tooltip("Where each is for somebody who has never touched it.")]
    public int[] first = { 0, 0, 0, 0, 0 };
    public Portal portal;
    [Tooltip("What is in the way and need not be. WorldTools finds it; the scene is saved with it off.")]
    public GameObject[] furniture;
    public Collider[] seats;
    public AudioSource[] loops;
    [Tooltip("How loud a loop is at each place of Hush.")]
    public float[] levels = { 1f, 0.45f, 0.12f };

    [HideInInspector] public int[] now;
    private float[] _loud;
    private bool _ready;
    // The furniture is a great many things. A few hundred a frame.
    private const int Many = 150;
    private int _layer = Walkthrough;
    private int _at = -1;

    private void Start()
    {
        now = new int[places.Length];
        for (int i = 0; i < now.Length; i++) now[i] = first[i];
        _loud = new float[loops.Length];
        for (int i = 0; i < loops.Length; i++) _loud[i] = loops[i] != null ? loops[i].volume : 0f;
        Show();
    }

    public override void OnPlayerRestored(VRCPlayerApi player)
    {
        if (!Utilities.IsValid(player) || !player.isLocal) return;
        _ready = true;
        for (int i = 0; i < now.Length; i++)
        {
            int kept;
            if (!PlayerData.TryGetInt(player, Key + i, out kept)) continue;
            int to = Mathf.Clamp(kept, 0, places[i] - 1);
            if (to == now[i]) continue;
            now[i] = to;
            Do(i);
        }
        Show();
    }

    public void Flick(int which)
    {
        now[which] = (now[which] + 1) % places[which];
        if (_ready) PlayerData.SetInt(Key + which, now[which]);
        Do(which);
        Show();
    }

    private void Do(int which)
    {
        int to = now[which];
        if (which == Solid)
        {
            _layer = to == 1 ? 0 : Walkthrough;
            bool busy = _at >= 0;
            _at = 0;
            if (!busy) _Move();
        }
        else if (which == Seats)
        {
            foreach (Collider seat in seats)
                if (seat != null) seat.enabled = to == 1;
        }
        else if (which == Hush)
        {
            for (int i = 0; i < loops.Length; i++)
                if (loops[i] != null) loops[i].volume = _loud[i] * levels[to];
        }
        else if (which == Doors) portal.Allow(to == 0);
    }

    public void _Move()
    {
        int end = Mathf.Min(_at + Many, furniture.Length);
        for (int i = _at; i < end; i++)
            if (furniture[i] != null) furniture[i].layer = _layer;
        _at = end;
        if (_at < furniture.Length) SendCustomEventDelayedFrames(nameof(_Move), 1);
        else _at = -1;
    }

    private void Show()
    {
        foreach (ComfortSwitch one in switches)
            if (one != null) one.Look();
    }
}
