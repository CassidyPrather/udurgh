using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;

namespace Udurgh.Editor
{
    /// <summary>
    /// How somebody lies on a bed, a towel or a heap of cushions: legs out along it, one knee up, leaning back on their
    /// hands. Worked out on the SDK's own dummy and written down as muscles, which fit whoever comes.
    /// </summary>
    public static class Poses
    {
        private const string Folder = "Assets/Udurgh/Shared/Poses/";
        private const string Dummy = "Packages/com.vrchat.worlds/Integrations/ClientSim/Runtime/Resources/ClientSim/Avatars/VRC_Utility_FullBody/Avatar_Utility.fbx";

        public static RuntimeAnimatorController Lounge()
        {
            var made = AssetDatabase.LoadAssetAtPath<RuntimeAnimatorController>(Folder + "lounge.controller");
            return made != null ? made : Make();
        }

        [MenuItem("Udurgh/Advanced/Make the lounging pose again")]
        private static void Again()
        {
            AssetDatabase.DeleteAsset(Folder + "lounge.controller");
            AssetDatabase.DeleteAsset(Folder + "lounge.anim");
            Make();
        }

        private static RuntimeAnimatorController Make()
        {
            Directory.CreateDirectory(Folder);
            var body = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Dummy));
            try
            {
                body.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                Lie(body.GetComponentInChildren<Animator>());
                var clip = new AnimationClip { name = "lounge", frameRate = 30 };
                Write(body.GetComponentInChildren<Animator>(), clip);
                AssetDatabase.CreateAsset(clip, Folder + "lounge.anim");
            }
            finally { Object.DestroyImmediate(body); }
            var controller = AnimatorController.CreateAnimatorControllerAtPath(Folder + "lounge.controller");
            controller.layers[0].stateMachine.AddState("lounge").motion = AssetDatabase.LoadAssetAtPath<AnimationClip>(Folder + "lounge.anim");
            AssetDatabase.SaveAssets();
            return controller;
        }

        public static void Lie(Animator a)
        {
            Transform B(HumanBodyBones b) => a.GetBoneTransform(b);
            void Aim(HumanBodyBones bone, HumanBodyBones next, Vector3 way)
            {
                Transform t = B(bone), n = B(next);
                if (t != null && n != null) t.rotation = Quaternion.FromToRotation(n.position - t.position, way) * t.rotation;
            }
            void Tip(HumanBodyBones bone, float back)
            {
                if (B(bone) != null) B(bone).rotation = Quaternion.AngleAxis(-back, Vector3.right) * B(bone).rotation;
            }
            Tip(HumanBodyBones.Hips, 28);
            Tip(HumanBodyBones.Spine, 7);
            Tip(HumanBodyBones.Neck, -14);
            Tip(HumanBodyBones.Head, -14);
            Aim(HumanBodyBones.LeftUpperLeg, HumanBodyBones.LeftLowerLeg, new Vector3(-0.13f, 0.03f, 1));
            Aim(HumanBodyBones.LeftLowerLeg, HumanBodyBones.LeftFoot, new Vector3(-0.05f, -0.03f, 1));
            Aim(HumanBodyBones.LeftFoot, HumanBodyBones.LeftToes, new Vector3(-0.15f, 0.75f, 0.6f));
            Aim(HumanBodyBones.RightUpperLeg, HumanBodyBones.RightLowerLeg, new Vector3(0.16f, 0.72f, 0.7f));
            Aim(HumanBodyBones.RightLowerLeg, HumanBodyBones.RightFoot, new Vector3(0.02f, -0.62f, 0.78f));
            Aim(HumanBodyBones.RightFoot, HumanBodyBones.RightToes, new Vector3(0.1f, -0.12f, 1));
            foreach (int side in new[] { -1, 1 })
            {
                bool left = side < 0;
                Aim(left ? HumanBodyBones.LeftUpperArm : HumanBodyBones.RightUpperArm, left ? HumanBodyBones.LeftLowerArm : HumanBodyBones.RightLowerArm, new Vector3(side * 0.42f, -0.82f, -0.42f));
                Aim(left ? HumanBodyBones.LeftLowerArm : HumanBodyBones.RightLowerArm, left ? HumanBodyBones.LeftHand : HumanBodyBones.RightHand, new Vector3(side * 0.18f, -0.68f, -0.5f));
                Aim(left ? HumanBodyBones.LeftHand : HumanBodyBones.RightHand, left ? HumanBodyBones.LeftMiddleProximal : HumanBodyBones.RightMiddleProximal, new Vector3(side * 0.4f, -0.02f, -0.9f));
            }
            // What they sit on is where the station is.
            Transform hips = B(HumanBodyBones.Hips);
            hips.position = new Vector3(0, 0.055f * a.humanScale + 0.04f, 0);
        }

        private static void Write(Animator a, AnimationClip clip)
        {
            var pose = new HumanPose();
            using (var handler = new HumanPoseHandler(a.avatar, a.transform)) handler.GetHumanPose(ref pose);
            void Curve(string name, float value) => clip.SetCurve("", typeof(Animator), name, AnimationCurve.Constant(0, 1, value));
            Curve("RootT.x", 0);
            Curve("RootT.y", pose.bodyPosition.y);
            Curve("RootT.z", pose.bodyPosition.z);
            Curve("RootQ.x", pose.bodyRotation.x);
            Curve("RootQ.y", pose.bodyRotation.y);
            Curve("RootQ.z", pose.bodyRotation.z);
            Curve("RootQ.w", pose.bodyRotation.w);
            // Fingers are left to the hands.
            foreach (int i in Enumerable.Range(0, HumanTrait.MuscleCount).Where(i => HumanTrait.BoneFromMuscle(i) < (int)HumanBodyBones.LeftThumbProximal || HumanTrait.BoneFromMuscle(i) > (int)HumanBodyBones.RightLittleDistal))
                Curve(HumanTrait.MuscleName[i], pose.muscles[i]);
            var settings = AnimationUtility.GetAnimationClipSettings(clip);
            settings.loopTime = true;
            settings.loopBlendOrientation = settings.loopBlendPositionY = settings.loopBlendPositionXZ = true;
            settings.keepOriginalOrientation = settings.keepOriginalPositionY = settings.keepOriginalPositionXZ = true;
            AnimationUtility.SetAnimationClipSettings(clip, settings);
        }
    }
}
