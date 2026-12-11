using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Playables;
using UnityEngine.SceneManagement;
using UnityEngine.Timeline;

namespace ArkadyFilm.Editor
{
    /// <summary>Creates an editable 30-minute previs assembly from the canonical shot manifest.</summary>
    public static class FilmCinematicAssemblyBuilder
    {
        const string Manifest = "Assets/Film/Data/FilmShotManifest.json";
        const string ScenePath = "Assets/Film/Scenes/Film_Assembly.unity";
        const string TimelinePath = "Assets/Film/Timelines/Film_30_Minute_Master.playable";
        const string AnimPath = "Assets/Film/Animation/Generated";
        const string MatPath = "Assets/Film/Materials/Assembly";
        static readonly Dictionary<string, Material> Mats = new Dictionary<string, Material>();

        [Serializable] class Root { public float runtimeSeconds; public int frameRate; public Shot[] shots; }
        [Serializable] class Shot
        {
            public string id, scene, title, description;
            public float startSeconds, endSeconds;
            public string[] characters;
        }

        [MenuItem("Arkady Film/Build 30-Minute Cinematic Assembly")]
        public static void Build()
        {
            if (!File.Exists(Manifest)) throw new FileNotFoundException("Shot manifest is missing.", Manifest);
            Root data = JsonUtility.FromJson<Root>(File.ReadAllText(Manifest));
            ValidateInput(data);
            Folder("Assets", "Film"); Folder("Assets/Film", "Scenes");
            Folder("Assets/Film", "Timelines"); Folder("Assets/Film", "Animation");
            Folder("Assets/Film/Animation", "Generated"); Folder("Assets/Film", "Materials");
            Folder("Assets/Film/Materials", "Assembly"); Folder("Assets/Film", "Avatars");
            PrepareMaterials();
            EnsureProxies();

            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            scene.name = "Film_Assembly";
            SetupLighting();

            if (AssetDatabase.LoadAssetAtPath<TimelineAsset>(TimelinePath) != null)
                AssetDatabase.DeleteAsset(TimelinePath);
            TimelineAsset timeline = ScriptableObject.CreateInstance<TimelineAsset>();
            timeline.name = "Film_30_Minute_Master";
            timeline.editorSettings.fps = data.frameRate;
            AssetDatabase.CreateAsset(timeline, TimelinePath);

            Dictionary<string, GameObject> sets = BuildSets(data.shots);
            var setTracks = new Dictionary<string, ActivationTrack>();
            foreach (var p in sets)
            {
                ActivationTrack t = timeline.CreateTrack<ActivationTrack>(null, "SET — " + p.Key);
                setTracks.Add(p.Key, t);
                p.Value.SetActive(false);
            }

            var actors = new Dictionary<string, GameObject>();
            var actorTracks = new Dictionary<string, AnimationTrack>();
            var actorVisibility = new Dictionary<string, ActivationTrack>();
            CreateActor("Arkady", "Assets/Film/Prefabs/Arkady_Proxy.prefab", actors, scene);
            CreateActor("Homelander", "Assets/Film/Prefabs/Homelander_Proxy.prefab", actors, scene);
            CreateActor("Denis", "Assets/Film/Prefabs/Denis_Proxy.prefab", actors, scene);
            foreach (var p in actors)
            {
                actorTracks[p.Key] = timeline.CreateTrack<AnimationTrack>(null, "PERFORMANCE — " + p.Key);
                actorVisibility[p.Key] = timeline.CreateTrack<ActivationTrack>(null, "VISIBILITY — " + p.Key);
                p.Value.SetActive(false);
            }

            GameObject cameraRig = new GameObject("MASTER_CAMERA_RIG");
            Animator cameraAnimator = cameraRig.AddComponent<Animator>();
            cameraAnimator.avatar = BuildOrLoadGenericAvatar(cameraRig, "Assets/Film/Avatars/Camera_Rig_Avatar.asset");
            GameObject cameraObject = new GameObject("Main_Cinematic_Camera");
            cameraObject.transform.SetParent(cameraRig.transform, false);
            Camera camera = cameraObject.AddComponent<Camera>();
            camera.tag = "MainCamera";
            camera.fieldOfView = 42f;
            camera.nearClipPlane = .05f;
            camera.farClipPlane = 2000f;
            camera.allowHDR = true;
            camera.aspect = 9f / 16f;
            cameraObject.AddComponent<AudioListener>();
            AnimationTrack cameraTrack = timeline.CreateTrack<AnimationTrack>(null, "CAMERA — CUTS AND MOVES");

            foreach (Shot shot in data.shots)
            {
                string key = SetKey(shot.scene);
                Activate(setTracks[key], shot.startSeconds, shot.endSeconds);

                foreach (string actor in new[] { "Arkady", "Homelander", "Denis" })
                {
                    if (!Has(shot.characters, actor)) continue;
                    Activate(actorVisibility[actor], shot.startSeconds, shot.endSeconds);
                    AnimationClip motion = ActorClip(shot, actor, ParseShotId(shot.id));
                    string path = AnimPath + "/Shot_" + shot.id + "_" + actor + ".anim";
                    SaveClip(motion, path);
                    AddAnimation(actorTracks[actor], motion, shot.startSeconds, shot.endSeconds);
                }

                AnimationClip cameraMotion = CameraClip(shot, ParseShotId(shot.id));
                SaveClip(cameraMotion, AnimPath + "/Shot_" + shot.id + "_Camera.anim");
                AddAnimation(cameraTrack, cameraMotion, shot.startSeconds, shot.endSeconds);
            }

            GameObject directorObject = new GameObject("FILM_DIRECTOR");
            PlayableDirector director = directorObject.AddComponent<PlayableDirector>();
            director.playableAsset = timeline;
            director.playOnAwake = false;
            director.extrapolationMode = DirectorWrapMode.None;
            foreach (var p in sets) director.SetGenericBinding(setTracks[p.Key], p.Value);
            foreach (var p in actors)
            {
                director.SetGenericBinding(actorTracks[p.Key], p.Value.GetComponent<Animator>());
                director.SetGenericBinding(actorVisibility[p.Key], p.Value);
            }
            director.SetGenericBinding(cameraTrack, cameraAnimator);
            directorObject.AddComponent<ArkadyFilm.FilmSequenceController>();

            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene, ScenePath);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[Film Assembly] Generated 41 camera clips, actor blocking animation, set changes and a " +
                      timeline.duration.ToString("F2") + "s master Timeline. Assets are previs/blockout, not final character art.");
        }

        static void ValidateInput(Root d)
        {
            if (d == null || d.shots == null || d.shots.Length != 41)
                throw new InvalidDataException("Expected exactly 41 shot entries.");
            if (Mathf.Abs(d.runtimeSeconds - 1800f) > .01f || d.frameRate != 24)
                throw new InvalidDataException("Expected a 30-minute, 24 fps manifest.");
            float cursor = 0f;
            foreach (Shot s in d.shots)
            {
                if (s == null || string.IsNullOrEmpty(s.id) || string.IsNullOrEmpty(s.scene))
                    throw new InvalidDataException("Shot has no id or scene.");
                if (Mathf.Abs(s.startSeconds - cursor) > .01f || s.endSeconds <= s.startSeconds)
                    throw new InvalidDataException("Shot timing gap/overlap at " + s.id);
                cursor = s.endSeconds;
            }
            if (Mathf.Abs(cursor - d.runtimeSeconds) > .01f)
                throw new InvalidDataException("The final shot does not end at 30:00.");
        }

        static void EnsureProxies()
        {
            string[] paths = {
                "Assets/Film/Prefabs/Arkady_Proxy.prefab",
                "Assets/Film/Prefabs/Homelander_Proxy.prefab",
                "Assets/Film/Prefabs/Denis_Proxy.prefab"
            };
            foreach (string p in paths)
                if (AssetDatabase.LoadAssetAtPath<GameObject>(p) == null)
                {
                    FilmCharacterProxyBuilder.BuildAll();
                    return;
                }
        }

        static void CreateActor(string name, string prefabPath, Dictionary<string, GameObject> actors, Scene scene)
        {
            // Use the separately supplied detailed Denis OBJ when the user has copied it into Assets.
            GameObject prefab = null;
            if (name == "Denis")
                prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Film/Models/Characters/Denis_Orlov.obj");
            if (prefab == null) prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            if (prefab == null) throw new InvalidOperationException("Missing character asset: " + prefabPath);
            GameObject go = PrefabUtility.InstantiatePrefab(prefab) as GameObject;
            go.name = name + "_ACTOR";
            go.transform.position = BasePos(name);
            Animator animator = go.GetComponent<Animator>();
            if (animator == null) animator = go.AddComponent<Animator>();
            animator.applyRootMotion = false;
            animator.avatar = BuildOrLoadGenericAvatar(go, "Assets/Film/Avatars/" + name + "_Proxy_Avatar.asset");
            actors.Add(name, go);
        }

        static Avatar BuildOrLoadGenericAvatar(GameObject root, string path)
        {
            Avatar avatar = AssetDatabase.LoadAssetAtPath<Avatar>(path);
            if (avatar != null && avatar.isValid) return avatar;
            if (avatar != null) AssetDatabase.DeleteAsset(path);

            avatar = AvatarBuilder.BuildGenericAvatar(root, "");
            if (avatar == null || !avatar.isValid)
                throw new InvalidOperationException("Could not build a Generic Avatar for " + root.name);
            avatar.name = Path.GetFileNameWithoutExtension(path);
            AssetDatabase.CreateAsset(avatar, path);
            return avatar;
        }

        static Dictionary<string, GameObject> BuildSets(Shot[] shots)
        {
            var keys = new HashSet<string>();
            foreach (Shot s in shots) keys.Add(SetKey(s.scene));
            var result = new Dictionary<string, GameObject>();
            foreach (string key in keys) result.Add(key, BuildSet(key));
            return result;
        }

        static GameObject BuildSet(string key)
        {
            GameObject root = new GameObject("SET_" + key);
            Cube(root.transform, "Ground", new Vector3(0, -.3f, 0), new Vector3(90, .6f, 70), "Ground");
            if (key.IndexOf("Vought", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                Cube(root.transform, "Glass_Backdrop", new Vector3(0, 5, 22), new Vector3(55, 10, 1), "Glass");
                Cube(root.transform, "Wall_Left", new Vector3(-12, 2.5f, 0), new Vector3(1, 5, 42), "Wall");
                Cube(root.transform, "Wall_Right", new Vector3(12, 2.5f, 0), new Vector3(1, 5, 42), "Wall");
                for (int x = -8; x <= 8; x += 4)
                {
                    Cube(root.transform, "Ceiling_Light", new Vector3(x, 5.2f, 0), new Vector3(2.2f, .12f, 1), "Warm");
                    if (key.IndexOf("Lab", StringComparison.OrdinalIgnoreCase) >= 0)
                        Cube(root.transform, "Lab_Table", new Vector3(x, 1, 6), new Vector3(2.8f, .25f, 1.2f), "Metal");
                }
                Cube(root.transform, "Security_Console", new Vector3(-8, 1.2f, -8), new Vector3(3, 2.4f, 1), "Dark");
            }
            else if (HasWord(key, "Railway", "Station", "Bridge"))
            {
                Cube(root.transform, "Platform", new Vector3(0, .1f, 0), new Vector3(86, .35f, 25), "Concrete");
                Cube(root.transform, "Track_Bed", new Vector3(0, -.05f, 13), new Vector3(86, .25f, 6), "Dark");
                for (int x = -40; x <= 40; x += 4)
                    Cube(root.transform, "Rail_Sleeper", new Vector3(x, .12f, 13), new Vector3(.3f, .2f, 5.5f), "Wood");
                Cube(root.transform, "Rail_Left", new Vector3(0, .3f, 11), new Vector3(86, .16f, .18f), "Metal");
                Cube(root.transform, "Rail_Right", new Vector3(0, .3f, 15), new Vector3(86, .16f, .18f), "Metal");
                Cube(root.transform, "Station_Backdrop", new Vector3(0, 4, -18), new Vector3(50, 8, 1), "Warm");
                for (int x = -20; x <= 20; x += 10)
                    Cube(root.transform, "Platform_Pillar", new Vector3(x, 2.4f, -14), new Vector3(.4f, 4.8f, .4f), "Concrete");
            }
            else if (HasWord(key, "Lunar"))
            {
                Sphere(root.transform, "Earth_Horizon", new Vector3(25, 16, 55), 20, "Blue");
                for (int i = 0; i < 24; i++)
                    Sphere(root.transform, "Moon_Rock", new Vector3((i % 6) * 9 - 24, 0, (i / 6) * 12 - 18), 1.8f + i % 3, "Concrete");
                Cube(root.transform, "Lunar_Habitat", new Vector3(-16, 3, 12), new Vector3(14, 6, 12), "Metal");
            }
            else if (HasWord(key, "Space", "Near"))
            {
                Sphere(root.transform, "Earth_Limb", new Vector3(0, -18, 60), 38, "Blue");
                for (int i = 0; i < 80; i++)
                    Sphere(root.transform, "Star", new Vector3(Mathf.Sin(i * 12.989f) * 65, Mathf.Cos(i * 4.123f) * 42, 30 + (i % 9) * 7), .13f, "White");
            }
            else if (HasWord(key, "Stratosphere"))
            {
                for (int i = 0; i < 30; i++)
                    Sphere(root.transform, "Cloud_Mass", new Vector3((i % 6) * 20 - 50, (i / 6) * 4 - 9, 15 + (i % 4) * 13), 7 + i % 3 * 2, "Cloud");
                Cube(root.transform, "Distant_Horizon", new Vector3(0, -33, 100), new Vector3(240, 2, 200), "Blue");
            }
            else if (HasWord(key, "City", "Street"))
            {
                Cube(root.transform, "Road", new Vector3(0, -.05f, 0), new Vector3(90, .2f, 18), "Dark");
                for (int x = -42; x <= 42; x += 14)
                {
                    int h = 13 + (x % 3 == 0 ? 8 : 0);
                    Cube(root.transform, "Building_Left", new Vector3(x, h / 2f, -20), new Vector3(10, h, 10), "Glass");
                    Cube(root.transform, "Building_Right", new Vector3(x, h / 2f, 20), new Vector3(10, h, 10), "Concrete");
                    Cube(root.transform, "Road_Marking", new Vector3(x, .08f, 0), new Vector3(4, .04f, .2f), "White");
                }
            }
            else if (HasWord(key, "Industrial"))
            {
                Cube(root.transform, "Factory_Hall", new Vector3(0, 7, 24), new Vector3(48, 14, 20), "Dark");
                for (int x = -32; x <= 32; x += 16)
                {
                    Cylinder(root.transform, "Storage_Tank", new Vector3(x, 5, 4), 4, 10, "Metal");
                    Cube(root.transform, "Steam_Pipe", new Vector3(x, 2, -8), new Vector3(.5f, .5f, 30), "Metal");
                }
            }
            else if (HasWord(key, "Control"))
            {
                Cube(root.transform, "Control_Wall", new Vector3(0, 4, 18), new Vector3(40, 8, 1), "Dark");
                for (int x = -15; x <= 15; x += 5)
                    Cube(root.transform, "Monitor", new Vector3(x, 3, 17.2f), new Vector3(3, 2, .15f), "Blue");
                Cube(root.transform, "Control_Desk", new Vector3(0, 1, 7), new Vector3(22, 1, 3), "Metal");
            }
            if (HasWord(key, "Portal", "Stinger"))
            {
                for (int i = 0; i < 48; i++)
                {
                    float a = i * Mathf.PI * 2 / 48;
                    GameObject part = Cube(root.transform, "Emerald_Portal_Segment",
                        new Vector3(Mathf.Cos(a) * 6, 3.8f + Mathf.Sin(a) * 6, 4),
                        new Vector3(.9f, .42f, .5f), "Green");
                    part.transform.rotation = Quaternion.Euler(0, 0, a * Mathf.Rad2Deg);
                }
                Cube(root.transform, "Portal_Core_Glow", new Vector3(0, 3.8f, 4.2f), new Vector3(9, 9, .12f), "GreenGlow");
            }
            return root;
        }

        static AnimationClip ActorClip(Shot shot, string actor, int shotIndex)
        {
            float d = shot.endSeconds - shot.startSeconds;
            Vector3 from = BasePos(actor), to = from;
            string title = (shot.title ?? "").ToLowerInvariant();
            bool aerial = HasWord(shot.scene, "Space", "Near", "Lunar", "Stratosphere");
            if (aerial && actor != "Denis")
            {
                from.y = actor == "Arkady" ? 7 : 9;
                to = from + new Vector3(3, 1.5f, 4);
            }
            else if (actor == "Arkady" && HasWord(title, "arriv", "land"))
            {
                from = new Vector3(-5, 7, 1); to = new Vector3(-2, .05f, 0);
            }
            else if (actor == "Homelander" && HasWord(title, "punch", "attack", "strike"))
            {
                from = new Vector3(4, .05f, 1.5f); to = new Vector3(.8f, .05f, 1.5f);
            }
            else if (actor == "Arkady" && HasWord(title, "fight", "battle", "catch"))
            {
                from = new Vector3(-2.8f, .05f, 0); to = new Vector3(-1.2f, .05f, .5f);
            }
            else if (actor == "Denis")
            {
                from = new Vector3(-1 + (shotIndex & 1), 0, -4);
                to = from + new Vector3(1.1f, 0, .5f);
            }

            AnimationClip clip = NewClip("Motion_" + actor + "_" + shot.id);
            Vector3Curves(clip, "m_LocalPosition", from, to, d);
            Quaternion q0 = actor == "Homelander" ? Quaternion.Euler(0, -25, 0) : Quaternion.identity;
            Quaternion q1 = actor == "Homelander" ? Quaternion.Euler(0, -8, 0) : Quaternion.Euler(0, 8, 0);
            QuaternionCurves(clip, "", q0, q1, d);
            FloatCurve(clip, "UpperArm_L", "localEulerAnglesRaw.z", 0, (shotIndex & 1) == 0 ? 26 : -18, d);
            FloatCurve(clip, "UpperArm_R", "localEulerAnglesRaw.z", 0, 12, d);
            FloatCurve(clip, "Head", "localEulerAnglesRaw.y", -5, 5, d);
            return clip;
        }

        static AnimationClip CameraClip(Shot shot, int shotIndex)
        {
            float d = shot.endSeconds - shot.startSeconds;
            Vector3 target = CameraTarget(shot);
            int style = Mathf.Abs(shotIndex) % 5;
            Vector3 offset = style == 0 ? new Vector3(0, 7.5f, -19) :
                             style == 1 ? new Vector3(5.5f, 3.1f, -9) :
                             style == 2 ? new Vector3(-6, 3.8f, -10) :
                             style == 3 ? new Vector3(0, 11, -13) : new Vector3(8, 5, -15);
            Vector3 p0 = target + offset;
            Vector3 p1 = p0 + new Vector3(1.2f, .35f, 1.1f);
            Vector3 p2 = p0 + new Vector3(-1.4f, .1f, 2.1f);
            Vector3 p3 = p0 + new Vector3(0, -.15f, 2.7f);
            AnimationClip clip = NewClip("Camera_" + shot.id);
            Vector3Curves4(clip, "m_LocalPosition", p0, p1, p2, p3, d);
            QuaternionCurves4(clip,
                Quaternion.LookRotation(target - p0),
                Quaternion.LookRotation(target - p1),
                Quaternion.LookRotation(target - p2),
                Quaternion.LookRotation(target - p3), d);
            return clip;
        }

        static Vector3 CameraTarget(Shot s)
        {
            bool a = Has(s.characters, "Arkady"), h = Has(s.characters, "Homelander"), d = Has(s.characters, "Denis");
            if (a && h) return new Vector3(0, 1.7f + (IsAerial(s.scene) ? 8 : 0), 1);
            if (a) return new Vector3(-3, 2.1f + (IsAerial(s.scene) ? 7 : 0), 0);
            if (h) return new Vector3(3, 2.1f + (IsAerial(s.scene) ? 9 : 0), 1);
            if (d) return new Vector3(0, 1.8f, -4);
            return Vector3.up * 2;
        }

        static int ParseShotId(string id) { int value; return int.TryParse(id, out value) ? value : 0; }

        static Vector3 BasePos(string a)
        {
            if (a == "Arkady") return new Vector3(-3, 0, 0);
            if (a == "Homelander") return new Vector3(3, 0, 1.5f);
            return new Vector3(0, 0, -4);
        }

        static bool IsAerial(string s) { return HasWord(s, "Space", "Near", "Lunar", "Stratosphere"); }
        static bool Has(string[] values, string value)
        {
            if (values == null) return false;
            foreach (string v in values) if (string.Equals(v, value, StringComparison.OrdinalIgnoreCase)) return true;
            return false;
        }
        static bool HasWord(string text, params string[] words)
        {
            if (string.IsNullOrEmpty(text)) return false;
            foreach (string w in words) if (text.IndexOf(w, StringComparison.OrdinalIgnoreCase) >= 0) return true;
            return false;
        }
        static string SetKey(string value) { return string.IsNullOrEmpty(value) ? "Unknown_Set" : value.Trim().Replace(" ", "_"); }

        static void Activate(ActivationTrack track, double start, double end)
        {
            TimelineClip c = track.CreateDefaultClip();
            c.start = start; c.duration = end - start; c.displayName = "ACTIVE";
        }
        static void AddAnimation(AnimationTrack track, AnimationClip animation, double start, double end)
        {
            TimelineClip c = track.CreateClip<AnimationPlayableAsset>();
            ((AnimationPlayableAsset)c.asset).clip = animation;
            c.start = start; c.duration = end - start; c.displayName = animation.name;
        }
        static AnimationClip NewClip(string name)
        {
            var c = new AnimationClip { name = name, frameRate = 24, wrapMode = WrapMode.ClampForever, legacy = false };
            return c;
        }
        static void SaveClip(AnimationClip clip, string path)
        {
            if (AssetDatabase.LoadAssetAtPath<AnimationClip>(path) != null) AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(clip, path);
        }
        static void Vector3Curves(AnimationClip c, string property, Vector3 a, Vector3 b, float d)
        {
            FloatCurve(c, "", property + ".x", a.x, b.x, d);
            FloatCurve(c, "", property + ".y", a.y, b.y, d);
            FloatCurve(c, "", property + ".z", a.z, b.z, d);
        }
        static void Vector3Curves4(AnimationClip c, string property, Vector3 a, Vector3 b, Vector3 d1, Vector3 e, float len)
        {
            string[] ax = { "x", "y", "z" };
            float[] x = { a.x, a.y, a.z }, y = { b.x, b.y, b.z }, z = { d1.x, d1.y, d1.z }, w = { e.x, e.y, e.z };
            for (int i = 0; i < 3; i++)
                c.SetCurve("", typeof(Transform), property + "." + ax[i],
                    new AnimationCurve(new Keyframe(0, x[i]), new Keyframe(len * .34f, y[i]), new Keyframe(len * .68f, z[i]), new Keyframe(len, w[i])));
        }
        static void QuaternionCurves(AnimationClip c, string path, Quaternion a, Quaternion b, float d)
        {
            QuaternionCurves4Path(c, path, a, b, b, b, d);
        }
        static void QuaternionCurves4(AnimationClip c, Quaternion a, Quaternion b, Quaternion d1, Quaternion e, float len)
        {
            QuaternionCurves4Path(c, "", a, b, d1, e, len);
        }
        static void QuaternionCurves4Path(AnimationClip c, string path, Quaternion a, Quaternion b, Quaternion d1, Quaternion e, float len)
        {
            string[] ax = { "x", "y", "z", "w" };
            float[] x = { a.x, a.y, a.z, a.w }, y = { b.x, b.y, b.z, b.w };
            float[] z = { d1.x, d1.y, d1.z, d1.w }, w = { e.x, e.y, e.z, e.w };
            for (int i = 0; i < 4; i++)
                c.SetCurve(path, typeof(Transform), "m_LocalRotation." + ax[i],
                    new AnimationCurve(new Keyframe(0, x[i]), new Keyframe(len * .34f, y[i]), new Keyframe(len * .68f, z[i]), new Keyframe(len, w[i])));
            c.EnsureQuaternionContinuity();
        }
        static void FloatCurve(AnimationClip c, string path, string property, float a, float b, float d)
        {
            c.SetCurve(path, typeof(Transform), property, new AnimationCurve(new Keyframe(0, a), new Keyframe(d, b)));
        }

        static GameObject Cube(Transform parent, string name, Vector3 pos, Vector3 size, string mat)
        {
            GameObject g = GameObject.CreatePrimitive(PrimitiveType.Cube);
            g.name = name; g.transform.SetParent(parent, false); g.transform.localPosition = pos; g.transform.localScale = size;
            g.GetComponent<Renderer>().sharedMaterial = MaterialFor(mat); g.GetComponent<Collider>().enabled = false;
            return g;
        }
        static GameObject Sphere(Transform parent, string name, Vector3 pos, float size, string mat)
        {
            GameObject g = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            g.name = name; g.transform.SetParent(parent, false); g.transform.localPosition = pos; g.transform.localScale = Vector3.one * size;
            g.GetComponent<Renderer>().sharedMaterial = MaterialFor(mat); g.GetComponent<Collider>().enabled = false;
            return g;
        }
        static GameObject Cylinder(Transform parent, string name, Vector3 pos, float radius, float height, string mat)
        {
            GameObject g = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            g.name = name; g.transform.SetParent(parent, false); g.transform.localPosition = pos;
            g.transform.localScale = new Vector3(radius * 2, height * .5f, radius * 2);
            g.GetComponent<Renderer>().sharedMaterial = MaterialFor(mat); g.GetComponent<Collider>().enabled = false;
            return g;
        }
        static Material MaterialFor(string key)
        {
            if (Mats.ContainsKey(key)) return Mats[key];
            Color color = key == "Ground" ? new Color(.11f,.12f,.14f) :
                key == "Glass" ? new Color(.06f,.2f,.29f) :
                key == "Wall" ? new Color(.32f,.35f,.39f) :
                key == "Warm" ? new Color(.42f,.32f,.23f) :
                key == "Metal" ? new Color(.28f,.32f,.36f) :
                key == "Dark" ? new Color(.045f,.055f,.07f) :
                key == "Wood" ? new Color(.22f,.13f,.08f) :
                key == "Concrete" ? new Color(.36f,.37f,.38f) :
                key == "Blue" ? new Color(.06f,.22f,.55f) :
                key == "Cloud" ? new Color(.72f,.79f,.86f) :
                key == "White" ? new Color(.86f,.9f,1f) :
                key == "GreenGlow" ? new Color(.04f,1f,.16f) :
                key == "Green" ? new Color(.02f,.68f,.12f) : Color.gray;
            string path = MatPath + "/" + key + ".mat";
            Material m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null)
            {
                Shader shader = Shader.Find("Universal Render Pipeline/Lit");
                if (shader == null) shader = Shader.Find("Standard");
                m = new Material(shader); AssetDatabase.CreateAsset(m, path);
            }
            m.color = color;
            if (key == "GreenGlow" && m.HasProperty("_EmissionColor"))
            {
                m.EnableKeyword("_EMISSION"); m.SetColor("_EmissionColor", color * 3);
            }
            EditorUtility.SetDirty(m); Mats[key] = m; return m;
        }
        static void PrepareMaterials()
        {
            foreach (string s in new[] { "Ground","Glass","Wall","Warm","Metal","Dark","Wood","Concrete","Blue","Cloud","White","Green","GreenGlow" })
                MaterialFor(s);
        }
        static void SetupLighting()
        {
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(.32f,.38f,.5f);
            RenderSettings.ambientEquatorColor = new Color(.22f,.24f,.28f);
            RenderSettings.ambientGroundColor = new Color(.08f,.08f,.1f);
            RenderSettings.fog = true; RenderSettings.fogColor = new Color(.18f,.2f,.24f); RenderSettings.fogDensity = .0015f;
            Light sun = new GameObject("Cinematic_Key_Light").AddComponent<Light>();
            sun.type = LightType.Directional; sun.intensity = 1.25f; sun.color = new Color(1,.82f,.68f);
            sun.shadows = LightShadows.Soft; sun.shadowStrength = .85f; sun.transform.rotation = Quaternion.Euler(38,-28,0);
            QualitySettings.shadowDistance = 250; QualitySettings.shadowResolution = ShadowResolution.High; QualitySettings.shadowCascades = 4;
        }
        static void Folder(string parent, string child)
        {
            string path = parent + "/" + child;
            if (!AssetDatabase.IsValidFolder(path)) AssetDatabase.CreateFolder(parent, child);
        }
    }
}
