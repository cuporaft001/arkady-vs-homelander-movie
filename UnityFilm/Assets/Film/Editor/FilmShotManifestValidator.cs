using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace ArkadyFilm.Editor
{
    /// <summary>
    /// Validates the canonical 30-minute production manifest before Timeline assembly.
    /// This checks the editorial plan, not completed scene rendering.
    /// </summary>
    public static class FilmShotManifestValidator
    {
        private const string ManifestPath = "Assets/Film/Data/FilmShotManifest.json";
        private const float Epsilon = 0.001f;

        [Serializable] private sealed class ManifestRoot
        {
            public int schemaVersion;
            public string title;
            public float runtimeSeconds;
            public string aspectRatio;
            public ResolutionData resolution;
            public int frameRate;
            public string language;
            public string engine;
            public string renderPipeline;
            public bool musicEnabled;
            public ShotData[] shots;
        }

        [Serializable] private sealed class ResolutionData
        {
            public int width;
            public int height;
        }

        [Serializable] private sealed class ShotData
        {
            public string id;
            public float startSeconds;
            public float endSeconds;
            public string scene;
            public string title;
            public string description;
            public string[] characters;
            public string dialogueSource;
            public string audioMode;
            public string music;
        }

        [MenuItem("Arkady Film/Validate 30-Minute Shot Manifest")]
        public static void Validate()
        {
            if (!File.Exists(ManifestPath))
            {
                Debug.LogError("[Film Manifest] Missing " + ManifestPath);
                return;
            }

            ManifestRoot data;
            try
            {
                data = JsonUtility.FromJson<ManifestRoot>(File.ReadAllText(ManifestPath));
            }
            catch (Exception exception)
            {
                Debug.LogError("[Film Manifest] JSON parse failed: " + exception.Message);
                return;
            }

            if (data == null || data.shots == null)
            {
                Debug.LogError("[Film Manifest] JSON does not contain a shots array.");
                return;
            }

            int errors = 0;
            if (data.schemaVersion != 1) { Debug.LogError("[Film Manifest] Unsupported schema version."); errors++; }
            if (Mathf.Abs(data.runtimeSeconds - 1800f) > Epsilon) { Debug.LogError("[Film Manifest] Runtime must be 1800 seconds."); errors++; }
            if (data.aspectRatio != "9:16") { Debug.LogError("[Film Manifest] Aspect ratio must be 9:16."); errors++; }
            if (data.resolution == null || data.resolution.width != 1080 || data.resolution.height != 1920)
            { Debug.LogError("[Film Manifest] Resolution must be 1080x1920."); errors++; }
            if (data.frameRate != 24) { Debug.LogError("[Film Manifest] Frame rate must be 24."); errors++; }
            if (data.engine != "Unity") { Debug.LogError("[Film Manifest] Visual production engine must be Unity."); errors++; }
            if (data.musicEnabled) { Debug.LogError("[Film Manifest] Music must remain disabled for this production pass."); errors++; }
            if (data.shots.Length != 41) { Debug.LogError("[Film Manifest] Expected 41 story sequences, got " + data.shots.Length + "."); errors++; }

            var ids = new HashSet<string>();
            float cursor = 0f;
            foreach (var shot in data.shots)
            {
                if (shot == null) { Debug.LogError("[Film Manifest] Null sequence entry."); errors++; continue; }
                if (string.IsNullOrEmpty(shot.id) || !ids.Add(shot.id))
                { Debug.LogError("[Film Manifest] Empty or duplicate sequence ID: " + shot.id); errors++; }
                if (Mathf.Abs(shot.startSeconds - cursor) > Epsilon)
                {
                    Debug.LogError("[Film Manifest] Time gap or overlap before " + shot.id +
                                   ": expected " + cursor + ", got " + shot.startSeconds);
                    errors++;
                }
                if (shot.endSeconds <= shot.startSeconds)
                { Debug.LogError("[Film Manifest] Invalid duration for " + shot.id); errors++; }
                if (string.IsNullOrEmpty(shot.scene) || string.IsNullOrEmpty(shot.description))
                { Debug.LogError("[Film Manifest] Missing scene/description for " + shot.id); errors++; }
                if (shot.characters == null || shot.characters.Length == 0)
                { Debug.LogError("[Film Manifest] No character/subject assigned to " + shot.id); errors++; }
                if (shot.music != "none")
                { Debug.LogError("[Film Manifest] Music must be none in " + shot.id); errors++; }
                cursor = shot.endSeconds;
            }

            if (Mathf.Abs(cursor - data.runtimeSeconds) > Epsilon)
            { Debug.LogError("[Film Manifest] Final end time is " + cursor + ", expected " + data.runtimeSeconds); errors++; }

            if (errors == 0)
                Debug.Log("[Film Manifest] PASS — " + data.shots.Length +
                          " sequences, continuous 30:00 runtime, 9:16 at 24 fps, Unity pipeline, music disabled.");
            else
                Debug.LogError("[Film Manifest] FAIL — " + errors + " issue(s).");
        }
    }
}
