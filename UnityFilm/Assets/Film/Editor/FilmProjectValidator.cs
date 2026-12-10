using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ArkadyFilm.Editor
{
    /// <summary>
    /// Checks the generated scene, prefab and animation assets inside the Unity Editor.
    /// This is an asset-integrity check, not a substitute for visual review or final rendering.
    /// </summary>
    public static class FilmProjectValidator
    {
        private static readonly string[] SceneNames =
        {
            "Station_Previs",
            "City_Street",
            "Stratosphere_Aerial",
            "Industrial_Zone",
            "Bridge_Railway_Finale"
        };

        private static readonly string[] CharacterNames =
        {
            "Arkady_Proxy",
            "Homelander_Proxy",
            "Denis_Proxy"
        };

        private static readonly string[] ClipNames =
        {
            "Idle_Breathing",
            "Flying_Hero",
            "Punch_Right",
            "Impact_Recoil",
            "Run_Blocking"
        };

        [MenuItem("Arkady Film/Validate Generated Film Assets")]
        public static void ValidateGeneratedAssets()
        {
            int errors = 0;
            int checks = 0;

            foreach (var sceneName in SceneNames)
            {
                string path = "Assets/Film/Scenes/" + sceneName + ".unity";
                checks++;
                if (AssetDatabase.LoadAssetAtPath<SceneAsset>(path) == null)
                {
                    Debug.LogError("[Film Validation] Missing scene: " + path);
                    errors++;
                    continue;
                }

                Scene scene = default(Scene);
                try
                {
                    scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Additive);
                    var roots = scene.GetRootGameObjects();

                    checks++;
                    if (!HasRoot(roots, "Cinematic_Camera"))
                    {
                        Debug.LogError("[Film Validation] " + sceneName + " has no cinematic camera.");
                        errors++;
                    }

                    checks++;
                    if (!HasDirectionalLight(roots))
                    {
                        Debug.LogError("[Film Validation] " + sceneName + " has no directional key light.");
                        errors++;
                    }

                    foreach (var characterName in CharacterNames)
                    {
                        checks++;
                        if (!HasRoot(roots, characterName))
                        {
                            Debug.LogError("[Film Validation] " + sceneName + " is missing " + characterName + ".");
                            errors++;
                        }
                    }
                }
                catch (System.Exception exception)
                {
                    Debug.LogError("[Film Validation] Could not inspect " + sceneName + ": " + exception.Message);
                    errors++;
                }
                finally
                {
                    if (scene.IsValid() && scene.isLoaded)
                        EditorSceneManager.CloseScene(scene, true);
                }
            }

            foreach (var characterName in CharacterNames)
            {
                string path = "Assets/Film/Prefabs/" + characterName + ".prefab";
                checks++;
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (prefab == null)
                {
                    Debug.LogError("[Film Validation] Missing character prefab: " + path);
                    errors++;
                    continue;
                }

                checks++;
                var animation = prefab.GetComponent<Animation>();
                if (animation == null)
                {
                    Debug.LogError("[Film Validation] " + characterName + " has no Animation component.");
                    errors++;
                    continue;
                }

                foreach (var clipName in ClipNames)
                {
                    checks++;
                    if (animation.GetClip(clipName) == null)
                    {
                        Debug.LogError("[Film Validation] " + characterName + " is missing clip " + clipName + ".");
                        errors++;
                    }
                }
            }

            foreach (var clipName in ClipNames)
            {
                checks++;
                if (AssetDatabase.LoadAssetAtPath<AnimationClip>("Assets/Film/Animation/" + clipName + ".anim") == null)
                {
                    Debug.LogError("[Film Validation] Missing animation asset: " + clipName);
                    errors++;
                }
            }

            if (errors == 0)
                Debug.Log("[Film Validation] PASS — " + checks + " asset and scene checks completed.");
            else
                Debug.LogError("[Film Validation] FAIL — " + errors + " errors across " + checks + " checks.");
        }

        private static bool HasRoot(GameObject[] roots, string name)
        {
            foreach (var root in roots)
                if (root.name == name) return true;
            return false;
        }

        private static bool HasDirectionalLight(GameObject[] roots)
        {
            foreach (var root in roots)
            {
                var light = root.GetComponent<Light>();
                if (light != null && light.type == LightType.Directional)
                    return true;
            }
            return false;
        }
    }
}
