using System;

namespace Udurgh.Editor
{
    /// <summary>
    /// Unity logs what goes wrong in a step of a build, and builds on without it. Then the world is too large, or has the wrong
    /// light, and nobody is told. Steps that run in here are remembered, and such a world is not sent.
    /// </summary>
    public static class Must
    {
        private static string wrong;
        private static Action stop;

        /// <param name="instead">What to do as soon as a step fails. Unity cannot be stopped, but what comes after it can.</param>
        public static void Begin(Action instead = null)
        {
            wrong = null;
            stop = instead;
        }

        public static void Do(string what, Action step)
        {
            try { step(); }
            catch (Exception e)
            {
                wrong = wrong ?? $"{what}: {e.Message}";
                stop?.Invoke();
                throw;
            }
        }

        public static void End()
        {
            stop = null;
            if (wrong != null) throw new InvalidOperationException("A step of the build failed. " + wrong);
        }
    }
}
