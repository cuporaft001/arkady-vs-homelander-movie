using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ArkadyFilm.Editor
{
    public static class FilmLocationBuilder
    {
        private static Material concrete, asphalt, metal, glass, dark, warm, green, water, cloud, hazard, roadPaint;

        [MenuItem("Arkady Film/Build All Location Blockouts")]
        public static void BuildAll()
        {
            EnsureFolders();
            FilmPrevisualizationBuilder.BuildStation();
            CreateMaterials();
            BuildStreet();
            BuildSky();
            BuildIndustrial();
            BuildBridgeRailway();
            FilmCharacterProxyBuilder.BuildAll();
            FilmAnimationBuilder.Build();
            AssetDatabase.SaveAssets();
            FilmProjectValidator.ValidateGeneratedAssets();
            Debug.Log("Four additional location blockouts created. Dynamic shadow lighting is enabled; replace primitives with final assets during art production.");
        }

        private static void EnsureFolders()
        {
            if (!AssetDatabase.IsValidFolder("Assets/Film"))
                AssetDatabase.CreateFolder("Assets", "Film");
            if (!AssetDatabase.IsValidFolder("Assets/Film/Scenes"))
                AssetDatabase.CreateFolder("Assets/Film", "Scenes");
            if (!AssetDatabase.IsValidFolder("Assets/Film/Materials"))
                AssetDatabase.CreateFolder("Assets/Film", "Materials");
        }

        private static void CreateMaterials()
        {
            concrete = Make("Concrete", new Color(0.34f, 0.35f, 0.36f));
            asphalt = Make("Asphalt", new Color(0.12f, 0.13f, 0.15f));
            metal = Make("Metal", new Color(0.27f, 0.31f, 0.35f), 0.72f);
            glass = Make("Blue Glass", new Color(0.10f, 0.24f, 0.31f), 0.18f);
            dark = Make("Dark Metal", new Color(0.055f, 0.065f, 0.075f), 0.55f);
            warm = Make("Warm Concrete", new Color(0.42f, 0.32f, 0.23f));
            green = Make("Industrial Green", new Color(0.20f, 0.29f, 0.23f), 0.25f);
            water = Make("River", new Color(0.035f, 0.12f, 0.18f), 0.35f);
            cloud = Make("Cloud", new Color(0.72f, 0.79f, 0.86f));
            hazard = Make("Signal Red", new Color(0.8f, 0.025f, 0.015f), 0f, true);
            roadPaint = Make("Road Paint", new Color(0.78f, 0.78f, 0.72f));
        }

        private static void BuildStreet()
        {
            var s = NewScene("City_Street");
            Ground("Street_Ground", new Vector3(0, -0.25f, 0), new Vector3(100, 0.5f, 42), asphalt);
            Cube("Left_Sidewalk", new Vector3(0, 0.05f, -9), new Vector3(100, 0.5f, 5), concrete);
            Cube("Right_Sidewalk", new Vector3(0, 0.05f, 9), new Vector3(100, 0.5f, 5), concrete);
            for (int i = -42; i <= 42; i += 14)
            {
                Building("West_Block_" + i, new Vector3(i, 0, -20), new Vector3(10, RandomHeight(i), 9), i % 2 == 0 ? glass : warm);
                Building("East_Block_" + i, new Vector3(i, 0, 20), new Vector3(10, RandomHeight(i + 3), 9), i % 2 == 0 ? warm : glass);
            }
            for (int i = -42; i <= 42; i += 8)
                Cube("Road_Marking", new Vector3(i, 0.015f, 0), new Vector3(4, 0.025f, 0.22f), roadPaint);
            StreetLamp(new Vector3(-22, 0, -7)); StreetLamp(new Vector3(18, 0, 7));
            VehicleBlockout("Abandoned_Car_A", new Vector3(-7, 0, 3));
            VehicleBlockout("Abandoned_Car_B", new Vector3(13, 0, -3));
            Finish(s, new Vector3(0, 10, -38), new Vector3(0, 3, 0), new Color(1f, 0.72f, 0.48f), 1.15f, true);
        }

        private static void BuildSky()
        {
            var s = NewScene("Stratosphere_Aerial");
            RenderSettings.skybox = null;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(0.38f, 0.48f, 0.62f);
            RenderSettings.fog = true;
            RenderSettings.fogColor = new Color(0.48f, 0.63f, 0.78f);
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogStartDistance = 45;
            RenderSettings.fogEndDistance = 240;
            for (int i = 0; i < 28; i++)
            {
                float x = (i % 7 - 3) * 24f;
                float y = (i / 7) * 13f - 12f;
                float z = 35f + (i % 3) * 28f;
                var c = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                c.name = "Volumetric_Cloud_Blockout_" + i;
                c.transform.position = new Vector3(x, y, z);
                c.transform.localScale = new Vector3(25 + (i % 4) * 8, 5 + (i % 3) * 3, 13 + (i % 5) * 4);
                c.GetComponent<Renderer>().sharedMaterial = cloud;
                c.GetComponent<Collider>().enabled = false;
            }
            Cube("Distant_Horizon", new Vector3(0, -55, 150), new Vector3(260, 2, 260), new Material(Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard")) { color = new Color(0.22f, 0.35f, 0.48f) });
            Finish(s, new Vector3(0, 7, -25), new Vector3(0, 0, 45), new Color(0.78f, 0.88f, 1f), 1.5f, false);
        }

        private static void BuildIndustrial()
        {
            var s = NewScene("Industrial_Zone");
            Ground("Factory_Yard", new Vector3(0, -0.3f, 0), new Vector3(100, 0.6f, 70), concrete);
            Building("Main_Factory_Hall", new Vector3(0, 0, 22), new Vector3(42, 15, 18), dark);
            for (int i = -15; i <= 15; i += 10)
            {
                Cube("Factory_Window_Band", new Vector3(i, 7, 12.7f), new Vector3(5, 2, 0.2f), glass);
                Cube("Roof_Support", new Vector3(i, 15, 22), new Vector3(0.7f, 2, 17), metal);
            }
            Tank("Storage_Tank_A", new Vector3(-28, 0, 12), 5, 12);
            Tank("Storage_Tank_B", new Vector3(-15, 0, 25), 4, 10);
            Tank("Storage_Tank_C", new Vector3(30, 0, 12), 6, 14);
            Crane(new Vector3(25, 0, -22));
            for (int i = -35; i <= 35; i += 10)
                Cube("Pipe_Run", new Vector3(i, 2.3f, -8), new Vector3(0.35f, 0.35f, 26), metal);
            Cube("Hazard_Zone_Marking", new Vector3(0, 0.02f, -25), new Vector3(24, 0.04f, 0.35f), hazard);
            Finish(s, new Vector3(-35, 15, -48), new Vector3(0, 4, 5), new Color(1f, 0.68f, 0.42f), 1.3f, true);
        }

        private static void BuildBridgeRailway()
        {
            var s = NewScene("Bridge_Railway_Finale");
            Ground("Bridge_Deck", new Vector3(0, -0.2f, 0), new Vector3(110, 0.4f, 20), concrete);
            Cube("River_Left", new Vector3(0, -8, -24), new Vector3(180, 0.3f, 30), water);
            Cube("River_Right", new Vector3(0, -8, 24), new Vector3(180, 0.3f, 30), water);
            for (int x = -48; x <= 48; x += 12)
            {
                Cube("Bridge_Pylon", new Vector3(x, 5, -8), new Vector3(1.1f, 11, 1.1f), metal);
                Cube("Bridge_Pylon", new Vector3(x, 5, 8), new Vector3(1.1f, 11, 1.1f), metal);
                Cube("Bridge_Railing", new Vector3(x, 1.1f, -9.6f), new Vector3(12, 0.35f, 0.35f), dark);
                Cube("Bridge_Railing", new Vector3(x, 1.1f, 9.6f), new Vector3(12, 0.35f, 0.35f), dark);
            }
            Cube("Rail_Bed", new Vector3(0, 0.12f, 0), new Vector3(110, 0.3f, 5), dark);
            for (int x = -50; x <= 50; x += 3)
                Cube("Rail_Sleeper", new Vector3(x, 0.35f, 0), new Vector3(0.25f, 0.25f, 4.8f), warm);
            Cube("Rail_Left", new Vector3(0, 0.55f, -1.45f), new Vector3(110, 0.18f, 0.18f), metal);
            Cube("Rail_Right", new Vector3(0, 0.55f, 1.45f), new Vector3(110, 0.18f, 0.18f), metal);
            Signal(new Vector3(34, 0, 4));
            Finish(s, new Vector3(-12, 12, -35), new Vector3(4, 0, 0), new Color(0.75f, 0.82f, 1f), 1.25f, true);
        }

        private static Scene NewScene(string name)
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            scene.name = name;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(0.38f, 0.42f, 0.48f);
            RenderSettings.ambientEquatorColor = new Color(0.22f, 0.23f, 0.25f);
            RenderSettings.ambientGroundColor = new Color(0.10f, 0.10f, 0.11f);
            RenderSettings.fog = true;
            RenderSettings.fogColor = new Color(0.27f, 0.29f, 0.32f);
            RenderSettings.fogDensity = 0.0035f;
            return scene;
        }

        private static void Finish(Scene scene, Vector3 cameraPos, Vector3 lookAt, Color lightColor, float intensity, bool shadows)
        {
            var sun = new GameObject("Cinematic_Key_Light").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.color = lightColor;
            sun.intensity = intensity;
            sun.shadows = shadows ? LightShadows.Soft : LightShadows.None;
            sun.shadowStrength = 0.88f;
            sun.shadowBias = 0.045f;
            sun.shadowNormalBias = 0.35f;
            sun.transform.rotation = Quaternion.Euler(42, -32, 0);
            QualitySettings.shadowDistance = 220;
            QualitySettings.shadowResolution = ShadowResolution.High;
            QualitySettings.shadowCascades = 4;

            var fill = new GameObject("Soft_Fill_Light").AddComponent<Light>();
            fill.type = LightType.Directional;
            fill.color = new Color(0.55f, 0.68f, 1f);
            fill.intensity = 0.28f;
            fill.shadows = LightShadows.None;
            fill.transform.rotation = Quaternion.Euler(25, 145, 0);

            var cam = new GameObject("Cinematic_Camera").AddComponent<Camera>();
            cam.transform.position = cameraPos;
            cam.transform.LookAt(lookAt);
            cam.fieldOfView = 42;
            cam.allowHDR = true;
            cam.allowMSAA = true;
            cam.gameObject.tag = "MainCamera";
            cam.gameObject.AddComponent<AudioListener>();

            var root = new GameObject("Film_Sequence");
            root.AddComponent<ArkadyFilm.FilmSequenceController>();
            root.AddComponent<UnityEngine.Playables.PlayableDirector>();
            EditorSceneManager.SaveScene(scene, "Assets/Film/Scenes/" + scene.name + ".unity");
        }

        private static void Ground(string name, Vector3 pos, Vector3 scale, Material mat)
        {
            Cube(name, pos, scale, mat);
        }

        private static void Building(string name, Vector3 pos, Vector3 scale, Material mat)
        {
            Cube(name, pos + Vector3.up * (scale.y * 0.5f), scale, mat);
            for (float y = 3; y < scale.y - 1; y += 3)
                for (float x = -scale.x * 0.35f; x <= scale.x * 0.35f; x += 3)
                    Cube(name + "_Window", pos + new Vector3(x, y, -scale.z * 0.501f), new Vector3(1.2f, 1.4f, 0.08f), glass);
        }

        private static void StreetLamp(Vector3 p)
        {
            Cylinder("Street_Lamp_Post", p + new Vector3(0, 3, 0), new Vector3(0.14f, 3, 0.14f), dark);
            Cube("Street_Lamp_Arm", p + new Vector3(0.8f, 5.7f, 0), new Vector3(1.7f, 0.12f, 0.12f), metal);
            var lamp = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            lamp.name = "Street_Lamp_Glow";
            lamp.transform.position = p + new Vector3(1.5f, 5.55f, 0);
            lamp.transform.localScale = Vector3.one * 0.35f;
            lamp.GetComponent<Renderer>().sharedMaterial = hazard;
            lamp.GetComponent<Collider>().enabled = false;
        }

        private static void VehicleBlockout(string name, Vector3 p)
        {
            Cube(name + "_Body", p + new Vector3(0, 0.7f, 0), new Vector3(4.5f, 1.1f, 2.1f), metal);
            Cube(name + "_Cabin", p + new Vector3(0.2f, 1.55f, 0), new Vector3(2.3f, 0.8f, 1.8f), glass);
            for (int x = -1; x <= 1; x += 2)
                for (int z = -1; z <= 1; z += 2)
                    Cylinder(name + "_Wheel", p + new Vector3(x * 1.4f, 0.4f, z * 1.05f), new Vector3(0.45f, 0.25f, 0.45f), dark);
        }

        private static void Tank(string name, Vector3 p, float radius, float height)
        {
            Cylinder(name, p + Vector3.up * (height * 0.5f), new Vector3(radius * 2, height * 0.5f, radius * 2), green);
            Cylinder(name + "_Top", p + Vector3.up * (height + 0.2f), new Vector3(radius * 2, 0.2f, radius * 2), metal);
        }

        private static void Crane(Vector3 p)
        {
            Cube("Crane_Tower", p + new Vector3(0, 10, 0), new Vector3(1.2f, 20, 1.2f), hazard);
            Cube("Crane_Boom", p + new Vector3(0, 20, 0), new Vector3(25, 0.8f, 0.8f), metal);
            Cube("Crane_Counter_Boom", p + new Vector3(-12, 18, 0), new Vector3(7, 0.7f, 0.7f), dark);
        }

        private static void Signal(Vector3 p)
        {
            Cylinder("Rail_Signal_Post", p + Vector3.up * 3, new Vector3(0.18f, 3, 0.18f), dark);
            var lamp = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            lamp.name = "Red_Signal_Lamp";
            lamp.transform.position = p + Vector3.up * 6;
            lamp.transform.localScale = Vector3.one * 0.7f;
            lamp.GetComponent<Renderer>().sharedMaterial = hazard;
        }

        private static void Cylinder(string name, Vector3 pos, Vector3 scale, Material mat)
        {
            var o = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            o.name = name; o.transform.position = pos; o.transform.localScale = scale;
            o.GetComponent<Renderer>().sharedMaterial = mat;
        }

        private static GameObject Cube(string name, Vector3 pos, Vector3 scale, Material mat)
        {
            var o = GameObject.CreatePrimitive(PrimitiveType.Cube);
            o.name = name; o.transform.position = pos; o.transform.localScale = scale;
            o.GetComponent<Renderer>().sharedMaterial = mat;
            return o;
        }

        private static float RandomHeight(int seed)
        {
            return 18 + Mathf.Abs(seed * 17 % 29);
        }

        private static Material Make(string name, Color color, float metallic = 0f, bool emission = false)
        {
            var shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) shader = Shader.Find("Standard");
            string assetPath = "Assets/Film/Materials/" + name.Replace(" ", "_") + ".mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(assetPath);
            if (mat == null)
            {
                mat = new Material(shader);
                AssetDatabase.CreateAsset(mat, assetPath);
            }
            mat.name = name;
            mat.shader = shader;
            mat.color = color;
            if (mat.HasProperty("_Metallic")) mat.SetFloat("_Metallic", metallic);
            if (emission && mat.HasProperty("_EmissionColor"))
            {
                mat.EnableKeyword("_EMISSION");
                mat.SetColor("_EmissionColor", color * 2.2f);
            }
            EditorUtility.SetDirty(mat);
            return mat;
        }
    }
}