using System;
using System.Diagnostics;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Playables;
using UnityEngine.SceneManagement;

namespace ArkadyFilm.Editor
{
    /// <summary>
    /// Renders the generated master scene as raw frames through FFmpeg.
    /// The short preview is intended as the first visual QA export.
    /// </summary>
    public static class FilmRenderPipeline
    {
        const string ScenePath = "Assets/Film/Scenes/Film_Assembly.unity";
        const string DialogueMixPath = "Assets/Film/Audio/dialogue_mix_30min.mp3";
        const int Width = 1080;
        const int Height = 1920;
        const int Fps = 24;

        [MenuItem("Arkady Film/Render 8-Second Preview MP4")]
        public static void RenderPreview()
        {
            Render(8, "Arkady_Film_Preview_8s.mp4", true);
        }

        [MenuItem("Arkady Film/Render Full 30-Minute MP4")]
        public static void RenderFullFilm()
        {
            if (!EditorUtility.DisplayDialog("Render complete film",
                "This renders 43,200 frames at 1080x1920 / 24 fps. It can take a long time and needs free disk space. Continue?",
                "Render full film", "Cancel")) return;
            Render(1800, "Arkady_vs_Homelander_30min.mp4", false);
        }

        static void Render(int seconds, string fileName, bool preview)
        {
            if (!File.Exists("ProjectSettings/ProjectVersion.txt"))
                throw new InvalidOperationException("Run this menu command from the Unity project.");
            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath) == null)
                throw new FileNotFoundException("Build the 30-minute cinematic assembly first.", ScenePath);

            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            Camera cam = Camera.main;
            PlayableDirector director = UnityEngine.Object.FindObjectOfType<PlayableDirector>();
            if (cam == null || director == null || director.playableAsset == null)
                throw new InvalidOperationException("The master scene must contain Main Camera and a bound PlayableDirector.");

            string ffmpeg = Environment.GetEnvironmentVariable("FFMPEG_PATH");
            if (string.IsNullOrEmpty(ffmpeg)) ffmpeg = "ffmpeg";
            string outputDir = Path.GetFullPath("FilmRenders");
            Directory.CreateDirectory(outputDir);
            string outputPath = Path.Combine(outputDir, fileName);
            string audioPath = Path.GetFullPath(DialogueMixPath);
            bool hasDialogue = File.Exists(audioPath);

            string args = "-hide_banner -loglevel error -nostats -y " +
                "-f rawvideo -pixel_format rgba -video_size " + Width + "x" + Height +
                " -framerate " + Fps + " -i - ";
            if (hasDialogue) args += "-i " + Quote(audioPath) + " ";
            args += "-map 0:v:0 ";
            if (hasDialogue) args += "-map 1:a:0 -c:a aac -b:a 256k -shortest ";
            else args += "-an ";
            args += "-t " + seconds + " -c:v libx264 -preset " + (preview ? "ultrafast" : "medium") +
                " -crf " + (preview ? "22" : "18") +
                " -pix_fmt yuv420p -movflags +faststart " + Quote(outputPath);

            var startInfo = new ProcessStartInfo
            {
                FileName = ffmpeg,
                Arguments = args,
                UseShellExecute = false,
                RedirectStandardInput = true,
                RedirectStandardError = true,
                CreateNoWindow = true
            };

            Process process = null;
            RenderTexture target = null;
            Texture2D frame = null;
            RenderTexture previous = RenderTexture.active;
            try
            {
                process = Process.Start(startInfo);
                if (process == null) throw new InvalidOperationException("FFmpeg did not start. Install FFmpeg or set FFMPEG_PATH.");

                target = new RenderTexture(Width, Height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);
                target.Create();
                frame = new Texture2D(Width, Height, TextureFormat.RGBA32, false, true);
                cam.targetTexture = target;
                cam.aspect = (float)Width / Height;
                director.RebuildGraph();

                int frameCount = seconds * Fps;
                int rowBytes = Width * 4;
                byte[] source;
                byte[] flipped = new byte[rowBytes * Height];
                Stream stdin = process.StandardInput.BaseStream;

                for (int i = 0; i < frameCount; i++)
                {
                    director.time = i / (double)Fps;
                    director.Evaluate();
                    cam.Render();
                    RenderTexture.active = target;
                    frame.ReadPixels(new Rect(0, 0, Width, Height), 0, 0, false);
                    frame.Apply(false, false);
                    source = frame.GetRawTextureData();

                    // Unity texture rows start at the bottom; raw video input expects the top row first.
                    for (int y = 0; y < Height; y++)
                        Buffer.BlockCopy(source, (Height - 1 - y) * rowBytes, flipped, y * rowBytes, rowBytes);
                    stdin.Write(flipped, 0, flipped.Length);

                    if (i % Fps == 0)
                    {
                        float progress = (float)i / frameCount;
                        if (!EditorUtility.DisplayCancelableProgressBar("Rendering " + fileName,
                            "Frame " + i + " / " + frameCount, progress))
                            continue;
                    }
                    else if (EditorUtility.DisplayCancelableProgressBar("Rendering " + fileName,
                        "Frame " + i + " / " + frameCount", (float)i / frameCount))
                    {
                        // Cancellation is handled after the current frame to keep the video stream valid.
                    }
                }

                stdin.Flush();
                process.StandardInput.Close();
                process.WaitForExit();
                if (process.ExitCode != 0)
                {
                    string error = process.StandardError.ReadToEnd();
                    throw new InvalidOperationException("FFmpeg failed (" + process.ExitCode + "): " + error);
                }
                AssetDatabase.Refresh();
                Debug.Log("[Film Render] Completed " + seconds + "s MP4: " + outputPath +
                          (hasDialogue ? " (aligned dialogue mix included)" : " (video only; dialogue mix not found)"));
            }
            finally
            {
                EditorUtility.ClearProgressBar();
                if (cam != null) cam.targetTexture = null;
                RenderTexture.active = previous;
                if (frame != null) UnityEngine.Object.DestroyImmediate(frame);
                if (target != null) { target.Release(); UnityEngine.Object.DestroyImmediate(target); }
                if (process != null)
                {
                    if (!process.HasExited)
                    {
                        try { process.StandardInput.Close(); } catch { }
                        process.WaitForExit();
                    }
                    process.Dispose();
                }
            }
        }

        static string Quote(string value) { return "\"" + value.Replace("\"", "\\\"") + "\""; }
    }
}
