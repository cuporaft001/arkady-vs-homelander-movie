using UnityEditor;
using UnityEngine;

namespace ArkadyFilm.Editor
{
    /// <summary>
    /// Creates lightweight, editable blocking animations for the current proxy meshes.
    /// These are previs motions, not final character performance or mocap.
    /// </summary>
    public static class FilmAnimationBuilder
    {
        private const string AnimFolder = "Assets/Film/Animation";

        [MenuItem("Arkady Film/Build Previs Animation Clips")]
        public static void Build()
        {
            if (!AssetDatabase.IsValidFolder("Assets/Film"))
                AssetDatabase.CreateFolder("Assets", "Film");
            if (!AssetDatabase.IsValidFolder(AnimFolder))
                AssetDatabase.CreateFolder("Assets/Film", "Animation");

            CreateClip("Idle_Breathing", 2f, new[]
            {
                Curve("Torso", "localPosition.y", new Keyframe(0,1.55f), new Keyframe(1,1.59f), new Keyframe(2,1.55f)),
                Curve("Head", "localEulerAnglesRaw.x", new Keyframe(0,0), new Keyframe(1,2), new Keyframe(2,0))
            });
            CreateClip("Flying_Hero", 1.6f, new[]
            {
                Curve("Torso", "localEulerAnglesRaw.x", new Keyframe(0,0), new Keyframe(.8f,-12), new Keyframe(1.6f,0)),
                Curve("UpperArm_L", "localEulerAnglesRaw.z", new Keyframe(0,25), new Keyframe(.8f,38), new Keyframe(1.6f,25)),
                Curve("UpperArm_R", "localEulerAnglesRaw.z", new Keyframe(0,-25), new Keyframe(.8f,-38), new Keyframe(1.6f,-25))
            });
            CreateClip("Punch_Right", .8f, new[]
            {
                Curve("Torso", "localEulerAnglesRaw.y", new Keyframe(0,0), new Keyframe(.28f,-22), new Keyframe(.52f,24), new Keyframe(.8f,0)),
                Curve("UpperArm_R", "localEulerAnglesRaw.x", new Keyframe(0,0), new Keyframe(.28f,-35), new Keyframe(.52f,72), new Keyframe(.8f,0)),
                Curve("UpperArm_L", "localEulerAnglesRaw.x", new Keyframe(0,0), new Keyframe(.28f,12), new Keyframe(.52f,-8), new Keyframe(.8f,0))
            });
            CreateClip("Impact_Recoil", 1f, new[]
            {
                Curve("Torso", "localPosition.y", new Keyframe(0,1.55f), new Keyframe(.18f,1.38f), new Keyframe(.55f,1.58f), new Keyframe(1,1.55f)),
                Curve("Torso", "localEulerAnglesRaw.x", new Keyframe(0,0), new Keyframe(.18f,28), new Keyframe(.55f,-8), new Keyframe(1,0)),
                Curve("Head", "localEulerAnglesRaw.x", new Keyframe(0,0), new Keyframe(.18f,-18), new Keyframe(.55f,8), new Keyframe(1,0))
            });
            CreateClip("Run_Blocking", 1f, new[]
            {
                Curve("UpperArm_L", "localEulerAnglesRaw.x", new Keyframe(0,-25), new Keyframe(.5f,25), new Keyframe(1,-25)),
                Curve("UpperArm_R", "localEulerAnglesRaw.x", new Keyframe(0,25), new Keyframe(.5f,-25), new Keyframe(1,25)),
                Curve("Thigh_L", "localEulerAnglesRaw.x", new Keyframe(0,28), new Keyframe(.5f,-28), new Keyframe(1,28)),
                Curve("Thigh_R", "localEulerAnglesRaw.x", new Keyframe(0,-28), new Keyframe(.5f,28), new Keyframe(1,-28))
            });

            AttachLegacyAnimations("Arkady_Proxy");
            AttachLegacyAnimations("Homelander_Proxy");
            AttachLegacyAnimations("Denis_Proxy");
            AssetDatabase.SaveAssets();
            Debug.Log("Five blocking animation clips generated and attached to character proxy prefabs.");
        }

        private static void CreateClip(string name, float length, EditorCurveBinding[] bindings)
        {
            string assetPath = AnimFolder + "/" + name + ".anim";
            var existing = AssetDatabase.LoadAssetAtPath<AnimationClip>(assetPath);
            if (existing != null)
                AssetDatabase.DeleteAsset(assetPath);

            var clip = new AnimationClip { name = name, legacy = true, frameRate = 30f };
            foreach (var binding in bindings)
            {
                var keys = CurveKeys[binding.path + "|" + binding.propertyName];
                AnimationUtility.SetEditorCurve(clip, binding, new AnimationCurve(keys));
            }
            clip.wrapMode = name == "Idle_Breathing" || name == "Flying_Hero" || name == "Run_Blocking"
                ? WrapMode.Loop : WrapMode.Once;
            AssetDatabase.CreateAsset(clip, assetPath);
        }

        private static System.Collections.Generic.Dictionary<string, Keyframe[]> CurveKeys =
            new System.Collections.Generic.Dictionary<string, Keyframe[]>();

        private static EditorCurveBinding Curve(string path, string property, params Keyframe[] keys)
        {
            var binding = EditorCurveBinding.FloatCurve(path, typeof(Transform), property);
            CurveKeys[path + "|" + property] = keys;
            return binding;
        }

        private static void AttachLegacyAnimations(string prefabName)
        {
            string path = "Assets/Film/Prefabs/" + prefabName + ".prefab";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (prefab == null)
            {
                Debug.LogError("Missing character prefab: " + path);
                return;
            }

            var root = PrefabUtility.LoadPrefabContents(path);
            try
            {
                var animation = root.GetComponent<Animation>();
                if (animation == null) animation = root.AddComponent<Animation>();

                string[] names = { "Idle_Breathing", "Flying_Hero", "Punch_Right", "Impact_Recoil", "Run_Blocking" };
                foreach (var clipName in names)
                {
                    animation.RemoveClip(clipName);
                    var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(AnimFolder + "/" + clipName + ".anim");
                    if (clip != null) animation.AddClip(clip, clipName);
                }

                animation.clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(AnimFolder + "/Idle_Breathing.anim");
                PrefabUtility.SaveAsPrefabAsset(root, path);
            }
            finally
            {
                PrefabUtility.UnloadPrefabContents(root);
            }
        }
    }
}