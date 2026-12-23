using UdonSharp;
using UnityEngine;
using VRC.SDK3.Components;

/// <summary>
/// A kettle, a jug: tip it while you hold it and it runs. What runs has its own contact sender, so it
/// puts out candles, wets lamps, fills cups and is felt by avatars, and only while it is running.
/// Everyone works it out from how the thing is held, which is already shared.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Pour : UdonSharpBehaviour
{
    public VRCPickup pickup;
    [Tooltip("The stream and its sender, at the lip.")]
    public GameObject stream;
    public ParticleSystem drops;
    public AudioSource voice;
    [Tooltip("Runs when the lip points this far below the horizon, as a sine.")]
    public float tips = 0.15f;
    [Tooltip("From the middle of the thing to its lip, in its own space.")]
    public Vector3 lip = Vector3.forward;

    private bool _runs;

    private void Start()
    {
        stream.SetActive(false);
    }

    private void Update()
    {
        bool runs = (pickup.IsHeld || _runs) && transform.TransformDirection(lip).y < -tips;
        if (runs)
        {
            // It falls straight down whichever way the lip is pointing.
            stream.transform.rotation = Quaternion.identity;
            if (Time.frameCount % 2 == 0) drops.Emit(2);
        }
        if (runs == _runs) return;
        _runs = runs;
        stream.SetActive(runs);
        if (voice == null) return;
        if (runs) voice.Play();
        else voice.Stop();
    }
}
