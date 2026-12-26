using UnityEngine;

/// <summary>
/// Five small games on one kind of screen: 17 by 12 squares of eight dots, the top row for the score, and things that
/// move over them by the dot. s is the game's own numbers, tiles what is on the squares (picture + 32 * colour; there is
/// one more column than shows, for a world that slides by), things x, y, picture and colour of whatever moves.
/// </summary>
public static class ArcadeRules
{
    public const int CarrotPatrol = 0, MoonHop = 1, Burrow = 2, WishingHour = 3, Heartthrob = 4;
    public const int Wide = 18, High = 12, Tiles = 216, Things = 24;

    // What is in s.
    public const int Score = 0, Lives = 1, Level = 2, Over = 3, Clock = 4, X = 5, Y = 6, VX = 7, VY = 8, Wait = 9;
    public const int A = 10, B = 11, Dir = 12, Chance = 13, Hurt = 14, Heard = 15, More = 16, Size = 40;

    // Pictures. 11 to 20 are the digits. Udurgh/ArcadeDots draws them.
    public const int Rabbit = 1, Heart = 2, Star = 3, Carrot = 4, Moon = 5, Beetle = 6, Shot = 7, Block = 8, Earth = 9, Ball = 10, Digit = 11;
    // Colours.
    public const int Cream = 0, Red = 1, Blue = 2, Gold = 3, Mint = 4, Pink = 5, Orange = 6, Brown = 7;

    // Heard: what there is to hear.
    public const int Tick = 1, Good = 2, Bad = 3;

    public static void Start(int kind, float[] s, float[] tiles, float[] things, float chance)
    {
        for (int i = 0; i < Size; i++) s[i] = 0f;
        s[Lives] = 3f;
        s[Level] = 1f;
        s[Chance] = Mathf.Repeat(chance, 1f);
        Fresh(kind, s, tiles, things);
    }

    /// <summary>x and y from -1 to 1, right and up. pressed: since the last step. held: still down.</summary>
    public static void Step(int kind, float[] s, float[] tiles, float[] things, float dt, float x, float y, bool pressed, bool held)
    {
        if (s[Over] > 0f)
        {
            s[Over] += dt;
            return;
        }
        if (s[Hurt] > 0f)
        {
            s[Hurt] -= dt;
            if (s[Hurt] <= 0f) Again(kind, s, tiles, things);
            return;
        }
        s[Clock] += dt;
        if (Mathf.Abs(x) < 0.2f) x = 0f;
        if (Mathf.Abs(y) < 0.2f) y = 0f;
        if (kind == CarrotPatrol) Patrol(s, tiles, things, dt, x, pressed);
        else if (kind == MoonHop) Hop(s, tiles, things, dt, pressed, held);
        else if (kind == Burrow) Dig(s, tiles, things, dt, x, y, pressed);
        else if (kind == WishingHour) Wish(s, tiles, things, dt, x, pressed);
        else Throb(s, tiles, things, dt, x, pressed);
        Count(s, tiles);
    }

    // A new board, for a new level.
    private static void Fresh(int kind, float[] s, float[] tiles, float[] things)
    {
        for (int i = 0; i < Tiles; i++) tiles[i] = 0f;
        for (int i = 0; i < Things * 4; i++) things[i] = 0f;
        if (kind == CarrotPatrol)
        {
            s[A] = 0f;
            s[B] = Mathf.Min(s[Level] - 1f, 4f) * 4f;
            s[Dir] = 1f;
            for (int i = 4; i < 22; i++) things[i * 4 + 2] = Beetle;
            for (int i = 0; i < 8; i++) tiles[9 * Wide + 2 + i / 2 * 4 + i % 2] = Block + 32f * Mint;
        }
        else if (kind == Burrow)
        {
            for (int row = 1; row < High; row++)
                for (int column = 0; column < 17; column++) tiles[row * Wide + column] = Earth + 32f * Brown;
            for (int i = 0; i < 8; i++) tiles[(3 + (int)(Luck(s) * 9f)) * Wide + i * 2 + (int)(Luck(s) * 2f)] = Carrot + 32f * Orange;
            for (int i = 0; i < 17; i++) tiles[Wide + i] = 0f;
        }
        else if (kind == Heartthrob)
        {
            for (int row = 2; row < 6; row++)
                for (int column = 0; column < 17; column++)
                    tiles[row * Wide + column] = Heart + 32f * (row == 2 ? Red : row == 3 ? Pink : row == 4 ? Gold : Blue);
        }
        else if (kind == WishingHour)
        {
            s[Wait] = 0f;
            tiles[Wide + 16] = Moon + 32f * Gold;
        }
        Again(kind, s, tiles, things);
        Count(s, tiles);
    }

    // The same board after a life is lost.
    private static void Again(int kind, float[] s, float[] tiles, float[] things)
    {
        s[X] = 68f;
        s[Y] = 90f;
        s[VX] = 0f;
        s[VY] = 0f;
        if (kind == CarrotPatrol)
        {
            for (int i = 1; i < 4; i++) things[i * 4 + 2] = 0f;
        }
        else if (kind == MoonHop)
        {
            s[X] = 28f;
            s[Y] = 76f;
            s[A] = 0f;
            s[Dir] = 2f;
            s[VX] = -6f;
            s[Wait] = 1f;
            for (int row = 1; row < High; row++)
                for (int column = 0; column < Wide; column++) tiles[row * Wide + column] = row > 9 ? Earth + 32f * Blue : 0f;
        }
        else if (kind == Burrow)
        {
            s[Y] = 12f;
            s[VX] = 68f;
            s[VY] = 12f;
            s[Wait] = 0f;
            for (int i = 0; i < 4; i++)
            {
                bool there = i < Mathf.Min(1f + s[Level], 4f);
                float at = i % 2 == 0 ? 4f : 132f, deep = i < 2 ? 92f : 60f;
                Put(things, 1 + i, at, deep, there ? Beetle : 0, i % 2 == 0 ? Red : Pink);
                s[More + i * 4] = at;
                s[More + i * 4 + 1] = deep;
                s[More + i * 4 + 2] = 0f;
                s[More + i * 4 + 3] = -1f;
            }
        }
        else if (kind == WishingHour)
        {
            for (int i = 1; i < 9; i++) things[i * 4 + 2] = 0f;
            s[A] = 0.4f;
            s[Dir] = 68f;
        }
        else
        {
            s[A] = 0f;
            for (int i = 0; i < 3; i++) Put(things, 2 + i, 60f + i * 8f, 92f, Block, Cream);
            Put(things, 1, 68f, 85f, Ball, Cream);
        }
        if (kind != Heartthrob) Put(things, 0, s[X], s[Y], Rabbit, Cream);
    }

    private static void Lose(float[] s, float[] things)
    {
        s[Heard] = Bad;
        s[Lives] -= 1f;
        things[3] = Red;
        if (s[Lives] <= 0f) s[Over] = 0.001f;
        else s[Hurt] = 1.1f;
    }

    private static void Win(int kind, float[] s, float[] tiles, float[] things)
    {
        s[Level] += 1f;
        s[Score] += 100f;
        s[Heard] = Good;
        Fresh(kind, s, tiles, things);
    }

    private static void Count(float[] s, float[] tiles)
    {
        Number(tiles, 0, s[Score], Cream);
        for (int i = 0; i < 3; i++) tiles[7 + i] = i < s[Lives] ? Rabbit + 32f * Pink : 0f;
    }

    /// <summary>Five digits in the top row.</summary>
    public static void Number(float[] tiles, int column, float value, int colour)
    {
        int left = Mathf.Clamp((int)value, 0, 99999);
        for (int i = 4; i >= 0; i--)
        {
            tiles[column + i] = Digit + left % 10 + 32f * colour;
            left /= 10;
        }
    }

    private static float Luck(float[] s)
    {
        s[Chance] = Mathf.Repeat(s[Chance] * 157.31f + 0.1731f, 1f);
        return s[Chance];
    }

    private static void Put(float[] things, int i, float x, float y, int picture, int colour)
    {
        things[i * 4] = x;
        things[i * 4 + 1] = y;
        things[i * 4 + 2] = picture;
        things[i * 4 + 3] = colour;
    }

    /// <summary>The square a dot is in, or -1.</summary>
    private static int At(float x, float y)
    {
        if (x < 0f || x >= Wide * 8f || y < 8f || y >= High * 8f) return -1;
        return (int)(y / 8f) * Wide + (int)(x / 8f);
    }

    // -- beetles come down for the carrots -------------------------------------------------------------

    private static void Patrol(float[] s, float[] tiles, float[] things, float dt, float x, bool pressed)
    {
        s[X] = Mathf.Clamp(s[X] + x * 62f * dt, 5f, 131f);
        things[0] = s[X];
        if (pressed && things[6] == 0f)
        {
            Put(things, 1, s[X], 83f, Shot, Gold);
            s[Heard] = Tick;
        }
        if (things[6] != 0f)
        {
            things[5] -= 115f * dt;
            int hit = At(things[4], things[5]);
            if (things[5] < 10f) things[6] = 0f;
            else if (hit >= 0 && tiles[hit] != 0f) things[6] = 0f;
        }

        int alive = 0, pick = (int)(Luck(s) * 18f);
        float least = 999f, most = -999f, low = 0f;
        for (int i = 0; i < 18; i++)
        {
            int k = (i + 4) * 4;
            if (things[k + 2] == 0f) continue;
            alive++;
            float a = s[A] + i % 6 * 15f + 8f, b = s[B] + i / 6 * 12f + 18f;
            if (a < least) least = a;
            if (a > most) most = a;
            if (b > low) low = b;
            things[k] = a;
            things[k + 1] = b;
            things[k + 3] = i < 6 ? Pink : i < 12 ? Red : Gold;
            if (things[6] != 0f && Mathf.Abs(things[4] - a) < 5.5f && Mathf.Abs(things[5] - b) < 6f)
            {
                things[k + 2] = 0f;
                things[6] = 0f;
                s[Score] += 10f * (3 - i / 6);
                s[Heard] = Good;
            }
            else if (i == pick && Luck(s) < dt * (4f + s[Level] * 2f))
            {
                int free = things[10] == 0f ? 2 : things[14] == 0f ? 3 : 0;
                if (free > 0) Put(things, free, a, b + 5f, Shot, Red);
            }
        }
        if (alive == 0)
        {
            Win(CarrotPatrol, s, tiles, things);
            return;
        }
        if (s[Dir] > 0f && most > 130f || s[Dir] < 0f && least < 6f)
        {
            s[Dir] = -s[Dir];
            s[B] += 4f;
        }
        s[A] += s[Dir] * (7f + (18 - alive) * 1.7f) * (0.9f + 0.15f * s[Level]) * dt;
        if (low > 76f)
        {
            s[B] -= 32f;
            Lose(s, things);
            return;
        }
        for (int i = 2; i < 4; i++)
        {
            int k = i * 4;
            if (things[k + 2] == 0f) continue;
            things[k + 1] += (42f + 5f * s[Level]) * dt;
            int hit = At(things[k], things[k + 1]);
            if (things[k + 1] > 95f) things[k + 2] = 0f;
            else if (hit >= 0 && tiles[hit] != 0f)
            {
                // A wall stands two.
                tiles[hit] = tiles[hit] > 32f * Gold + 31f ? Block + 32f * Gold : 0f;
                things[k + 2] = 0f;
            }
            else if (Mathf.Abs(things[k] - s[X]) < 5f && Mathf.Abs(things[k + 1] - 90f) < 6f)
            {
                Lose(s, things);
                return;
            }
        }
    }

    // -- a long way across the moon --------------------------------------------------------------------

    private static void Hop(float[] s, float[] tiles, float[] things, float dt, bool pressed, bool held)
    {
        s[A] += Mathf.Min(24f + 4f * s[Level], 56f) * dt;
        if (s[A] >= 8f)
        {
            s[A] -= 8f;
            Slide(s, tiles);
        }
        int column = (int)((s[X] + s[A]) / 8f), high = 0;
        while (high < 4 && tiles[(High - 1 - high) * Wide + column] % 32f == Earth) high++;
        float ground = high == 0 ? 999f : (High - high) * 8f - 4f;
        bool stands = s[VY] >= 0f && s[Y] >= ground - 0.6f;
        if (stands && s[Y] > ground + 9f || s[Y] > 98f)
        {
            Lose(s, things);
            return;
        }
        if (stands)
        {
            s[Y] = ground;
            s[VY] = 0f;
            s[Wait] = 1f;
            if (pressed)
            {
                s[VY] = -44f;
                s[Heard] = Tick;
            }
        }
        else
        {
            s[VY] += 78f * dt;
            // The rocket is in its boots. It fills up again on the ground.
            bool burns = held && s[Wait] > 0f;
            if (burns)
            {
                s[Wait] -= dt;
                s[VY] = Mathf.Max(s[VY] - 150f * dt, -46f);
            }
            Put(things, 1, s[X], s[Y] + 7f, burns ? Shot : 0, Orange);
        }
        s[Y] = Mathf.Max(s[Y] + s[VY] * dt, 14f);
        if (stands) things[6] = 0f;
        things[1] = s[Y];
        int in_ = At(s[X] + s[A], s[Y]);
        if (in_ < 0) return;
        float met = tiles[in_] % 32f;
        if (met == Star)
        {
            tiles[in_] = 0f;
            s[Score] += 50f;
            s[Heard] = Good;
        }
        else if (met == Beetle) Lose(s, things);
    }

    // The world moves on by a square, and gets a new one at its end. s[VX]: squares to go of a hole, or since the last one.
    private static void Slide(float[] s, float[] tiles)
    {
        for (int row = 1; row < High; row++)
            for (int column = 1; column < Wide; column++) tiles[row * Wide + column - 1] = tiles[row * Wide + column];
        s[Score] += 1f;
        s[B] += 1f;
        if (s[B] % 70f == 0f) s[Level] += 1f;
        float luck = Luck(s);
        int high = (int)s[Dir];
        if (s[VX] > 0f)
        {
            s[VX] -= 1f;
            high = 0;
            if (s[VX] == 0f) s[VX] = -5f;
        }
        else if (s[VX] < 0f) s[VX] += 1f;
        else if (luck < 0.22f) s[VX] = 2f + (int)(luck * 60f) % 3;
        else if (luck < 0.36f) high = Mathf.Min(3, high + 1);
        else if (luck < 0.50f) high = Mathf.Max(1, high - 1);
        if (high > 0) s[Dir] = high;
        for (int row = 1; row < High; row++) tiles[row * Wide + Wide - 1] = row >= High - high ? Earth + 32f * Blue : 0f;
        if (luck > 0.90f && high > 0) tiles[(High - 1 - high) * Wide + Wide - 1] = Beetle + 32f * Red;
        else if (luck > 0.70f) tiles[(3 + (int)(luck * 100f) % 5) * Wide + Wide - 1] = Star + 32f * Gold;
    }

    // -- eight carrots in the ground -------------------------------------------------------------------

    private static void Dig(float[] s, float[] tiles, float[] things, float dt, float x, float y, bool pressed)
    {
        int to = At(s[VX], s[VY]);
        float speed = tiles[to] % 32f == Earth ? 25f : 38f;
        s[X] = Mathf.MoveTowards(s[X], s[VX], speed * dt);
        s[Y] = Mathf.MoveTowards(s[Y], s[VY], speed * dt);
        if (Mathf.Abs(s[X] - s[VX]) + Mathf.Abs(s[Y] - s[VY]) < 4f)
        {
            if (tiles[to] % 32f == Carrot)
            {
                s[Score] += 100f;
                s[Heard] = Good;
                tiles[to] = 0f;
                int left = 0;
                for (int i = 0; i < Tiles; i++)
                    if (tiles[i] % 32f == Carrot) left++;
                if (left == 0)
                {
                    Win(Burrow, s, tiles, things);
                    return;
                }
            }
            else if (tiles[to] != 0f)
            {
                tiles[to] = 0f;
                s[Score] += 1f;
            }
        }
        if (s[X] == s[VX] && s[Y] == s[VY])
        {
            if (Mathf.Abs(x) >= Mathf.Abs(y)) y = 0f;
            else x = 0f;
            if (x != 0f) s[VX] = Mathf.Clamp(s[X] + (x > 0f ? 8f : -8f), 4f, 132f);
            if (y != 0f) s[VY] = Mathf.Clamp(s[Y] - (y > 0f ? 8f : -8f), 12f, 92f);
        }
        things[0] = s[X];
        things[1] = s[Y];

        s[Wait] -= dt;
        bool flings = pressed && s[Wait] <= 0f;
        if (flings)
        {
            s[Wait] = 3f;
            s[Heard] = Tick;
        }
        // Earth in their eyes.
        for (int i = 0; i < 4; i++)
        {
            float far = (3f - s[Wait]) * 60f;
            Put(things, 6 + i, s[X] + (i < 2 ? far : -far) * 0.7f, s[Y] + (i % 2 == 0 ? far : -far) * 0.7f, s[Wait] > 2.6f ? Ball : 0, Orange);
        }
        for (int i = 0; i < 4; i++)
        {
            int k = (1 + i) * 4, m = More + i * 4;
            if (things[k + 2] == 0f) continue;
            float a = things[k], b = things[k + 1], dx = a - s[X], dy = b - s[Y];
            if (flings && dx * dx + dy * dy < 676f) s[m + 2] = 3f;
            things[k + 3] = s[m + 2] > 0f ? Blue : i % 2 == 0 ? Red : Pink;
            if (s[m + 2] > 0f)
            {
                s[m + 2] -= dt;
                continue;
            }
            int on = At(s[m], s[m + 1]);
            float quick = tiles[on] != 0f ? 7f + s[Level] : 19f + 2f * s[Level];
            a = Mathf.MoveTowards(a, s[m], quick * dt);
            b = Mathf.MoveTowards(b, s[m + 1], quick * dt);
            things[k] = a;
            things[k + 1] = b;
            if (a == s[m] && b == s[m + 1])
            {
                float best = 9999f;
                int way = 0, back = (int)s[m + 3];
                for (int w = 0; w < 4; w++)
                {
                    float p = a + (w == 0 ? 8f : w == 1 ? -8f : 0f), q = b + (w == 2 ? 8f : w == 3 ? -8f : 0f);
                    int there = At(p, q);
                    if (there < 0 || p > 134f) continue;
                    float cost = Mathf.Abs(p - s[X]) + Mathf.Abs(q - s[Y]) + (tiles[there] != 0f ? 30f : 0f) + (w == back ? 40f : 0f) + Luck(s) * 24f;
                    if (cost >= best) continue;
                    best = cost;
                    way = w;
                }
                s[m] = a + (way == 0 ? 8f : way == 1 ? -8f : 0f);
                s[m + 1] = b + (way == 2 ? 8f : way == 3 ? -8f : 0f);
                s[m + 3] = way % 2 == 0 ? way + 1 : way - 1;
            }
            if (Mathf.Abs(dx) < 5f && Mathf.Abs(dy) < 5f)
            {
                Lose(s, things);
                return;
            }
        }
    }

    // -- catch every star, and no beetle ---------------------------------------------------------------

    private static void Wish(float[] s, float[] tiles, float[] things, float dt, float x, bool pressed)
    {
        s[X] = Mathf.Clamp(s[X] + x * 82f * dt, 5f, 131f);
        things[0] = s[X];
        // One wish to a level: everything falls slowly for a while.
        if (pressed && tiles[Wide + 16] != 0f)
        {
            tiles[Wide + 16] = 0f;
            s[Wait] = 3f;
            s[Heard] = Tick;
        }
        s[Wait] -= dt;
        float fall = s[Wait] > 0f ? dt * 0.35f : dt;
        s[A] -= fall;
        for (int i = 1; i < 9; i++)
        {
            int k = i * 4;
            bool star = things[k + 2] == Star;
            if (things[k + 2] == 0f)
            {
                if (s[A] > 0f) continue;
                s[A] = Mathf.Max(1.5f - 0.11f * s[Level], 0.55f);
                bool beetle = Luck(s) < 0.28f;
                // Never further from the last one than a rabbit can run.
                float at = s[Dir] + (Luck(s) * 2f - 1f) * 62f;
                if (at < 8f) at = 16f - at;
                if (at > 128f) at = 256f - at;
                if (!beetle) s[Dir] = at;
                Put(things, i, at, 12f, beetle ? Beetle : Star, beetle ? Red : i % 2 == 0 ? Gold : Mint);
                continue;
            }
            things[k + 1] += (30f + 3.5f * s[Level]) * fall;
            if (things[k + 1] > 83f && things[k + 1] < 95f && Mathf.Abs(things[k] - s[X]) < (star ? 10f : 6f))
            {
                things[k + 2] = 0f;
                if (!star)
                {
                    Lose(s, things);
                    return;
                }
                s[B] += 1f;
                s[Score] += 10f * Mathf.Min(1f + (int)(s[B] / 5f), 9f);
                s[Heard] = Good;
                if (s[B] % 12f == 0f)
                {
                    s[Level] += 1f;
                    tiles[Wide + 16] = Moon + 32f * Gold;
                }
            }
            else if (things[k + 1] > 95f)
            {
                things[k + 2] = 0f;
                if (!star) continue;
                Lose(s, things);
                return;
            }
        }
    }

    // -- a ball and sixty-eight hearts -----------------------------------------------------------------

    private static void Throb(float[] s, float[] tiles, float[] things, float dt, float x, bool pressed)
    {
        s[X] = Mathf.Clamp(s[X] + x * 95f * dt, 12f, 124f);
        for (int i = 0; i < 3; i++) things[(2 + i) * 4] = s[X] - 8f + i * 8f;
        if (s[A] == 0f)
        {
            things[4] = s[X];
            things[5] = 85f;
            if (!pressed) return;
            s[A] = 1f;
            s[VX] = Luck(s) < 0.5f ? -0.5f : 0.5f;
            s[VY] = -0.866f;
            s[Heard] = Tick;
        }
        float speed = Mathf.Min(54f + 7f * s[Level], 96f);
        // Two halves, so it never goes through a heart.
        for (int half = 0; half < 2; half++)
        {
            float a = things[4] + s[VX] * speed * dt * 0.5f, b = things[5];
            int hit = Bump(s, tiles, a, b);
            if (hit > 0 || a < 2f || a > 134f)
            {
                s[VX] = -s[VX];
                a = Mathf.Clamp(things[4], 2f, 134f);
            }
            b += s[VY] * speed * dt * 0.5f;
            if (hit != 2 && Bump(s, tiles, a, b) > 0 || b < 10f)
            {
                s[VY] = -s[VY];
                b = Mathf.Max(things[5], 10f);
            }
            if (s[VY] > 0f && b > 86f && b < 93f && Mathf.Abs(a - s[X]) < 14f)
            {
                // Where it meets the bat says where it goes.
                float lean = (a - s[X]) / 14f * 1.05f;
                s[VX] = Mathf.Sin(lean);
                s[VY] = -Mathf.Cos(lean);
                b = 86f;
                s[Heard] = Tick;
            }
            things[4] = a;
            things[5] = b;
        }
        if (things[5] > 99f)
        {
            Lose(s, things);
            return;
        }
        for (int i = 2 * Wide; i < 6 * Wide; i++)
            if (tiles[i] != 0f) return;
        Win(Heartthrob, s, tiles, things);
    }

    private static int Bump(float[] s, float[] tiles, float x, float y)
    {
        int at = At(x, y);
        if (at < 0 || tiles[at] == 0f) return 0;
        tiles[at] = 0f;
        s[Score] += 10f * (7 - at / Wide);
        s[Heard] = Good;
        return 1;
    }
}
