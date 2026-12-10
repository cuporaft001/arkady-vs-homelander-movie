using System.Collections;
using UnityEngine;
using UnityEngine.Playables;

namespace ArkadyFilm
{
    public sealed class FilmSequenceController : MonoBehaviour
    {
        [SerializeField] private PlayableDirector director;
        [SerializeField] private bool playOnStart;
        [SerializeField] private float playbackSpeed = 1f;

        private void Start()
        {
            if (director == null) director = GetComponent<PlayableDirector>();
            if (playOnStart && director != null) Play();
        }

        public void Play()
        {
            if (director == null) return;
            Time.timeScale = Mathf.Clamp(playbackSpeed, 0.1f, 2f);
            director.Play();
        }

        public void Pause()
        {
            if (director != null) director.Pause();
        }

        public void Stop()
        {
            if (director != null) director.Stop();
            Time.timeScale = 1f;
        }

        private void OnDisable() => Time.timeScale = 1f;
    }
}
