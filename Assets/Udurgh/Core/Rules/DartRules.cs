using UnityEngine;

/// <summary>What a dart is worth, and counting down from 301. Metres from the middle of the board, x to the right as you face it.</summary>
public static class DartRules
{
    public const int From = 301;
    public const float Edge = 0.170f;

    public static int Score(float x, float y)
    {
        float far = Mathf.Sqrt(x * x + y * y);
        if (far < 0.0064f) return 50;
        if (far < 0.0159f) return 25;
        if (far > Edge) return 0;
        int slice = Mathf.FloorToInt((Mathf.Atan2(x, y) * Mathf.Rad2Deg + 369f) / 18f) % 20;
        return Number(slice) * (far > 0.162f ? 2 : far > 0.099f && far < 0.107f ? 3 : 1);
    }

    /// <summary>The numbers round the board, from the top and to the right.</summary>
    public static int Number(int slice)
    {
        string all = "2001180413061015021703190716081114091205";
        return (all[slice * 2] - '0') * 10 + (all[slice * 2 + 1] - '0');
    }

    /// <summary>What is left after three darts: too many, and they did not count.</summary>
    public static int Left(int left, int scored)
    {
        return scored > left ? left : left - scored;
    }
}
