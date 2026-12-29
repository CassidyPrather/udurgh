using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>
/// Still water. Whatever dips into it leaves a ring: hands, feet, thrown things. Rings go to the
/// water's material (Udurgh/Water) as points and start times, eight at once, oldest first out. Give the object a sender
/// with Water and Wet as well, and the water wets whoever is in it.
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Ripples : UdonSharpBehaviour
{
    public Reactor reactor;
    [Tooltip("Of a wide water, which listens in patches. See Shallows.")]
    public Reactor[] patches;
    public Renderer water;
    [Tooltip("Rings a second that fall by themselves, for rain. 0 for none.")]
    public float rain;
    public Vector2 rainSize = new Vector2(4f, 4f);

    private Vector4[] _rings;
    private int _next;
    private int _ringsId;
    private MaterialPropertyBlock _block;

    private void Start()
    {
        _rings = new Vector4[8];
        for (int i = 0; i < _rings.Length; i++) _rings[i] = new Vector4(0f, 0f, -100f, 0f);
        _ringsId = VRCShader.PropertyToID("_Rings");
        _block = new MaterialPropertyBlock();
        Tell();
    }

    private void OnEnable()
    {
        if (rain > 0f) SendCustomEventDelayedSeconds(nameof(_Drop), 1f / rain);
    }

    public void _Touched()
    {
        Ring(reactor.at, Mathf.Clamp(reactor.speed * 0.4f, 0.25f, 1f));
    }

    public void _Touched0() { From(patches[0]); }

    public void _Touched1() { From(patches[1]); }

    public void _Touched2() { From(patches[2]); }

    private void From(Reactor patch)
    {
        Ring(patch.at, Mathf.Clamp(patch.speed * 0.4f, 0.25f, 1f));
    }

    public void _Drop()
    {
        if (!gameObject.activeInHierarchy || rain <= 0f) return;
        Vector3 local = new Vector3(Random.Range(-0.5f, 0.5f) * rainSize.x, 0f, Random.Range(-0.5f, 0.5f) * rainSize.y);
        Ring(water.transform.position + water.transform.rotation * local, Random.Range(0.15f, 0.35f));
        SendCustomEventDelayedSeconds(nameof(_Drop), Random.Range(0.5f, 1.5f) / rain);
    }

    public void Ring(Vector3 at, float strength)
    {
        if (_rings == null) return;
        _rings[_next] = new Vector4(at.x, at.z, Time.timeSinceLevelLoad, strength);
        _next = (_next + 1) % _rings.Length;
        Tell();
    }

    private void Tell()
    {
        water.GetPropertyBlock(_block);
        _block.SetVectorArray(_ringsId, _rings);
        water.SetPropertyBlock(_block);
    }
}
