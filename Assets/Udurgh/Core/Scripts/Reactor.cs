using UdonSharp;
using UnityEngine;
using VRC.Dynamics;
using VRC.SDKBase;

/// <summary>
/// Listens to the VRC Contact Receivers on its object and says what touched it, in VRChat's
/// standard tags, to whatever wants to know. Every client feels every avatar's contacts by itself,
/// so nothing cosmetic needs the network. For things that must agree, listen to
/// <see cref="mineEvent"/>: it is only sent on the client of whoever did it.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Reactor : UdonSharpBehaviour
{
    [Tooltip("Gets anyEvent and mineEvent. It can read at, velocity, speed, kind, tags and byPlayer from here first.")]
    public UdonSharpBehaviour target;
    public string anyEvent = "_Touched";
    public string mineEvent = "";
    public float cooldown = 0.08f;

    [Header("Sound")]
    public AudioSource voice;
    public AudioClip[] clips;
    public float quietest = 0.15f;
    public float pitchSpread = 0.08f;

    [Header("Bits")]
    public ParticleSystem burst;
    public int burstCount = 8;

    [HideInInspector] public Vector3 at;
    [HideInInspector] public Vector3 velocity;
    [HideInInspector] public float speed;
    [HideInInspector] public string kind;
    [HideInInspector] public string[] tags;
    [HideInInspector] public bool byPlayer;

    private float _again;
    private float _blows;
    private int _last;

    public override void OnContactEnter(ContactEnterInfo contactInfo)
    {
        // A hand that gets there first may not make what is in it harmless: a blow counts even while the sound rests.
        bool rests = Time.time < _again;
        bool hurts = !string.IsNullOrEmpty(mineEvent) && Hurts(contactInfo.matchingTags);
        if (rests && (!hurts || Time.time < _blows)) return;
        if (hurts) _blows = Time.time + cooldown;
        if (!rests) _again = Time.time + cooldown;
        at = contactInfo.contactPoint;
        velocity = contactInfo.enterVelocity;
        speed = velocity.magnitude;
        tags = contactInfo.matchingTags;
        kind = tags != null && tags.Length > 0 ? tags[0] : "";
        VRCPlayerApi player = contactInfo.contactSender.player;
        byPlayer = Utilities.IsValid(player);

        if (rests)
        {
            if (target != null) Mine(player);
            return;
        }
        float strength = Mathf.Clamp01(speed / 3f);
        if (byPlayer && player.isLocal && player.IsUserInVR()) Buzz(player, strength);
        if (voice != null && clips != null && clips.Length > 0)
        {
            voice.pitch = 1f + Random.Range(-pitchSpread, pitchSpread);
            // Any but the one just heard: the same recording twice running is what sounds like a machine.
            if (clips.Length > 1) _last = (_last + Random.Range(1, clips.Length)) % clips.Length;
            voice.PlayOneShot(clips[_last], Mathf.Lerp(quietest, 1f, strength));
        }
        if (burst != null)
        {
            burst.transform.position = at;
            burst.Emit(Mathf.CeilToInt(burstCount * (0.4f + strength)));
        }
        if (target == null) return;
        if (!string.IsNullOrEmpty(anyEvent)) target.SendCustomEvent(anyEvent);
        if (!string.IsNullOrEmpty(mineEvent)) Mine(player);
    }

    private void Mine(VRCPlayerApi player)
    {
        // A thing with no player behind it (a pickup, the rain) is whoever's is nearest. The instance master may be in
        // another room, where none of this can be felt.
        if (byPlayer ? player.isLocal : Nearest(at)) target.SendCustomEvent(mineEvent);
    }

    private bool Hurts(string[] with)
    {
        if (with == null) return false;
        foreach (string one in with)
            if (one == "Weapon" || one == "Projectile" || one.StartsWith("Damage")) return true;
        return false;
    }

    private bool Nearest(Vector3 to)
    {
        VRCPlayerApi[] people = new VRCPlayerApi[VRCPlayerApi.GetPlayerCount()];
        VRCPlayerApi.GetPlayers(people);
        VRCPlayerApi best = null;
        float least = 0f;
        foreach (VRCPlayerApi one in people)
        {
            if (!Utilities.IsValid(one)) continue;
            float off = (one.GetPosition() - to).sqrMagnitude;
            if (best != null && off >= least) continue;
            best = one;
            least = off;
        }
        return best != null && best.isLocal;
    }

    /// <summary>The hand that did it feels it.</summary>
    private void Buzz(VRCPlayerApi me, float strength)
    {
        float left = Vector3.Distance(at, me.GetTrackingData(VRCPlayerApi.TrackingDataType.LeftHand).position);
        float right = Vector3.Distance(at, me.GetTrackingData(VRCPlayerApi.TrackingDataType.RightHand).position);
        if (Mathf.Min(left, right) > 0.5f) return;
        me.PlayHapticEventInHand(left < right ? VRC_Pickup.PickupHand.Left : VRC_Pickup.PickupHand.Right, 0.05f, 0.2f + 0.6f * strength, 120f);
    }

    /// <summary>
    /// How bad it was: 0 nothing, 1 something sharp, which goes through and leaves cracks, 2 something blunt, which takes
    /// all of it out. fist: metres a second at which a bare hand counts as blunt, or 0 for never.
    /// </summary>
    public int Blow(float fist)
    {
        // A hammer that lies next to a glass has not hit it. What avatars carry may be no more than a flash that says so.
        bool swung = byPlayer || speed > 0.5f;
        if (swung && Had("DamageBlunt")) return 2;
        if (swung && (Had("DamageSharp") || Had("Projectile") || Had("Damage"))) return 1;
        // A sword that is only being carried past is no blow.
        if (Had("Weapon") && speed > 0.8f) return 1;
        return fist > 0f && speed > fist ? 2 : 0;
    }

    /// <summary>Whether what touched it carried a tag.</summary>
    public bool Had(string wanted)
    {
        if (tags == null) return false;
        foreach (string one in tags)
            if (one == wanted) return true;
        return false;
    }
}
