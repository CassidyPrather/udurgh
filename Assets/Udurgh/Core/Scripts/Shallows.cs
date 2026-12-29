using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// A contact is never wider than 6 m, and a lake is. So a wide water listens in patches that go along with whoever is there:
/// one with the local player, one with what they last had in their hand, which they may throw in, and one with whoever else
/// is nearest. On the water itself, so that it rests while the room does.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Shallows : UdonSharpBehaviour
{
    [Tooltip("With the local player.")]
    public Transform[] mine;
    public Transform thing;
    public Transform other;
    [Tooltip("The middle of the water, in its own axes, and how far from there the middle of a patch may go.")]
    public Vector3 middle;
    public Vector2 slack;
    [Tooltip("How wide a patch is.")]
    public Vector2 patch = new Vector2(6f, 6f);

    private const float Every = 0.2f;

    private bool _going;
    private Transform _held;
    private VRCPlayerApi[] _people;

    private void OnEnable()
    {
        if (_going) return;
        _going = true;
        SendCustomEventDelayedSeconds(nameof(_Look), Every);
    }

    public void _Look()
    {
        if (!gameObject.activeInHierarchy)
        {
            _going = false;
            return;
        }
        SendCustomEventDelayedSeconds(nameof(_Look), Every);
        VRCPlayerApi me = Networking.LocalPlayer;
        if (!Utilities.IsValid(me)) return;
        Vector3 at = Over(me.GetPosition());
        foreach (Transform one in mine) one.position = transform.TransformPoint(at);

        VRC_Pickup held = me.GetPickupInHand(VRC_Pickup.PickupHand.Right);
        if (held == null) held = me.GetPickupInHand(VRC_Pickup.PickupHand.Left);
        if (held != null) _held = held.transform;
        if (thing != null) Beside(thing, at, _held != null, _held != null ? _held.position : Vector3.zero);

        if (other == null) return;
        int many = VRCPlayerApi.GetPlayerCount();
        if (_people == null || _people.Length < many) _people = new VRCPlayerApi[Mathf.Max(many, 40)];
        VRCPlayerApi.GetPlayers(_people);
        Vector3 here = me.GetPosition(), best = Vector3.zero;
        float least = 60f * 60f;
        bool found = false;
        for (int i = 0; i < many; i++)
        {
            VRCPlayerApi one = _people[i];
            if (!Utilities.IsValid(one) || one.isLocal) continue;
            Vector3 there = one.GetPosition();
            Vector3 local = transform.InverseTransformPoint(there) - at;
            // Whoever is within my patch is heard there already.
            if (Mathf.Abs(local.x) < patch.x / 2f && Mathf.Abs(local.z) < patch.y / 2f) continue;
            float off = (there - here).sqrMagnitude;
            if (off >= least) continue;
            least = off;
            best = there;
            found = true;
        }
        Beside(other, at, found, best);
    }

    /// <summary>The place for a patch over something, in the water's own axes.</summary>
    private Vector3 Over(Vector3 what)
    {
        Vector3 at = transform.InverseTransformPoint(what) - middle;
        return middle + new Vector3(Mathf.Clamp(at.x, -slack.x, slack.x), 0f, Mathf.Clamp(at.z, -slack.y, slack.y));
    }

    /// <summary>Two patches never overlap, or one foot would splash twice.</summary>
    private void Beside(Transform one, Vector3 mineAt, bool there, Vector3 what)
    {
        Vector3 at = Over(what), by = at - mineAt, local = transform.InverseTransformPoint(what) - mineAt;
        if (!there || (Mathf.Abs(local.x) < patch.x / 2f && Mathf.Abs(local.z) < patch.y / 2f))
        {
            one.position = transform.TransformPoint(middle) + Vector3.down * 40f;
            return;
        }
        if (Mathf.Abs(by.x) < patch.x && Mathf.Abs(by.z) < patch.y)
        {
            if (Mathf.Abs(local.x) / patch.x > Mathf.Abs(local.z) / patch.y) at.x = mineAt.x + Mathf.Sign(by.x) * patch.x;
            else at.z = mineAt.z + Mathf.Sign(by.z) * patch.y;
        }
        one.position = transform.TransformPoint(at);
    }
}
