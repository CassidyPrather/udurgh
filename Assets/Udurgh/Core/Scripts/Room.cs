using UdonSharp;
using UnityEngine;
using VRC.SDK3.Dynamics.Contact.Components;
using VRC.SDKBase;

/// <summary>
/// One pocket room. The object it sits on is the room's origin: the middle of its doorway at floor
/// height, with +Z leading in. Everything drawn hangs under <see cref="visual"/>, which is switched
/// off while the local player is elsewhere; anything synced belongs outside it, under Logic.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Room : UdonSharpBehaviour
{
    [Tooltip("Folder name under Assets/Udurgh/Rooms. Saved in people's PlayerData, so do not rename it.")]
    public string id;
    [Tooltip("Everything that is only worth drawing while somebody is in here.")]
    public GameObject visual;
    [Tooltip("More of the same, from elsewhere: what the world hangs on the commons, such as the porches.")]
    public GameObject[] also;
    [Tooltip("Where people land when this room is their home and they never picked a spot.")]
    public Transform spawn;
    [Tooltip("The box the room fills, in the room's own space. The doorway's window is cut from it too.")]
    public Vector3 boundsCenter = new Vector3(0f, 2f, 5f);
    public Vector3 boundsSize = new Vector3(10f, 4f, 10f);

    [Tooltip("Nobody's home, and nobody but the local player is ever in it. See Doorstep.cs.")]
    public bool alone;

    [Header("What is outside Visual because it is synced. Filled in when the world is put together")]
    public Renderer[] props;
    public VRCContactReceiver[] ears;
    public VRCContactSender[] mouths;

    [Header("Air")]
    public Material sky;
    public Color ambient = new Color(0.2f, 0.2f, 0.25f);
    public bool fog;
    public Color fogColor = Color.black;
    public float fogDensity = 0.02f;

    [Header("Told _RoomEntered and _RoomLeft, for the local player only")]
    public UdonSharpBehaviour[] listeners;

    public bool Contains(Vector3 world)
    {
        Vector3 p = transform.InverseTransformPoint(world) - boundsCenter;
        return Mathf.Abs(p.x) <= boundsSize.x * 0.5f + 0.5f
            && Mathf.Abs(p.y) <= boundsSize.y * 0.5f + 1.5f
            && Mathf.Abs(p.z) <= boundsSize.z * 0.5f + 0.5f;
    }

    /// <summary>Whether a point is where people end up who have gone over the edge of this room.</summary>
    public bool Under(Vector3 world)
    {
        Vector3 p = transform.InverseTransformPoint(world) - boundsCenter;
        return p.y < -boundsSize.y * 0.5f - 0.5f
            && Mathf.Abs(p.x) <= boundsSize.x * 0.5f + 10f
            && Mathf.Abs(p.z) <= boundsSize.z * 0.5f + 10f;
    }

    public void Show(bool on)
    {
        if (visual != null && visual.activeSelf != on) visual.SetActive(on);
        if (also != null)
            foreach (GameObject more in also)
                if (more != null) more.SetActive(on);
        // A contact costs the same whether or not anybody is near it.
        foreach (VRCContactReceiver ear in ears)
            if (ear != null) ear.enabled = on;
        foreach (VRCContactSender mouth in mouths)
            if (mouth != null) mouth.enabled = on;
        foreach (Renderer prop in props)
            if (prop != null) prop.enabled = on;
        if (listeners == null) return;
        string message = on ? "_RoomEntered" : "_RoomLeft";
        foreach (UdonSharpBehaviour listener in listeners)
            if (listener != null) listener.SendCustomEvent(message);
    }

    public void Air()
    {
        if (sky != null) RenderSettings.skybox = sky;
        RenderSettings.ambientLight = ambient;
        // Always on, and as thin as nothing where a room has none: Unity leaves fog out of the shaders of a world
        // that was saved with it off, and then no room has any.
        RenderSettings.fog = true;
        RenderSettings.fogColor = fogColor;
        RenderSettings.fogDensity = fog ? fogDensity : 0f;
    }
}
