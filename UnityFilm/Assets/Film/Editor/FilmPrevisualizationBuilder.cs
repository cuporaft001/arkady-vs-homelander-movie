using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ArkadyFilm.Editor
{
    public static class FilmPrevisualizationBuilder
    {
        [MenuItem("Arkady Film/Build Station Previsualization")]
        public static void BuildStation()
        {
            EnsureFolder("Assets/Film", "Scenes");
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            RenderSettings.ambientLight = new Color(0.28f, 0.30f, 0.34f);
            RenderSettings.fog = true;
            RenderSettings.fogColor = new Color(0.20f, 0.23f, 0.28f);
            RenderSettings.fogDensity = 0.012f;

            Cube("Platform_Ground", new Vector3(0, -0.35f, 0), new Vector3(34, 0.7f, 16), new Color(0.20f,0.21f,0.22f));
            Cube("Track_Bed", new Vector3(0,-0.18f,8), new Vector3(34,0.35f,5), new Color(0.12f,0.12f,0.13f));
            for (int i=-15;i<=15;i+=3) Cube("Rail_Sleeper",new Vector3(i,0.02f,8),new Vector3(0.22f,0.16f,4.6f),new Color(0.24f,0.16f,0.10f));
            Cube("Rail_Left",new Vector3(0,0.16f,6.5f),new Vector3(34,0.18f,0.18f),new Color(0.42f,0.44f,0.46f));
            Cube("Rail_Right",new Vector3(0,0.16f,9.5f),new Vector3(34,0.18f,0.18f),new Color(0.42f,0.44f,0.46f));

            Cube("Station_Building",new Vector3(0,2.2f,-7.4f),new Vector3(25,5,1.2f),new Color(0.34f,0.31f,0.27f));
            Cube("Station_Roof",new Vector3(0,5.1f,-7.4f),new Vector3(27,0.35f,3),new Color(0.13f,0.16f,0.19f));
            for(int i=-10;i<=10;i+=5) Cube("Station_Pillar",new Vector3(i,2.4f,-5.7f),new Vector3(0.35f,4.8f,0.35f),new Color(0.55f,0.52f,0.46f));

            var signal = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            signal.name="Rail_Signal_Post"; signal.transform.position=new Vector3(11,2.1f,5.4f);
            signal.transform.localScale=new Vector3(0.18f,2.1f,0.18f);
            signal.GetComponent<Renderer>().sharedMaterial=Mat(new Color(0.18f,0.18f,0.18f));
            Sphere("Signal_Red_Lamp",new Vector3(11,4.1f,5.4f),0.55f,new Color(0.9f,0.03f,0.02f),true);

            var key = new GameObject("Key_Light").AddComponent<Light>();
            key.type=LightType.Directional; key.intensity=1.25f; key.color=new Color(1f,0.78f,0.58f);
            key.shadows=LightShadows.Soft; key.shadowStrength=0.9f;
            key.shadowBias=0.045f; key.shadowNormalBias=0.35f;
            key.transform.rotation=Quaternion.Euler(38,-28,0);
            QualitySettings.shadowDistance=120;
            QualitySettings.shadowResolution=ShadowResolution.High;
            QualitySettings.shadowCascades=4;

            var camera = new GameObject("Cinematic_Camera").AddComponent<Camera>();
            camera.transform.position=new Vector3(0,7,-19);
            camera.transform.rotation=Quaternion.Euler(14,0,0);
            camera.fieldOfView=48;
            camera.gameObject.tag="MainCamera";
            camera.gameObject.AddComponent<AudioListener>();

            var root = new GameObject("Film_Sequence");
            root.AddComponent<FilmSequenceController>();
            root.AddComponent<UnityEngine.Playables.PlayableDirector>();

            EditorSceneManager.SaveScene(scene,"Assets/Film/Scenes/Station_Previs.unity");
            AssetDatabase.SaveAssets();
            Debug.Log("Station previsualization created. Replace blockout geometry with final character/environment assets before final rendering.");
        }

        private static void EnsureFolder(string parent, string child)
        {
            string path = parent + "/" + child;
            if (!AssetDatabase.IsValidFolder(parent))
                AssetDatabase.CreateFolder("Assets", "Film");
            if (!AssetDatabase.IsValidFolder(path))
                AssetDatabase.CreateFolder(parent, child);
        }

        private static GameObject Cube(string n,Vector3 p,Vector3 s,Color c)
        {
            var g=GameObject.CreatePrimitive(PrimitiveType.Cube); g.name=n; g.transform.position=p; g.transform.localScale=s;
            g.GetComponent<Renderer>().sharedMaterial=Mat(c); return g;
        }
        private static GameObject Sphere(string n,Vector3 p,float s,Color c,bool emissive=false)
        {
            var g=GameObject.CreatePrimitive(PrimitiveType.Sphere); g.name=n; g.transform.position=p; g.transform.localScale=Vector3.one*s;
            var m=Mat(c); if(emissive){m.EnableKeyword("_EMISSION");m.SetColor("_EmissionColor",c*3f);} g.GetComponent<Renderer>().sharedMaterial=m; return g;
        }
        private static Material Mat(Color c)
        {
            var shader=Shader.Find("Universal Render Pipeline/Lit");
            if(shader==null) shader=Shader.Find("Standard");
            var m=new Material(shader); m.color=c; return m;
        }
    }
}
