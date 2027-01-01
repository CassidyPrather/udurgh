using UdonSharp;
using UnityEngine;
using VRC.SDK3.Rendering;
using VRC.SDKBase;

/// <summary>
/// Makes doors seamless. There is one of these in the world, and it stands in whichever doorway the
/// local player is nearest to: it wakes the room behind, draws it from where the player's eyes would be
/// over there, and moves the player across as their head passes through. Every other doorway shows its
/// baked picture. Two rooms are awake at once and never more. How VRChat's eyes and teleports want to be
/// handled was learnt from aurycat's UdonPortals (MIT).
/// </summary>
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Portal : UdonSharpBehaviour
{
    public RoomDirector director;
    [Tooltip("A bolted room's door is a door that is shut.")]
    public Locks locks;
    [Tooltip("By room: the way in from the commons, and the way out again. The commons has neither.")]
    public Doorway[] ins;
    public Doorway[] outs;
    [Tooltip("Metres from a door at which the room behind it wakes, and at which it sleeps again.")]
    public float opens = 4.5f;
    public float shuts = 6f;
    [Tooltip("Resolution against the screen's.")]
    public float quality = 1f;
    public Renderer pane;
    public Earshot ears;

    [Header("Cameras. They are never enabled; this draws with them when the pane is seen")]
    public Camera left;
    public Camera right;
    [Tooltip("Knows the headset's projection, and draws nothing.")]
    public Camera both;

    // The opening, from the threshold's middle.
    private const float Half = 0.8f;
    private const float Tall = 3.14f;
    // Seconds after the last drawing until its memory is given back.
    private const float Keeps = 20f;

    private VRCPlayerApi _me;
    private bool _vr;
    private bool _draws;
    private bool _may = true;
    private Doorway _door;
    private int _to = -1;
    private Transform _here;
    private Transform _there;
    private bool _before;
    private float _next;
    private float _deaf;
    private float _live;
    private int _width;
    private int _height;
    private RenderTexture _leftView;
    private RenderTexture _rightView;
    private RenderTexture _canvas;
    private bool _holds;
    private float _drew;
    [HideInInspector] public Matrix4x4 leftSees;
    [HideInInspector] public Matrix4x4 rightSees;
    private Material _material;
    private Quaternion _about = Quaternion.Euler(0f, 180f, 0f);

    private void Start()
    {
        _me = Networking.LocalPlayer;
        _vr = Utilities.IsValid(_me) && _me.IsUserInVR();
#if UNITY_ANDROID || UNITY_IOS
        _draws = false;
#else
        _draws = _may;
#endif
        _material = pane.material;
        pane.enabled = false;
        left.enabled = false;
        right.enabled = false;
        both.enabled = false;
        both.cullingMask = 0;
        if (_vr) both.stereoTargetEye = StereoTargetEyeMask.Both;
    }

    private void Update()
    {
        if (!Utilities.IsValid(_me)) return;
        Vector3 head = _me.GetTrackingData(VRCPlayerApi.TrackingDataType.Head).position;
        if (_vr)
        {
            // Teleport locomotion walks the avatar ahead of the eyes. What crosses then is the avatar.
            Vector3 feet = _me.GetPosition();
            float apart = (feet.x - head.x) * (feet.x - head.x) + (feet.z - head.z) * (feet.z - head.z);
            if (apart > 1f) head = feet + Vector3.up * 1.5f;
        }
        if (Time.time >= _next)
        {
            _next = Time.time + 0.15f;
            Choose(head);
            if (_holds && Time.time > _drew + Keeps) LetGo();
        }
        if (_door == null) return;

        if (_live < 1f)
        {
            _live = Mathf.Min(1f, _live + Time.deltaTime * 3f);
            _material.SetFloat("_Live", _live);
        }
        Vector3 at = _here.InverseTransformPoint(head);
        ears.Hear(head, _live * Mathf.Clamp01(1f - (new Vector2(at.x, at.z).magnitude - 0.6f) / (shuts - 0.6f)));
        if (Time.time < _deaf || Shut(_to == 0 ? director.here : _to)) return;
        bool front = at.z < 0f;
        if (_before && !front && Mathf.Abs(at.x) < Half + 0.1f && at.y > -0.3f && at.y < Tall + 0.4f)
        {
            Cross(head);
            return;
        }
        _before = front && at.z > -1.5f;
    }

    /// <summary>From the Comforts: off, every door shows its baked picture, which costs nothing.</summary>
    public void Allow(bool on)
    {
        _may = on;
#if !UNITY_ANDROID && !UNITY_IOS
        _draws = on;
        if (_material != null) pane.enabled = _draws && _door != null;
#endif
    }

    /// <summary>The nearest door of this room that the player is in front of, if one is near.</summary>
    private void Choose(Vector3 head)
    {
        int here = director.here;
        Doorway best = null;
        int to = -1;
        float nearest = shuts;
        if (here == 0)
        {
            for (int i = 1; i < ins.Length; i++)
            {
                Doorway door = ins[i];
                if (door == null || Shut(i)) continue;
                float away = Away(door, head);
                if (away > (door == _door ? shuts : opens) || away >= nearest) continue;
                nearest = away;
                best = door;
                to = i;
            }
        }
        else if (here > 0 && outs[here] != null && !Shut(here) && Away(outs[here], head) < (outs[here] == _door ? shuts : opens))
        {
            best = outs[here];
            to = 0;
        }
        if (best != _door) Stand(best, to, false);
    }

    private bool Shut(int room)
    {
        return locks != null && locks.Shut(room);
    }

    private float Away(Doorway door, Vector3 head)
    {
        Vector3 from = head - door.transform.position;
        if (from.y < -0.5f || from.y > 4f) return 999f;
        if (Vector3.Dot(from, door.transform.forward) > 0.5f) return 999f;
        return Mathf.Sqrt(from.x * from.x + from.z * from.z);
    }

    /// <summary>Stands in a doorway, or in none. through: the player has just come out of it.</summary>
    private void Stand(Doorway door, int to, bool through)
    {
        _door = door;
        _to = to;
        _before = through;
        if (door == null)
        {
            ears.Shut();
            pane.enabled = false;
            director.Peek(-1, Vector3.zero);
            return;
        }
        _here = door.transform;
        _there = door.far;
        pane.transform.SetPositionAndRotation(_here.position, _here.rotation);
        director.Peek(to, _there.position);
        ears.Open(_here, _there, to);
        _live = through ? 1f : 0f;
        _material.SetFloat("_Live", _live);
        _material.SetFloat("_Drawn", 0f);
        pane.enabled = _draws;
    }

    private void Cross(Vector3 head)
    {
        VRCPlayerApi.TrackingData root = _me.GetTrackingData(_vr ? VRCPlayerApi.TrackingDataType.AvatarRoot : VRCPlayerApi.TrackingDataType.Origin);
        float turn = (_there.rotation * _about).eulerAngles.y - _here.eulerAngles.y;
        Quaternion turned = Quaternion.Euler(0f, turn, 0f);
        Vector3 headThere = _there.TransformPoint(_about * _here.InverseTransformPoint(head));
        Vector3 to = headThere + turned * (root.position - head);
        Vector3 velocity = turned * _me.GetVelocity();
        Quaternion facing = Quaternion.Euler(0f, root.rotation.eulerAngles.y + turn, 0f);
        int from = director.here;
        Doorway back = _door.partner;
        if (!_draws && back.voice != null) back.voice.PlayOneShot(back.voice.clip);

        director.Step(_to);
        Stand(back, from, true);
        _me.TeleportTo(to, facing, VRC_SceneDescriptor.SpawnOrientation.AlignPlayerWithSpawnPoint, false);
        _me.SetVelocity(velocity);
        _deaf = Time.time + 0.1f;
        _next = Time.time + 0.5f;
    }

    // Only runs while something that draws can see the pane.
    private void OnWillRenderObject()
    {
        if (_door == null || !_draws) return;
        VRCCameraSettings screen = VRCCameraSettings.ScreenCamera;
        VRCCameraSettings.GetCurrentCamera(out VRCCameraSettings which, out Camera other);
        if (which != screen)
        {
            // Mirrors and photographs get the baked picture.
            _material.SetFloat("_Drawn", 0f);
            return;
        }
        Fit(screen);

        Stands(screen, _here.position, _there.position, _there.rotation * _about * Quaternion.Inverse(_here.rotation));

        // Skies, fog and ambient light belong to the whole scene, so the far room's are lent for the moment.
        director.rooms[_to].Air();
        bool drawn = Draw(left);
        if (_vr)
        {
            if (drawn) VRCGraphics.Blit(_canvas, _leftView);
            if (Draw(right)) VRCGraphics.Blit(_canvas, _rightView);
        }
        director.rooms[director.here].Air();
        _material.SetFloat("_Drawn", 1f);
    }

    /// <summary>
    /// For a Wormhole: draws another room as it would be seen if this place were laid over that one, for the camera that is
    /// drawing now. Says no if that is not the player's own, or there are to be no such drawings. What is drawn is in Seen.
    /// </summary>
    public bool Look(Vector3 here, Vector3 there, Quaternion turn, int room)
    {
        if (!_draws || _door != null) return false;
        VRCCameraSettings screen = VRCCameraSettings.ScreenCamera;
        VRCCameraSettings.GetCurrentCamera(out VRCCameraSettings which, out Camera other);
        if (which != screen) return false;
        Fit(screen);
        Stands(screen, here, there, turn);
        director.rooms[room].Air();
        left.Render();
        if (_vr)
        {
            VRCGraphics.Blit(_canvas, _leftView);
            right.Render();
            VRCGraphics.Blit(_canvas, _rightView);
        }
        director.rooms[director.here].Air();
        leftSees = left.projectionMatrix * left.worldToCameraMatrix;
        rightSees = _vr ? right.projectionMatrix * right.worldToCameraMatrix : leftSees;
        return true;
    }

    public RenderTexture Seen(bool byRight)
    {
        return byRight && _vr ? _rightView : _leftView;
    }

    private void Stands(VRCCameraSettings screen, Vector3 here, Vector3 there, Quaternion turn)
    {
        if (_vr)
        {
            both.aspect = screen.Aspect;
            both.nearClipPlane = screen.NearClipPlane;
            both.farClipPlane = screen.FarClipPlane;
            both.fieldOfView = screen.FieldOfView;
            Aim(left, here, there, turn, VRCCameraSettings.GetEyePosition(Camera.StereoscopicEye.Left), VRCCameraSettings.GetEyeRotation(Camera.StereoscopicEye.Left), screen);
            left.projectionMatrix = both.GetStereoProjectionMatrix(Camera.StereoscopicEye.Left);
            Aim(right, here, there, turn, VRCCameraSettings.GetEyePosition(Camera.StereoscopicEye.Right), VRCCameraSettings.GetEyeRotation(Camera.StereoscopicEye.Right), screen);
            right.projectionMatrix = both.GetStereoProjectionMatrix(Camera.StereoscopicEye.Right);
        }
        else
        {
            Aim(left, here, there, turn, screen.Position, screen.Rotation, screen);
            left.ResetProjectionMatrix();
        }
    }

    private void Aim(Camera eye, Vector3 here, Vector3 there, Quaternion turn, Vector3 at, Quaternion facing, VRCCameraSettings screen)
    {
        eye.transform.SetPositionAndRotation(there + turn * (at - here), turn * facing);
        eye.rect = new Rect(0f, 0f, 1f, 1f);
        eye.aspect = screen.Aspect;
        eye.nearClipPlane = screen.NearClipPlane;
        eye.farClipPlane = screen.FarClipPlane;
        eye.fieldOfView = screen.FieldOfView;
    }

    /// <summary>Draws no more of the screen than the opening covers, and nothing on this side of it. Says whether any of it shows.</summary>
    private bool Draw(Camera eye)
    {
        Matrix4x4 view = eye.worldToCameraMatrix;
        Matrix4x4 lens = eye.projectionMatrix;
        Vector3 threshold = _there.position;
        Vector3 across = _there.right * Half;
        Vector3 up = Vector3.up * Tall;
        Vector3 on = -_there.forward;
        // How far the eye still is from the threshold; under a hand's width nothing can be cut off.
        float before = Vector3.Dot(threshold - eye.transform.position, on);
        if (before > 0.12f)
        {
            Matrix4x4 all = lens * view;
            float x0 = 1f, x1 = -1f, y0 = 1f, y1 = -1f;
            bool whole = false;
            for (int i = 0; i < 4; i++)
            {
                Vector3 corner = threshold + (i % 2 == 0 ? across : -across) + (i < 2 ? up : Vector3.zero);
                Vector4 seen = all * new Vector4(corner.x, corner.y, corner.z, 1f);
                if (seen.w < 0.05f)
                {
                    whole = true;
                    break;
                }
                float x = seen.x / seen.w;
                float y = seen.y / seen.w;
                if (x < x0) x0 = x;
                if (x > x1) x1 = x;
                if (y < y0) y0 = y;
                if (y > y1) y1 = y;
            }
            if (!whole)
            {
                // Whole pixels, or the picture creeps.
                float px0 = Mathf.Max(0f, Mathf.Floor((x0 * 0.5f + 0.5f) * _width) - 1f);
                float px1 = Mathf.Min(_width, Mathf.Ceil((x1 * 0.5f + 0.5f) * _width) + 1f);
                float py0 = Mathf.Max(0f, Mathf.Floor((y0 * 0.5f + 0.5f) * _height) - 1f);
                float py1 = Mathf.Min(_height, Mathf.Ceil((y1 * 0.5f + 0.5f) * _height) + 1f);
                float w = (px1 - px0) / _width;
                float h = (py1 - py0) / _height;
                if (w <= 0f || h <= 0f) return false;
                float cx = (px0 + px1) / _width - 1f;
                float cy = (py0 + py1) / _height - 1f;
                eye.rect = new Rect(px0 / _width, py0 / _height, w, h);
                lens = Matrix4x4.TRS(new Vector3(-cx / w, -cy / h, 0f), Quaternion.identity, new Vector3(1f / w, 1f / h, 1f)) * lens;
                eye.projectionMatrix = lens;
            }
            Vector3 point = view.MultiplyPoint(threshold);
            Vector3 normal = view.MultiplyVector(on).normalized;
            eye.projectionMatrix = eye.CalculateObliqueMatrix(new Vector4(normal.x, normal.y, normal.z, -Vector3.Dot(point, normal)));
        }
        eye.Render();
        return true;
    }

    private void Fit(VRCCameraSettings screen)
    {
        _drew = Time.time;
        // What was let go of comes back by itself when it is drawn to.
        _holds = true;
        int width = Mathf.Max(16, (int)(screen.PixelWidth * quality));
        int height = Mathf.Max(16, (int)(screen.PixelHeight * quality));
        if (width == _width && height == _height && _leftView != null) return;
        _width = width;
        _height = height;
        left.targetTexture = null;
        right.targetTexture = null;
        if (_leftView != _canvas) Drop(_leftView);
        Drop(_rightView);
        Drop(_canvas);
        // What smooths the edges takes ten times as much memory as the picture that comes of it, 300 MB in a headset.
        // So both eyes are drawn on one canvas, one after the other, and only the two pictures are kept.
        _canvas = View(32, Mathf.Clamp(VRCQualitySettings.AntiAliasing, 1, 4));
        left.targetTexture = _canvas;
        _leftView = _canvas;
        if (_vr)
        {
            right.targetTexture = _canvas;
            _leftView = View(0, 1);
            _rightView = View(0, 1);
            _material.SetTexture("_Right", _rightView);
        }
        _material.SetTexture("_Left", _leftView);
    }

    // As bright as the screen, at half of what a mirror takes. The threshold is the near plane and stands askew, which leaves
    // little depth for what is far off: with 24 bits, trees a field away flicker.
    private RenderTexture View(int depth, int smooth)
    {
        RenderTexture view = new RenderTexture(_width, _height, depth, RenderTextureFormat.RGB111110Float);
        view.antiAliasing = smooth;
        return view;
    }

    private void Drop(RenderTexture old)
    {
        if (old == null) return;
        old.Release();
        Destroy(old);
    }

    /// <summary>Nobody has looked through a door for a while. The memory is worth more to the rooms and to people's avatars.</summary>
    private void LetGo()
    {
        _holds = false;
        _canvas.Release();
        if (!_vr) return;
        _leftView.Release();
        _rightView.Release();
    }

    /// <summary>VRChat stops scripts a moment before it fades a leaving player out. A frozen view then is sickening.</summary>
    public override void OnPlayerLeft(VRCPlayerApi player)
    {
        if (!Utilities.IsValid(player) || player.isLocal) pane.enabled = false;
    }
}
