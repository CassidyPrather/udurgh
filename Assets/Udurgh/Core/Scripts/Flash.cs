using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

/// <summary>Glows where it is touched and fades: a dance floor tile, a jellyfish, a petal, a key.</summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Flash : UdonSharpBehaviour
{
    public Reactor reactor;
    public Renderer skin;
    public int slot;
    [ColorUsage(false, true)] public Color rest = Color.black;
    [ColorUsage(false, true)] public Color lit = Color.white;
    public float fade = 1.2f;

    private float _level;
    private bool _running;
    private MaterialPropertyBlock _block;
    private int _emission;

    private void Start()
    {
        _block = new MaterialPropertyBlock();
        _emission = VRCShader.PropertyToID("_EmissionColor");
    }

    public void _Touched()
    {
        _level = 1f;
        if (_running || _block == null) return;
        _running = true;
        _Step();
    }

    public void _Step()
    {
        _level = Mathf.Max(0f, _level - Time.deltaTime / fade);
        skin.GetPropertyBlock(_block, slot);
        _block.SetColor(_emission, Color.Lerp(rest, lit, _level * _level));
        skin.SetPropertyBlock(_block, slot);
        _running = _level > 0f;
        if (_running) SendCustomEventDelayedFrames(nameof(_Step), 1);
    }
}
