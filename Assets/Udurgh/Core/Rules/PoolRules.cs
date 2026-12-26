using UnityEngine;

/// <summary>
/// The pool table: sixteen balls in metres from its middle, x across and z along. Ball 0 is the white one. Everybody
/// works a shot out for themselves from the same start, so it goes in steps of one length whatever the frame rate.
/// The numbers are those of the table in Art/rooms/Commons.py.
/// </summary>
public static class PoolRules
{
    public const int Balls = 16;
    public const float Radius = 0.031f;
    public const float Tick = 0.004f;
    public const float Fastest = 5f;
    /// <summary>Where the cushions stop the middle of a ball.</summary>
    public const float SideAt = 0.7345f - Radius, EndAt = 1.5095f - Radius;
    public const float WhiteAt = -0.84f, RackAt = 0.62f;

    public static void Rack(float[] x, float[] z, float[] vx, float[] vz, bool[] down)
    {
        for (int i = 0; i < Balls; i++)
        {
            vx[i] = 0f;
            vz[i] = 0f;
            down[i] = false;
        }
        x[0] = 0f;
        z[0] = WhiteAt;
        for (int i = 1; i < Balls; i++)
        {
            x[i] = RackX(i);
            z[i] = RackZ(i);
        }
    }

    // Ball i is the i-th in the triangle, from its point.
    private static int Row(int i)
    {
        return i < 2 ? 0 : i < 4 ? 1 : i < 7 ? 2 : i < 11 ? 3 : 4;
    }

    public static float RackX(int i)
    {
        int row = Row(i);
        return (i - 1 - row * (row + 1) / 2 - row * 0.5f) * (2f * Radius + 0.0006f);
    }

    public static float RackZ(int i)
    {
        return RackAt + Row(i) * Radius * 1.7325f;
    }

    /// <summary>
    /// One Tick for all of them. heard: how hard ball met ball, how hard ball met cushion, how many went down, each
    /// added to. False once everything has come to rest.
    /// </summary>
    public static bool Step(float[] x, float[] z, float[] vx, float[] vz, bool[] down, float[] heard)
    {
        bool any = false;
        for (int i = 0; i < Balls; i++)
        {
            if (down[i]) continue;
            float u = vx[i], w = vz[i];
            if (u == 0f && w == 0f) continue;
            any = true;
            float speed = Mathf.Sqrt(u * u + w * w), slower = speed - (0.16f + 0.14f * speed) * Tick;
            if (slower < 0.012f)
            {
                vx[i] = 0f;
                vz[i] = 0f;
                continue;
            }
            u *= slower / speed;
            w *= slower / speed;
            vx[i] = u;
            vz[i] = w;
            float a = x[i] + u * Tick, c = z[i] + w * Tick;
            x[i] = a;
            z[i] = c;
            if (a > SideAt - 0.02f || a < 0.02f - SideAt || c > EndAt - 0.02f || c < 0.02f - EndAt) Edge(x, z, vx, vz, down, heard, i);
            if (down[i]) continue;
            for (int j = 0; j < Balls; j++)
            {
                float dx = x[j] - x[i];
                if (dx > 2f * Radius || dx < -2f * Radius || i == j || down[j]) continue;
                float dz = z[j] - z[i], far = dx * dx + dz * dz;
                if (far >= 4f * Radius * Radius) continue;
                far = Mathf.Sqrt(far);
                if (far < 0.0001f) { dx = 0f; dz = 1f; far = 0.0001f; }
                else { dx /= far; dz /= far; }
                // No ball is ever inside another.
                float apart = (2f * Radius - far) * 0.5f;
                x[i] -= dx * apart;
                z[i] -= dz * apart;
                x[j] += dx * apart;
                z[j] += dz * apart;
                float closing = (vx[i] - vx[j]) * dx + (vz[i] - vz[j]) * dz;
                if (closing <= 0f) continue;
                heard[0] += closing;
                closing *= 0.97f;
                vx[i] -= dx * closing;
                vz[i] -= dz * closing;
                vx[j] += dx * closing;
                vz[j] += dz * closing;
            }
        }
        return any;
    }

    // Everything at the edge is the same four times over, so it is worked out for the quarter where x and z are above 0.
    private static void Edge(float[] x, float[] z, float[] vx, float[] vz, bool[] down, float[] heard, int i)
    {
        float sx = x[i] < 0f ? -1f : 1f, sz = z[i] < 0f ? -1f : 1f, a = x[i] * sx, c = z[i] * sz;
        float hx = a - (c > 0.76f ? 0.755f : 0.825f), hz = c - (c > 0.76f ? 1.53f : 0f);
        if (hx * hx + hz * hz < 0.0052f || a > 0.86f || c > 1.60f)
        {
            down[i] = true;
            vx[i] = 0f;
            vz[i] = 0f;
            heard[2] += 1f;
            return;
        }
        float u = vx[i] * sx, w = vz[i] * sz;
        if (a > SideAt && c > 0.172f && c < 1.402f)
        {
            a = SideAt;
            if (u > 0f)
            {
                heard[1] += u;
                u *= -0.78f;
                w *= 0.97f;
            }
        }
        else if (c > EndAt && a < 0.655f)
        {
            c = EndAt;
            if (w > 0f)
            {
                heard[1] += w;
                w *= -0.78f;
                u *= 0.97f;
            }
        }
        else
        {
            // The cheeks of the pockets: from the nose of a cushion back into the wood.
            float ax, az, bx, bz;
            if (c < 0.76f) { ax = 0.7345f; az = 0.172f; bx = 0.7825f; bz = 0.107f; }
            else if (a - 0.7345f > c - 1.5095f) { ax = 0.7345f; az = 1.402f; bx = 0.7825f; bz = 1.467f; }
            else { ax = 0.655f; az = 1.5095f; bx = 0.72f; bz = 1.5575f; }
            float ex = bx - ax, ez = bz - az, along = Mathf.Clamp01(((a - ax) * ex + (c - az) * ez) / (ex * ex + ez * ez));
            float nx = a - ax - ex * along, nz = c - az - ez * along, far = nx * nx + nz * nz;
            if (far < Radius * Radius && far > 0f)
            {
                far = Mathf.Sqrt(far);
                nx /= far;
                nz /= far;
                a += nx * (Radius - far);
                c += nz * (Radius - far);
                float into = u * nx + w * nz;
                if (into < 0f)
                {
                    heard[1] -= into;
                    u -= 1.7f * into * nx;
                    w -= 1.7f * into * nz;
                }
            }
        }
        x[i] = a * sx;
        z[i] = c * sz;
        vx[i] = u * sx;
        vz[i] = w * sz;
    }

    /// <summary>How far the white ball would roll along (dx, dz), one metre long, before it touched anything.</summary>
    public static float Reach(float[] x, float[] z, bool[] down, float dx, float dz)
    {
        float most = 3.5f;
        if (dx != 0f) most = Mathf.Min(most, ((dx > 0f ? SideAt : -SideAt) - x[0]) / dx);
        if (dz != 0f) most = Mathf.Min(most, ((dz > 0f ? EndAt : -EndAt) - z[0]) / dz);
        for (int i = 1; i < Balls; i++)
        {
            if (down[i]) continue;
            float a = x[i] - x[0], c = z[i] - z[0], along = a * dx + c * dz;
            if (along <= 0f) continue;
            float room = 4f * Radius * Radius - (a * a + c * c - along * along);
            if (room > 0f) most = Mathf.Min(most, along - Mathf.Sqrt(room));
        }
        return Mathf.Max(0f, most);
    }

    /// <summary>A free place for the white ball on its line, once it has been down.</summary>
    public static float Spot(float[] x, float[] z, bool[] down)
    {
        for (int k = 0; k < 20; k++)
        {
            float at = (k % 2 == 0 ? 1f : -1f) * ((k + 1) / 2) * 0.066f;
            bool free = true;
            for (int i = 1; i < Balls; i++)
            {
                float a = x[i] - at, c = z[i] - WhiteAt;
                if (!down[i] && a * a + c * c < 4.1f * Radius * Radius) free = false;
            }
            if (free) return at;
        }
        return 0f;
    }
}
