using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ArkadyFilm.Editor
{
    /// <summary>
    /// Creates reusable, editable silhouette proxies. These are staging models,
    /// not final scanned/sculpted character assets or production rigs.
    /// </summary>
    public static class FilmCharacterProxyBuilder
    {
        private const string PrefabFolder = "Assets/Film/Prefabs";
        private const string MaterialFolder = "Assets/Film/Materials";
        private const string SceneFolder = "Assets/Film/Scenes";

        [MenuItem("Arkady Film/Build Character Proxy Prefabs")]
        public static void BuildAll()
        {
            EnsureFolder("Assets", "Film");
            EnsureFolder("Assets/Film", "Prefabs");
            EnsureFolder("Assets/Film", "Materials");
            EnsureFolder("Assets/Film", "Scenes");

            var arkady = BuildHero("Arkady_Proxy", true);
            var homelander = BuildHero("Homelander_Proxy", false);
            var denis = BuildWitness("Denis_Proxy");

            PrefabUtility.SaveAsPrefabAsset(arkady, PrefabFolder + "/Arkady_Proxy.prefab");
            PrefabUtility.SaveAsPrefabAsset(homelander, PrefabFolder + "/Homelander_Proxy.prefab");
            PrefabUtility.SaveAsPrefabAsset(denis, PrefabFolder + "/Denis_Proxy.prefab");
            Object.DestroyImmediate(arkady);
            Object.DestroyImmediate(homelander);
            Object.DestroyImmediate(denis);

            AttachToScenes();
            AssetDatabase.SaveAssets();
            Debug.Log("Three editable character proxy prefabs created and placed in all location scenes.");
        }

        private static GameObject BuildHero(string name, bool arkady)
        {
            var root = new GameObject(name);
            var suit = Mat(arkady ? "Arkady Blue Suit" : "Homelander Navy Suit",
                arkady ? new Color(.025f,.10f,.48f) : new Color(.018f,.055f,.13f), .18f);
            var skin = Mat("Character Skin", new Color(.67f,.47f,.35f));
            var trim = Mat(arkady ? "Arkady Red" : "Homelander Gold",
                arkady ? new Color(.78f,.025f,.035f) : new Color(.78f,.56f,.16f), .35f);
            var dark = Mat("Boots and Gloves", new Color(.035f,.04f,.05f), .12f);

            Part(root,"Torso",new Vector3(0,1.55f,0),new Vector3(.78f,1.05f,.42f),suit);
            Part(root,"Chest",new Vector3(0,1.86f,.015f),new Vector3(.88f,.56f,.45f),suit);
            Part(root,"Head",new Vector3(0,2.48f,0),new Vector3(.43f,.5f,.4f),skin);
            Part(root,"Neck",new Vector3(0,2.2f,0),new Vector3(.2f,.22f,.2f),skin);
            Part(root,"UpperArm_L",new Vector3(-.57f,1.75f,0),new Vector3(.3f,.67f,.32f),suit);
            Part(root,"UpperArm_R",new Vector3(.57f,1.75f,0),new Vector3(.3f,.67f,.32f),suit);
            Part(root,"Forearm_L",new Vector3(-.61f,1.12f,.02f),new Vector3(.27f,.55f,.29f),suit);
            Part(root,"Forearm_R",new Vector3(.61f,1.12f,.02f),new Vector3(.27f,.55f,.29f),suit);
            Part(root,"Glove_L",new Vector3(-.61f,.82f,.02f),new Vector3(.28f,.18f,.3f),dark);
            Part(root,"Glove_R",new Vector3(.61f,.82f,.02f),new Vector3(.28f,.18f,.3f),dark);
            Part(root,"Thigh_L",new Vector3(-.22f,.62f,0),new Vector3(.32f,.75f,.36f),suit);
            Part(root,"Thigh_R",new Vector3(.22f,.62f,0),new Vector3(.32f,.75f,.36f),suit);
            Part(root,"Boot_L",new Vector3(-.22f,.13f,.07f),new Vector3(.34f,.28f,.48f),dark);
            Part(root,"Boot_R",new Vector3(.22f,.13f,.07f),new Vector3(.34f,.28f,.48f),dark);

            if (arkady)
            {
                Part(root,"Cape",new Vector3(0,1.36f,-.36f),new Vector3(1.02f,1.55f,.07f),trim);
                Part(root,"Train_Emblem_Horizontal",new Vector3(0,1.82f,.25f),new Vector3(.42f,.10f,.055f),Mat("Emblem Gold",new Color(1f,.72f,.12f)));
                Part(root,"Train_Emblem_Vertical",new Vector3(0,1.91f,.25f),new Vector3(.10f,.22f,.055f),Mat("Emblem Gold",new Color(1f,.72f,.12f)));
                Part(root,"Belt",new Vector3(0,1.02f,0),new Vector3(.8f,.12f,.44f),dark);
            }
            else
            {
                Part(root,"Cape",new Vector3(0,1.38f,-.36f),new Vector3(1.08f,1.55f,.07f),Mat("Homelander Cape",new Color(.025f,.035f,.11f)));
                Part(root,"ShoulderArmor_L",new Vector3(-.58f,2.02f,0),new Vector3(.48f,.22f,.46f),trim);
                Part(root,"ShoulderArmor_R",new Vector3(.58f,2.02f,0),new Vector3(.48f,.22f,.46f),trim);
                Part(root,"Chest_Stripe",new Vector3(0,1.55f,.235f),new Vector3(.09f,.7f,.035f),trim);
                Part(root,"Belt",new Vector3(0,1.02f,0),new Vector3(.8f,.12f,.44f),trim);
            }
            return root;
        }

        private static GameObject BuildWitness(string name)
        {
            var root = new GameObject(name);
            var coat = Mat("Denis Dark Coat",new Color(.12f,.15f,.18f),.05f);
            var shirt = Mat("Denis Shirt",new Color(.42f,.45f,.48f));
            var skin = Mat("Denis Skin",new Color(.62f,.43f,.32f));
            var trousers = Mat("Denis Trousers",new Color(.08f,.09f,.11f));
            Part(root,"Torso",new Vector3(0,1.45f,0),new Vector3(.65f,1.05f,.36f),coat);
            Part(root,"Shirt",new Vector3(0,1.62f,.19f),new Vector3(.27f,.65f,.05f),shirt);
            Part(root,"Head",new Vector3(0,2.35f,0),new Vector3(.4f,.48f,.38f),skin);
            Part(root,"UpperArm_L",new Vector3(-.48f,1.45f,0),new Vector3(.22f,.9f,.25f),coat);
            Part(root,"UpperArm_R",new Vector3(.48f,1.45f,0),new Vector3(.22f,.9f,.25f),coat);
            Part(root,"Thigh_L",new Vector3(-.19f,.48f,0),new Vector3(.27f,.9f,.3f),trousers);
            Part(root,"Thigh_R",new Vector3(.19f,.48f,0),new Vector3(.27f,.9f,.3f),trousers);
            Part(root,"Shoes",new Vector3(0,.08f,.06f),new Vector3(.55f,.16f,.4f),Mat("Denis Shoes",new Color(.035f,.035f,.04f)));
            Part(root,"Evidence_Bag",new Vector3(.56f,.95f,-.08f),new Vector3(.3f,.38f,.16f),Mat("Evidence Bag",new Color(.22f,.12f,.07f)));
            return root;
        }

        private static void AttachToScenes()
        {
            string[] scenes = { "Station_Previs", "City_Street", "Stratosphere_Aerial", "Industrial_Zone", "Bridge_Railway_Finale" };
            foreach (var sceneName in scenes)
            {
                string path = SceneFolder + "/" + sceneName + ".unity";
                var sceneAsset = AssetDatabase.LoadAssetAtPath<SceneAsset>(path);
                if (sceneAsset == null) continue;
                var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
                RemoveExisting(scene, "Arkady_Proxy");
                RemoveExisting(scene, "Homelander_Proxy");
                RemoveExisting(scene, "Denis_Proxy");

                var a = PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(PrefabFolder + "/Arkady_Proxy.prefab")) as GameObject;
                var h = PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(PrefabFolder + "/Homelander_Proxy.prefab")) as GameObject;
                var d = PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(PrefabFolder + "/Denis_Proxy.prefab")) as GameObject;
                a.transform.position = new Vector3(-4,0,0);
                h.transform.position = new Vector3(4,0,2);
                d.transform.position = new Vector3(0,0,-3);
                if (sceneName == "Stratosphere_Aerial") { a.transform.position = new Vector3(-4,0,0); h.transform.position = new Vector3(4,2,8); d.transform.position = new Vector3(0,-15,0); }
                if (sceneName == "Bridge_Railway_Finale") { a.transform.position = new Vector3(-8,0,0); h.transform.position = new Vector3(8,0,0); d.transform.position = new Vector3(0,0,-5); }
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
            }
        }

        private static void RemoveExisting(Scene scene, string name)
        {
            foreach (var root in scene.GetRootGameObjects())
                if (root.name == name) Object.DestroyImmediate(root);
        }

        private static GameObject Part(GameObject root,string name,Vector3 pos,Vector3 scale,Material mat)
        {
            PrimitiveType shape = PrimitiveType.Cube;
            if (name == "Head") shape = PrimitiveType.Sphere;
            else if (name == "Neck" || name.Contains("Arm") || name.Contains("Forearm") || name.Contains("Thigh"))
                shape = PrimitiveType.Capsule;

            var o = GameObject.CreatePrimitive(shape);
            o.name = name; o.transform.SetParent(root.transform,false);
            o.transform.localPosition = pos; o.transform.localScale = scale;
            o.GetComponent<Renderer>().sharedMaterial = mat;
            return o;
        }

        private static Material Mat(string name,Color color,float metallic=0)
        {
            var shader=Shader.Find("Universal Render Pipeline/Lit");
            if(shader==null) shader=Shader.Find("Standard");
            string path=MaterialFolder+"/"+name.Replace(" ","_")+".mat";
            var m=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(m==null){m=new Material(shader);AssetDatabase.CreateAsset(m,path);}
            m.shader=shader;m.color=color;
            if(m.HasProperty("_Metallic"))m.SetFloat("_Metallic",metallic);
            EditorUtility.SetDirty(m);
            return m;
        }

        private static void EnsureFolder(string parent,string child)
        {
            string path=parent+"/"+child;
            if(!AssetDatabase.IsValidFolder(path))AssetDatabase.CreateFolder(parent,child);
        }
    }
}