using System;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Playables;
using UnityEngine.SceneManagement;
using UnityEngine.Timeline;

namespace ArkadyFilm.Editor
{
    public static class FilmCinematicAssemblyValidator
    {
        const string ScenePath = "Assets/Film/Scenes/Film_Assembly.unity";

        [MenuItem("Arkady Film/Validate 30-Minute Cinematic Assembly")]
        public static void Validate()
        {
            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath) == null)
            {
                Debug.LogError("[Assembly] Film_Assembly.unity not found. Build it first.");
                return;
            }
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            int errors = 0;
            PlayableDirector director = UnityEngine.Object.FindObjectOfType<PlayableDirector>();
            TimelineAsset timeline = director == null ? null : director.playableAsset as TimelineAsset;
            if (timeline == null) { Debug.LogError("[Assembly] Master Timeline is not assigned."); errors++; }
            if (Camera.main == null) { Debug.LogError("[Assembly] Main camera missing."); errors++; }
            if (timeline != null)
            {
                var tracks = timeline.GetOutputTracks().ToList();
                var camera = tracks.FirstOrDefault(t => t.name.StartsWith("CAMERA"));
                if (camera == null || camera.GetClips().Count() != 41)
                { Debug.LogError("[Assembly] Expected 41 camera clips."); errors++; }
                foreach (string actor in new[] { "Arkady", "Homelander", "Denis" })
                {
                    var track = tracks.FirstOrDefault(t => t.name == "PERFORMANCE — " + actor);
                    if (track == null || !track.GetClips().Any())
                    { Debug.LogError("[Assembly] Actor motion track missing: " + actor); errors++; }
                }
                if (Math.Abs(timeline.duration - 1800d) > .1d)
                { Debug.LogError("[Assembly] Timeline duration is " + timeline.duration + "s, not 1800s."); errors++; }
                if (tracks.Count(t => t.name.StartsWith("SET —")) < 5)
                { Debug.LogError("[Assembly] Too few staged sets."); errors++; }
            }
            if (errors == 0) Debug.Log("[Assembly] PASS — 41 camera clips, three actor tracks, multiple location tracks and 30:00 Timeline.");
            else Debug.LogError("[Assembly] FAIL — " + errors + " issue(s).");
        }
    }
}
