using System;
using System.Linq;
using NUnit.Framework;

/// <summary>The games on the tables and in the machines, played without Unity: scripts/test.sh.</summary>
public class GameTests
{
    // -- chess ----------------------------------------------------------------------------------------
    // Files run from h at column 0 to a at column 7, because side 0 looks along +x and has h1 at its right hand.

    private static int At(string name) => (name[1] - '1') * 8 + 7 - (name[0] - 'a');

    private static int[] New(int game)
    {
        var b = new int[BoardRules.Size];
        BoardRules.Set(game, b);
        return b;
    }

    private static int[] Empty(int turn, params (string at, int what)[] men)
    {
        var b = new int[BoardRules.Size];
        foreach (var (at, what) in men) b[At(at)] = what;
        b[BoardRules.Turn] = turn;
        return b;
    }

    private static void Go(int[] b, string moves)
    {
        foreach (string m in moves.Split(' '))
        {
            int from = At(m.Substring(0, 2)), to = At(m.Substring(2, 2));
            Assert.IsTrue(BoardRules.May(BoardRules.Chess, b, from, to), m);
            BoardRules.Play(BoardRules.Chess, b, from, to);
        }
    }

    private static bool May(int[] b, string m) => BoardRules.May(BoardRules.Chess, b, At(m.Substring(0, 2)), At(m.Substring(2, 2)));

    private static long Count(int game, int[] b, int deep)
    {
        if (deep == 0) return 1;
        long n = 0;
        for (int from = 0; from < 64; from++)
            for (int to = 0; to < 64; to++)
                if (BoardRules.May(game, b, from, to))
                {
                    var next = (int[])b.Clone();
                    BoardRules.Play(game, next, from, to);
                    n += Count(game, next, deep - 1);
                }
        return n;
    }

    [Test]
    public void ChessHasAsManyGamesAsItShould()
    {
        // The published counts of positions after so many moves.
        Assert.AreEqual(20, Count(BoardRules.Chess, New(BoardRules.Chess), 1));
        Assert.AreEqual(400, Count(BoardRules.Chess, New(BoardRules.Chess), 2));
        Assert.AreEqual(8902, Count(BoardRules.Chess, New(BoardRules.Chess), 3));
        Assert.AreEqual(197281, Count(BoardRules.Chess, New(BoardRules.Chess), 4));
    }

    [Test]
    public void ChessKnowsPinsCastlingAndPassingPawns()
    {
        // "Kiwipete", which has some of everything: 48, then 2039.
        const string rows = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R";
        var b = new int[BoardRules.Size];
        string[] lines = rows.Split('/');
        for (int i = 0; i < 8; i++)
        {
            int file = 0;
            foreach (char c in lines[i])
            {
                if (char.IsDigit(c)) { file += c - '0'; continue; }
                b[(7 - i) * 8 + 7 - file] = "pnbrqk".IndexOf(char.ToLower(c)) + 1 + (char.IsLower(c) ? 8 : 0);
                file++;
            }
        }
        b[BoardRules.Rights] = 15;
        Assert.AreEqual(48, Count(BoardRules.Chess, b, 1));
        Assert.AreEqual(2039, Count(BoardRules.Chess, b, 2));
        Assert.AreEqual(97862, Count(BoardRules.Chess, b, 3));
    }

    [Test]
    public void ChessEnds()
    {
        int[] b = New(BoardRules.Chess);
        Go(b, "f2f3 e7e5 g2g4 d8h4");
        Assert.AreEqual(2, b[BoardRules.Over], "fool's mate");
        Assert.IsFalse(May(b, "e2e4"));

        b = New(BoardRules.Chess);
        Go(b, "e2e4 e7e5 f1c4 b8c6 d1h5 g8f6 h5f7");
        Assert.AreEqual(1, b[BoardRules.Over], "scholar's mate");

        b = Empty(0, ("f7", 6), ("g5", 5), ("h8", 14));
        Go(b, "g5g6");
        Assert.AreEqual(3, b[BoardRules.Over], "stalemate");

        b = Empty(0, ("e1", 6), ("d2", 2), ("e3", 9), ("e8", 14));
        Go(b, "e1e2 e3d2 e2d2");
        Assert.AreEqual(3, b[BoardRules.Over], "two kings");
    }

    [Test]
    public void ChessCastlesPassesAndCrowns()
    {
        int[] b = New(BoardRules.Chess);
        Go(b, "e2e4 a7a6 e4e5 d7d5 e5d6");
        Assert.AreEqual(0, b[At("d5")], "taken in passing");
        Go(b, "h7h6 g1f3 h6h5 f1e2 h5h4 e1g1");
        Assert.AreEqual(BoardRules.Rook, b[At("f1")]);
        Assert.AreEqual(BoardRules.King, b[At("g1")]);
        Assert.AreEqual(0, b[At("h1")]);

        b = Empty(0, ("e1", 6), ("b7", 1), ("e8", 14));
        Go(b, "b7b8");
        Assert.AreEqual(BoardRules.Queen, b[At("b8")]);
        Assert.IsTrue(BoardRules.Checked(b, 1));
    }

    // -- draughts --------------------------------------------------------------------------------------

    [Test]
    public void DraughtsHasAsManyGamesAsItShould()
    {
        // The published counts, in which a man's jumps in one turn are one move. Here they are several, which
        // makes no difference until somebody jumps twice.
        long[] counts = { 7, 49, 302, 1469, 7361 };
        for (int i = 0; i < counts.Length; i++) Assert.AreEqual(counts[i], Count(BoardRules.Draughts, New(BoardRules.Draughts), i + 1));
    }

    [Test]
    public void DraughtsMakesYouTakeAndGoOn()
    {
        var b = new int[BoardRules.Size];
        b[2 * 8 + 1] = 1;
        b[2 * 8 + 5] = 1;
        b[3 * 8 + 2] = 9;
        b[5 * 8 + 4] = 9;
        b[7 * 8 + 0] = 9;
        Assert.IsFalse(BoardRules.May(BoardRules.Draughts, b, 21, 30), "it has to take");
        Assert.IsTrue(BoardRules.May(BoardRules.Draughts, b, 17, 35));
        Assert.IsTrue(BoardRules.Play(BoardRules.Draughts, b, 17, 35));
        Assert.AreEqual(0, b[26]);
        Assert.AreEqual(0, b[BoardRules.Turn], "and go on");
        Assert.IsFalse(BoardRules.May(BoardRules.Draughts, b, 21, 30), "with the same man");
        BoardRules.Play(BoardRules.Draughts, b, 35, 53);
        Assert.AreEqual(1, b[BoardRules.Turn]);
        BoardRules.Play(BoardRules.Draughts, b, 56, 49);
        BoardRules.Play(BoardRules.Draughts, b, 53, 62);
        Assert.AreEqual(2, b[62], "crowned");
    }

    [Test]
    public void DraughtsAlwaysEndsOrGoesOn()
    {
        var luck = new Random(3);
        int ended = 0;
        for (int game = 0; game < 60; game++)
        {
            int[] b = New(BoardRules.Draughts);
            for (int turn = 0; turn < 400 && b[BoardRules.Over] == 0; turn++)
            {
                var all = (from f in Enumerable.Range(0, 64) from t in Enumerable.Range(0, 64) where BoardRules.May(BoardRules.Draughts, b, f, t) select (f, t)).ToArray();
                Assert.IsNotEmpty(all);
                var (from, to) = all[luck.Next(all.Length)];
                BoardRules.Play(BoardRules.Draughts, b, from, to);
            }
            if (b[BoardRules.Over] != 0) ended++;
        }
        Assert.Greater(ended, 40);
    }

    // -- pool ------------------------------------------------------------------------------------------

    private class Table
    {
        public readonly float[] X = new float[16], Z = new float[16], U = new float[16], W = new float[16], Heard = new float[3];
        public readonly bool[] Down = new bool[16];

        public Table() => PoolRules.Rack(X, Z, U, W, Down);

        public int Run(float u, float w)
        {
            U[0] = u;
            W[0] = w;
            int n = 0;
            while (PoolRules.Step(X, Z, U, W, Down, Heard))
            {
                for (int i = 0; i < 16; i++)
                    Assert.IsTrue(Down[i] || Math.Abs(X[i]) < 0.87f && Math.Abs(Z[i]) < 1.61f, $"ball {i} left the table at {X[i]}, {Z[i]}");
                Assert.Less(++n, 250 * 40, "it never stops");
            }
            return n;
        }

        public void Alone()
        {
            for (int i = 1; i < 16; i++) Down[i] = true;
        }
    }

    [Test]
    public void PoolBreaks()
    {
        var t = new Table();
        t.Run(0.02f, PoolRules.Fastest);
        int moved = Enumerable.Range(1, 15).Count(i => t.Down[i] || Math.Abs(t.X[i] - PoolRules.RackX(i)) + Math.Abs(t.Z[i] - PoolRules.RackZ(i)) > 0.05f);
        Assert.Greater(moved, 9);
        for (int i = 0; i < 16; i++)
            for (int j = 0; j < i; j++)
                if (!t.Down[i] && !t.Down[j])
                    Assert.Greater(Math.Sqrt(Math.Pow(t.X[i] - t.X[j], 2) + Math.Pow(t.Z[i] - t.Z[j], 2)), 2 * PoolRules.Radius - 0.004f, $"{i} is in {j}");
    }

    [Test]
    public void PoolKeepsItsBallsWhateverYouDo()
    {
        var luck = new Random(5);
        int potted = 0;
        for (int game = 0; game < 25; game++)
        {
            var t = new Table();
            for (int shot = 0; shot < 25; shot++)
            {
                double a = luck.NextDouble() * Math.PI * 2, v = 0.4 + luck.NextDouble() * 4.6;
                t.Run((float)(Math.Sin(a) * v), (float)(Math.Cos(a) * v));
                if (!t.Down[0]) continue;
                t.Down[0] = false;
                t.X[0] = PoolRules.Spot(t.X, t.Z, t.Down);
                t.Z[0] = PoolRules.WhiteAt;
            }
            potted += t.Down.Count(d => d);
        }
        Assert.Greater(potted, 25);
    }

    [Test]
    public void PoolPotsWhatIsAimedAtAPocket()
    {
        foreach (var (x, z) in new[] { (0.755f, 1.53f), (-0.755f, 1.53f), (0.755f, -1.53f), (-0.755f, -1.53f), (0.825f, 0f), (-0.825f, 0f) })
        {
            var t = new Table();
            t.Alone();
            t.X[0] = 0.1f;
            t.Z[0] = 0.05f;
            float dx = x - t.X[0], dz = z - t.Z[0], far = (float)Math.Sqrt(dx * dx + dz * dz);
            t.Run(dx / far * 2.5f, dz / far * 2.5f);
            Assert.IsTrue(t.Down[0], $"the pocket at {x}, {z}");
        }
    }

    [Test]
    public void PoolComesBackOffTheCushion()
    {
        var t = new Table();
        t.Alone();
        t.X[0] = 0;
        t.Z[0] = 0.7f;
        t.Run(1.5f, 0);
        Assert.IsFalse(t.Down[0]);
        Assert.AreEqual(0.7f, t.Z[0], 0.001f);
        Assert.Greater(t.Heard[1], 0.5f);
    }

    [Test]
    public void PoolReachStopsAtTheFirstBall()
    {
        var t = new Table();
        Assert.AreEqual(PoolRules.RackZ(1) - PoolRules.WhiteAt - 2 * PoolRules.Radius, PoolRules.Reach(t.X, t.Z, t.Down, 0, 1), 0.001f);
        Assert.AreEqual(PoolRules.SideAt, PoolRules.Reach(t.X, t.Z, t.Down, 1, 0), 0.001f);
    }

    // -- darts, and the claw ---------------------------------------------------------------------------

    [Test]
    public void DartsAreWorthWhatTheBoardSays()
    {
        Assert.AreEqual(50, DartRules.Score(0, 0));
        Assert.AreEqual(25, DartRules.Score(0.01f, 0));
        Assert.AreEqual(60, DartRules.Score(0, 0.103f));
        Assert.AreEqual(40, DartRules.Score(0, 0.166f));
        Assert.AreEqual(20, DartRules.Score(0, 0.13f));
        Assert.AreEqual(6, DartRules.Score(0.13f, 0));
        Assert.AreEqual(3, DartRules.Score(0, -0.13f));
        Assert.AreEqual(11, DartRules.Score(-0.13f, 0));
        Assert.AreEqual(5, DartRules.Score(-0.04f, 0.12f));
        Assert.AreEqual(1, DartRules.Score(0.04f, 0.12f));
        Assert.AreEqual(0, DartRules.Score(0.13f, 0.13f));
        Assert.AreEqual(210, Enumerable.Range(0, 20).Sum(DartRules.Number));
        Assert.AreEqual(0, DartRules.Left(40, 40));
        Assert.AreEqual(40, DartRules.Left(40, 41));
    }

    [Test]
    public void TheClawKeepsWhatIsUnderIt()
    {
        Assert.Greater(ClawRules.Holds(0.01f), ClawRules.There);
        Assert.Less(ClawRules.Holds(0.06f), ClawRules.Risen);
        Assert.Greater(ClawRules.Holds(0.06f), ClawRules.Shut);
        Assert.AreEqual(0, ClawRules.Holds(0.2f));
        Assert.AreEqual(1, ClawRules.Down(2f));
        Assert.AreEqual(0, ClawRules.Down(ClawRules.There));
        Assert.AreEqual(1, ClawRules.Across(ClawRules.There));
        Assert.AreEqual(0, ClawRules.Across(ClawRules.Risen));
        for (float t = 0; t < ClawRules.Done; t += 0.01f) Assert.AreEqual(ClawRules.Down(t), ClawRules.Down(t + 0.01f), 0.03f);
    }

    // -- the machines ----------------------------------------------------------------------------------

    private class Machine
    {
        public readonly float[] S = new float[ArcadeRules.Size], Tiles = new float[ArcadeRules.Tiles], Things = new float[ArcadeRules.Things * 4];
        public readonly int Kind;

        public Machine(int kind, float luck)
        {
            Kind = kind;
            ArcadeRules.Start(kind, S, Tiles, Things, luck);
        }

        public void Step(float x, float y, bool pressed, bool held) =>
            ArcadeRules.Step(Kind, S, Tiles, Things, 1 / 60f, x, y, pressed, held);

        public float this[int i] => S[i];
    }

    [Test]
    public void EveryMachineCanBeLostAndNeverBreaks([Range(0, 4)] int kind)
    {
        var luck = new Random(kind);
        for (int game = 0; game < 12; game++)
        {
            var m = new Machine(kind, (float)luck.NextDouble());
            float x = 0, y = 0;
            int n = 0;
            while (m[ArcadeRules.Over] == 0 && n++ < 60 * 1200)
            {
                if (n % 20 == 0) { x = luck.Next(3) - 1; y = luck.Next(3) - 1; }
                m.Step(x, y, n % 15 == 0, luck.Next(2) == 0);
                foreach (float v in m.S.Concat(m.Tiles).Concat(m.Things)) Assert.IsFalse(float.IsNaN(v) || float.IsInfinity(v));
            }
            Assert.Greater(m[ArcadeRules.Over], 0, "somebody who cannot play is still going after twenty minutes");
        }
    }

    // Somebody who can play, more or less. Each should get past the first level, or the machine is not fair.
    private static void Play(Machine m, int n)
    {
        float[] s = m.S, t = m.Things, k = m.Tiles;
        float x = 0, y = 0;
        bool press = false, hold = false;
        if (m.Kind == ArcadeRules.CarrotPatrol)
        {
            float to = 68;
            for (int i = 21; i >= 4; i--)
                if (t[i * 4 + 2] != 0) { to = t[i * 4] + s[ArcadeRules.Dir] * 6; break; }
            for (int i = 2; i < 4; i++)
                if (t[i * 4 + 2] != 0 && t[i * 4 + 1] > 55 && Math.Abs(t[i * 4] - s[ArcadeRules.X]) < 9) to = s[ArcadeRules.X] + (t[i * 4] < s[ArcadeRules.X] && s[ArcadeRules.X] < 122 || s[ArcadeRules.X] < 14 ? 20 : -20);
            x = Math.Clamp((to - s[ArcadeRules.X]) / 3, -1, 1);
            press = n % 6 == 0;
        }
        else if (m.Kind == ArcadeRules.MoonHop)
        {
            bool trouble = false;
            for (int c = 4; c < 7; c++)
            {
                trouble |= k[11 * 18 + c] == 0;
                for (int row = 7; row < 11; row++) trouble |= k[row * 18 + c] % 32 == ArcadeRules.Beetle;
            }
            bool over = k[11 * 18 + (int)((s[ArcadeRules.X] + s[ArcadeRules.A]) / 8)] == 0;
            press = trouble;
            hold = trouble || over;
        }
        else if (m.Kind == ArcadeRules.Burrow)
        {
            float best = 9999, tx = 0, ty = 0;
            for (int i = 0; i < ArcadeRules.Tiles; i++)
            {
                if (k[i] % 32 != ArcadeRules.Carrot) continue;
                float a = i % 18 * 8 + 4 - s[ArcadeRules.X], b = i / 18 * 8 + 4 - s[ArcadeRules.Y];
                if (Math.Abs(a) + Math.Abs(b) < best) { best = Math.Abs(a) + Math.Abs(b); tx = a; ty = b; }
            }
            if (Math.Abs(tx) > 1) x = Math.Sign(tx); else y = -Math.Sign(ty);
            for (int i = 1; i < 5; i++)
                if (t[i * 4 + 2] != 0 && Math.Abs(t[i * 4] - s[ArcadeRules.X]) + Math.Abs(t[i * 4 + 1] - s[ArcadeRules.Y]) < 20) press = true;
        }
        else if (m.Kind == ArcadeRules.WishingHour)
        {
            float low = 0, to = s[ArcadeRules.X];
            for (int i = 1; i < 9; i++)
                if (t[i * 4 + 2] == ArcadeRules.Star && t[i * 4 + 1] > low) { low = t[i * 4 + 1]; to = t[i * 4]; }
            for (int i = 1; i < 9; i++)
                if (t[i * 4 + 2] == ArcadeRules.Beetle && t[i * 4 + 1] > 68 && Math.Abs(t[i * 4] - to) < 10) to = t[i * 4] + (to < t[i * 4] ? -8 : 8);
            x = Math.Clamp((to - s[ArcadeRules.X]) / 3, -1, 1);
        }
        else
        {
            x = Math.Clamp((t[4] + s[ArcadeRules.VX] * 4 + 8 * (float)Math.Sin(n * 0.011) - s[ArcadeRules.X]) / 4, -1, 1);
            press = n % 30 == 0;
        }
        m.Step(x, y, press, hold);
    }

    [Test]
    public void EveryMachineCanBePlayed([Range(0, 4)] int kind)
    {
        int past = 0;
        float most = 0;
        for (int game = 0; game < 10; game++)
        {
            var m = new Machine(kind, game * 0.097f + 0.01f);
            for (int n = 0; n < 60 * 240 && m[ArcadeRules.Over] == 0; n++) Play(m, n);
            if (m[ArcadeRules.Level] > 1) past++;
            most = Math.Max(most, m[ArcadeRules.Score]);
        }
        TestContext.WriteLine($"past the first level {past} times in 10, at most {most}");
        Assert.GreaterOrEqual(past, 5);
    }
}
