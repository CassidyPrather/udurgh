using UnityEngine;

/// <summary>
/// Chess and draughts, on the same sixty-four numbers. A square is row * 8 + column; side 0 starts on rows 0 and up
/// and moves towards row 7. What stands on a square is its kind, and 8 more if it is side 1's. After the squares come
/// the few things that a look at the board does not tell. No Unity in here but Mathf, so scripts/test.sh can play it.
/// </summary>
public static class BoardRules
{
    public const int Chess = 0, Draughts = 1;
    public const int Pawn = 1, Knight = 2, Bishop = 3, Rook = 4, Queen = 5, King = 6;
    public const int Man = 1, Crowned = 2;

    /// <summary>Whose turn it is.</summary>
    public const int Turn = 64;
    /// <summary>Who may still castle: 1 and 2 are side 0 towards columns 0 and 7, 4 and 8 the same for side 1.</summary>
    public const int Rights = 65;
    /// <summary>Chess: 1 + the square a pawn has just run over. Draughts: 1 + the square of a man in the middle of its jumps.</summary>
    public const int Passing = 66;
    /// <summary>0 while it goes on, 1 or 2 for the side that won, 3 for nobody.</summary>
    public const int Over = 67;
    /// <summary>1 + the square somebody has lifted a piece from.</summary>
    public const int Lifted = 68;
    public const int Size = 69;

    public static void Set(int game, int[] b)
    {
        for (int i = 0; i < Size; i++) b[i] = 0;
        if (game == Draughts)
        {
            for (int s = 0; s < 64; s++)
            {
                int row = s >> 3;
                if (((row + s) & 1) == 0 || row == 3 || row == 4) continue;
                b[s] = row < 3 ? Man : Man + 8;
            }
            return;
        }
        for (int c = 0; c < 8; c++)
        {
            int kind = c == 0 || c == 7 ? Rook : c == 1 || c == 6 ? Knight : c == 2 || c == 5 ? Bishop : c == 3 ? King : Queen;
            b[c] = kind;
            b[8 + c] = Pawn;
            b[48 + c] = Pawn + 8;
            b[56 + c] = kind + 8;
        }
        b[Rights] = 15;
    }

    /// <summary>Whether what stands on from may go to to, by all of the rules.</summary>
    public static bool May(int game, int[] b, int from, int to)
    {
        if (b[Over] != 0 || from == to || b[from] == 0 || b[from] >> 3 != b[Turn]) return false;
        if (game == Draughts)
        {
            if (b[Passing] != 0) return b[Passing] == from + 1 && Jumps(b, from, to);
            // A man that can take has to.
            return Jumps(b, from, to) || Slides(b, from, to) && !CanTake(b);
        }
        return Reaches(b, from, to) && !Exposes(b, from, to);
    }

    /// <summary>Does it, which May has said is allowed. True if something was taken.</summary>
    public static bool Play(int game, int[] b, int from, int to)
    {
        int piece = b[from], side = piece >> 3, kind = piece & 7;
        bool took = b[to] != 0;
        b[Lifted] = 0;
        if (game == Draughts)
        {
            took = Mathf.Abs((to >> 3) - (from >> 3)) == 2;
            b[from] = 0;
            if (took) b[(from + to) / 2] = 0;
            bool crowned = kind == Man && to >> 3 == (side == 0 ? 7 : 0);
            b[to] = crowned ? piece + 1 : piece;
            b[Passing] = 0;
            // The same man goes on for as long as it can take. Being crowned ends the turn.
            if (took && !crowned && Takes(b, to)) b[Passing] = to + 1;
            else b[Turn] = 1 - side;
        }
        else
        {
            if (kind == Pawn && b[Passing] == to + 1)
            {
                b[side == 0 ? to - 8 : to + 8] = 0;
                took = true;
            }
            b[Passing] = kind == Pawn && Mathf.Abs(to - from) == 16 ? (from + to) / 2 + 1 : 0;
            if (kind == King && Mathf.Abs(to - from) == 2)
            {
                int corner = to < from ? from - 3 : from + 4;
                b[(from + to) / 2] = b[corner];
                b[corner] = 0;
            }
            b[from] = 0;
            b[to] = kind == Pawn && (to >> 3 == 0 || to >> 3 == 7) ? piece - Pawn + Queen : piece;
            b[Rights] &= Keeps(from) & Keeps(to);
            b[Turn] = 1 - side;
        }
        if (!Any(game, b)) b[Over] = game == Draughts || Checked(b, b[Turn]) ? 2 - b[Turn] : 3;
        else if (game == Chess && Bare(b)) b[Over] = 3;
        return took;
    }

    /// <summary>Whether whoever is to move has anywhere to go.</summary>
    public static bool Any(int game, int[] b)
    {
        for (int from = 0; from < 64; from++)
            if (b[from] != 0 && b[from] >> 3 == b[Turn] && Free(game, b, from)) return true;
        return false;
    }

    /// <summary>Whether what stands there has anywhere to go.</summary>
    public static bool Free(int game, int[] b, int from)
    {
        if (game == Draughts)
        {
            for (int k = 0; k < 8; k++)
            {
                int to = Diagonal(from, k);
                if (to >= 0 && May(game, b, from, to)) return true;
            }
            return false;
        }
        for (int to = 0; to < 64; to++)
            if (May(game, b, from, to)) return true;
        return false;
    }

    public static bool Checked(int[] b, int side)
    {
        for (int s = 0; s < 64; s++)
            if (b[s] == King + side * 8) return Attacked(b, s, 1 - side);
        return false;
    }

    // -- chess --------------------------------------------------------------------------------------

    // What is left of the castling once something has left this square, or been taken on it.
    private static int Keeps(int s)
    {
        if (s == 0) return 14;
        if (s == 7) return 13;
        if (s == 3) return 12;
        if (s == 56) return 11;
        if (s == 63) return 7;
        if (s == 59) return 3;
        return 15;
    }

    private static bool Reaches(int[] b, int from, int to)
    {
        int piece = b[from], other = b[to], side = piece >> 3;
        if (other != 0 && other >> 3 == side) return false;
        int kind = piece & 7;
        if (kind == Pawn)
        {
            int ahead = side == 0 ? 8 : -8;
            if (to - from == ahead) return other == 0;
            if (to - from == 2 * ahead) return other == 0 && from >> 3 == (side == 0 ? 1 : 6) && b[from + ahead] == 0;
            return Hits(b, from, to) && (other != 0 || b[Passing] == to + 1);
        }
        if (Hits(b, from, to)) return true;
        // Castling: the king goes two along and has not been, is not and does not come under attack.
        if (kind != King || from != side * 56 + 3 || Mathf.Abs(to - from) != 2) return false;
        bool near = to < from;
        if ((b[Rights] & (near ? 1 : 2) << side * 2) == 0) return false;
        int corner = near ? from - 3 : from + 4;
        return Clear(b, from, corner) && !Attacked(b, from, 1 - side) && !Attacked(b, (from + to) / 2, 1 - side);
    }

    /// <summary>Whether what stands on from would take something on to, whoever's it is.</summary>
    private static bool Hits(int[] b, int from, int to)
    {
        int across = Mathf.Abs((to & 7) - (from & 7)), up = (to >> 3) - (from >> 3), far = Mathf.Abs(up);
        int kind = b[from] & 7;
        if (kind == Pawn) return across == 1 && up == (b[from] >> 3 == 0 ? 1 : -1);
        if (kind == Knight) return across * far == 2;
        if (kind == King) return across <= 1 && far <= 1;
        bool straight = across == 0 || far == 0, slant = across == far;
        if (kind == Bishop && !slant || kind == Rook && !straight || !slant && !straight) return false;
        return Clear(b, from, to);
    }

    private static bool Clear(int[] b, int from, int to)
    {
        int across = (to & 7) - (from & 7), up = (to >> 3) - (from >> 3);
        int step = (across > 0 ? 1 : across < 0 ? -1 : 0) + (up > 0 ? 8 : up < 0 ? -8 : 0);
        for (int s = from + step; s != to; s += step)
            if (b[s] != 0) return false;
        return true;
    }

    private static bool Attacked(int[] b, int square, int by)
    {
        for (int s = 0; s < 64; s++)
            if (b[s] != 0 && s != square && b[s] >> 3 == by && Hits(b, s, square)) return true;
        return false;
    }

    /// <summary>Whether the king would stand in check after it.</summary>
    private static bool Exposes(int[] b, int from, int to)
    {
        int piece = b[from], other = b[to], side = piece >> 3, passed = -1;
        if ((piece & 7) == Pawn && b[Passing] == to + 1) passed = side == 0 ? to - 8 : to + 8;
        b[to] = piece;
        b[from] = 0;
        if (passed >= 0) b[passed] = 0;
        bool bad = Checked(b, side);
        b[from] = piece;
        b[to] = other;
        if (passed >= 0) b[passed] = Pawn + 8 - side * 8;
        return bad;
    }

    /// <summary>Kings, and at most one knight or bishop between them.</summary>
    private static bool Bare(int[] b)
    {
        int small = 0;
        for (int s = 0; s < 64; s++)
        {
            int kind = b[s] & 7;
            if (kind == 0 || kind == King) continue;
            if (kind != Knight && kind != Bishop) return false;
            small++;
        }
        return small < 2;
    }

    // -- draughts -----------------------------------------------------------------------------------

    /// <summary>The k-th of the eight squares one or two steps away on the diagonals, or -1 off the board.</summary>
    private static int Diagonal(int from, int k)
    {
        int far = k < 4 ? 1 : 2, row = (from >> 3) + (k % 2 == 0 ? far : -far), column = (from & 7) + (k % 4 < 2 ? far : -far);
        return row < 0 || row > 7 || column < 0 || column > 7 ? -1 : row * 8 + column;
    }

    private static bool Forward(int[] b, int from, int to)
    {
        return (b[from] & 7) == Crowned || to > from == (b[from] >> 3 == 0);
    }

    private static bool Slides(int[] b, int from, int to)
    {
        return b[to] == 0 && Mathf.Abs((to >> 3) - (from >> 3)) == 1 && Mathf.Abs((to & 7) - (from & 7)) == 1 && Forward(b, from, to);
    }

    private static bool Jumps(int[] b, int from, int to)
    {
        if (b[to] != 0 || Mathf.Abs((to >> 3) - (from >> 3)) != 2 || Mathf.Abs((to & 7) - (from & 7)) != 2 || !Forward(b, from, to)) return false;
        int over = b[(from + to) / 2];
        return over != 0 && over >> 3 != b[from] >> 3;
    }

    private static bool Takes(int[] b, int from)
    {
        for (int k = 4; k < 8; k++)
        {
            int to = Diagonal(from, k);
            if (to >= 0 && Jumps(b, from, to)) return true;
        }
        return false;
    }

    private static bool CanTake(int[] b)
    {
        for (int s = 0; s < 64; s++)
            if (b[s] != 0 && b[s] >> 3 == b[Turn] && Takes(b, s)) return true;
        return false;
    }
}
