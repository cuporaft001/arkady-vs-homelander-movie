using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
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
        const string MusicMixPath = "Assets/Film/Audio/music_mix_30min.mp3";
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
            string dialoguePath = Path.GetFullPath(DialogueMixPath);
            string musicPath = Path.GetFullPath(MusicMixPath);
            bool hasDialogue = File.Exists(dialoguePath);
            bool hasMusic = File.Exists(musicPath);

            string args = "-hide_banner -loglevel error -nostats -y " +
                "-f rawvideo -pixel_format rgba -video_size " + Width + "x" + Height +
                " -framerate " + Fps + " -i - ";
            if (hasDialogue) args += "-i " + Quote(dialoguePath) + " ";
            if (hasMusic) args += "-i " + Quote(musicPath) + " ";
            args += "-map 0:v:0 ";
            if (hasDialogue && hasMusic)
                args += "-filter_complex \"[2:a]volume=0.28[score];[1:a][score]amix=inputs=2:duration=first:dropout_transition=2[aout]\" -map \"[aout]\" -c:a aac -b:a 256k -shortest ";
            else if (hasDialogue || hasMusic)
                args += "-map 1:a:0 -c:a aac -b:a 256k -shortest ";
            else
                args += "-an ";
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
            var ffmpegError = new StringBuilder();
            RenderTexture target = null;
            Texture2D frame = null;
            RenderTexture previous = RenderTexture.active;
            try
            {
                process = Process.Start(startInfo);
                if (process == null) throw new InvalidOperationException("FFmpeg did not start. Install FFmpeg or set FFMPEG_PATH.");
                process.ErrorDataReceived += (sender, eventArgs) => { if (!string.IsNullOrEmpty(eventArgs.Data)) ffmpegError.AppendLine(eventArgs.Data); };
                process.BeginErrorReadLine();

                target = new RenderTexture(Width, Height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);
                target.Create();
                frame = new Texture2D(Width, Height, TextureFormat.RGBA32, false, true);
                cam.aspect = (float)Width / Height;
                var renderRequest = new UniversalRenderPipeline.SingleCameraRequest { destination = target };
                if (!RenderPipeline.SupportsRenderRequest(cam, renderRequest))
                    throw new InvalidOperationException("The active URP renderer does not support SingleCameraRequest.");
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
                    RenderPipeline.SubmitRenderRequest(cam, renderRequest);
                    RenderTexture.active = target;
                    frame.ReadPixels(new Rect(0, 0, Width, Height), 0, 0, false);
                    frame.Apply(false, false);
                    source = frame.GetRawTextureData();

                    // Unity texture rows start at the bottom; raw video input expects the top row first.
                    for (int y = 0; y < Height; y++)
                        Buffer.BlockCopy(source, (Height - 1 - y) * rowBytes, flipped, y * rowBytes, rowBytes);
                    stdin.Write(flipped, 0, flipped.Length);

                    if (i % Fps == 0)
                        EditorUtility.DisplayProgressBar("Rendering " + fileName,
                            "Frame " + i + " / " + frameCount, (float)i / frameCount);
                }

                stdin.Flush();
                process.StandardInput.Close();
                process.WaitForExit();
                process.WaitForExit();
                if (process.ExitCode != 0)
                    throw new InvalidOperationException("FFmpeg failed (" + process.ExitCode + "): " + ffmpegError);
                AssetDatabase.Refresh();
                Debug.Log("[Film Render] Completed " + seconds + "s MP4: " + outputPath +
                          (hasDialogue ? " (dialogue mix included)" : "") + (hasMusic ? " (music mix included)" : "") + (!hasDialogue && !hasMusic ? " (video only; audio mixes not found)" : ""));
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
