using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// A small round mat that lies where the local player arrives. Pick it up, put it down somewhere else, and
/// that is where they arrive from then on, facing the way they faced. Nobody sees anybody else's.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class HomeToken : UdonSharpBehaviour
{
    public HomeKeeper keeper;
    public AudioSource voice;
    public AudioClip settles;
    public AudioClip refuses;

    // Default and Environment: what people stand on.
    private const int Floors = 1 | 1 << 11;

    public override void OnDrop()
    {
        VRCPlayerApi me = Networking.LocalPlayer;
        if (keeper == null || !Utilities.IsValid(me)) return;
        RaycastHit under;
        bool fits = Physics.Raycast(transform.position + Vector3.up * 0.2f, Vector3.down, out under, 5f, Floors, QueryTriggerInteraction.Ignore)
            && under.normal.y > 0.7f
            // The bit of floor behind a door is not a place.
            && under.collider != null && under.collider.name != "step"
            // Room for somebody to stand up in.
            && !Physics.CheckCapsule(under.point + Vector3.up * 0.45f, under.point + Vector3.up * 1.5f, 0.2f, Floors, QueryTriggerInteraction.Ignore);
        if (fits) keeper.Settle(under.point + Vector3.up * 0.02f, me.GetRotation());
        voice.PlayOneShot(fits ? settles : refuses);
        Lie();
    }

    /// <summary>Goes to where the player arrives.</summary>
    public void Lie()
    {
        Vector3 at = keeper.arrival.position;
        // Beside a doormat, and not on top of it.
        foreach (HomeMat mat in keeper.mats)
            if (mat != null && Vector3.Distance(mat.arrive.position, at) < 0.3f) at += keeper.arrival.right * 0.75f;
        RaycastHit under;
        if (Physics.Raycast(at + Vector3.up * 0.4f, Vector3.down, out under, 1.5f, Floors, QueryTriggerInteraction.Ignore)) at = under.point + Vector3.up * 0.013f;
        transform.SetPositionAndRotation(at, Quaternion.Euler(0f, keeper.arrival.eulerAngles.y, 0f));
    }
}
