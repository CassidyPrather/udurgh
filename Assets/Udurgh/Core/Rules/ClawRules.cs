using UnityEngine;

/// <summary>The claw machine: where its claw is, by the seconds since the button, and whether it has hold of anything. No luck in it.</summary>
public static class ClawRules
{
    /// <summary>How far the claw can go, from the middle of the glass.</summary>
    public const float WideX = 0.42f, WideZ = 0.29f;
    /// <summary>Over the hole, where it lets go.</summary>
    public const float HoleX = -0.38f, HoleZ = 0.27f;
    public const float Shut = 2.2f, Risen = 3.9f, There = 5.4f, Done = 6.6f;

    /// <summary>0 at the top, 1 at the bottom.</summary>
    public static float Down(float t)
    {
        if (t < 0.2f || t > Risen) return 0f;
        return t < 1.8f ? Smooth((t - 0.2f) / 1.6f) : t < Shut ? 1f : 1f - Smooth((t - Shut) / (Risen - Shut));
    }

    /// <summary>0 shut, 1 wide open.</summary>
    public static float Open(float t)
    {
        if (t < 0f) return 0.45f;
        if (t < 1.8f) return Mathf.Lerp(0.45f, 1f, t * 3f);
        if (t < There) return 1f - Mathf.Clamp01((t - 1.8f) / (Shut - 1.8f));
        return t < Done - 0.4f ? Mathf.Clamp01((t - There) * 5f) : 0.45f;
    }

    /// <summary>0 where it went down, 1 over the hole.</summary>
    public static float Across(float t)
    {
        return Smooth((t - Risen) / (There - 0.1f - Risen));
    }

    /// <summary>For a claw this far from the middle of a rabbit: when it lets go of it, in seconds, or 0 for never having had it.</summary>
    public static float Holds(float off)
    {
        if (off < 0.045f) return There + 0.05f;
        // Only by an ear.
        return off < 0.085f ? Mathf.Lerp(Risen, Shut + 0.4f, (off - 0.045f) / 0.04f) : 0f;
    }

    private static float Smooth(float k)
    {
        k = Mathf.Clamp01(k);
        return k * k * (3f - 2f * k);
    }
}
