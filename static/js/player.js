document.addEventListener("DOMContentLoaded", () => {
    const shell = document.getElementById("auraPlayerShell");
    const video = document.getElementById("auraVideo");
    if (!shell || !video) return;

    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";
    const progressUrl = shell.dataset.progressUrl;
    const resumeAt = parseFloat(shell.dataset.resume || "0") || 0;
    const episodeId = shell.dataset.episodeId || "";
    const nextUrl = shell.dataset.nextUrl || "";
    const autoplayNext = shell.dataset.autoplayNext === "true";

    const bufferingOverlay = document.getElementById("playerBuffering");
    const errorOverlay = document.getElementById("playerError");
    const retryBtn = document.getElementById("playerRetryBtn");
    const nextEpPanel = document.getElementById("nextEpisodePanel");
    const nextCountdown = document.getElementById("nextEpSeconds");
    const cancelNextBtn = document.getElementById("cancelNextBtn");

    const playBtn = document.getElementById("playBtn");
    const seekSlider = document.getElementById("seekSlider");
    const timeLabel = document.getElementById("timeLabel");
    const muteBtn = document.getElementById("muteBtn");
    const volSlider = document.getElementById("volSlider");
    const speedSelect = document.getElementById("speedSelect");
    const subtitleSelect = document.getElementById("subtitleSelect");
    const fullscreenBtn = document.getElementById("fullscreenBtn");

    let lastSentPos = -1;
    let lastSentAt = 0;
    let idleTimeout = null;
    let countdownTimer = null;

    const fmt = (sec) => {
        const s = Math.max(0, Math.floor(sec || 0));
        return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
    };

    const sendProgress = (completed = false, force = false) => {
        if (!progressUrl || !Number.isFinite(video.duration) || video.duration <= 0) return;
        const now = Date.now();
        const pos = video.currentTime || 0;
        if (!force && !completed && Math.abs(pos - lastSentPos) < 2 && now - lastSentAt < 4000) {
            return;
        }
        lastSentPos = pos;
        lastSentAt = now;

        fetch(progressUrl, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": csrfToken,
            },
            keepalive: true,
            body: JSON.stringify({
                position: pos,
                duration: video.duration,
                episode_id: episodeId || null,
                client_ts: now,
                completed,
            }),
        }).catch(() => {});
    };

    const wakeHud = () => {
        shell.classList.remove("is-idle");
        clearTimeout(idleTimeout);
        if (!video.paused) {
            idleTimeout = setTimeout(() => shell.classList.add("is-idle"), 3000);
        }
    };

    video.addEventListener("waiting", () => {
        if (bufferingOverlay) bufferingOverlay.hidden = false;
    });
    video.addEventListener("canplay", () => {
        if (bufferingOverlay) bufferingOverlay.hidden = true;
        if (errorOverlay) errorOverlay.hidden = true;
    });
    video.addEventListener("error", () => {
        if (bufferingOverlay) bufferingOverlay.hidden = true;
        if (errorOverlay) errorOverlay.hidden = false;
    });

    retryBtn?.addEventListener("click", () => {
        if (errorOverlay) errorOverlay.hidden = true;
        video.load();
        video.play().catch(() => {});
    });

    video.addEventListener("loadedmetadata", () => {
        if (resumeAt > 1 && resumeAt < video.duration - 2) {
            video.currentTime = resumeAt;
        }
        timeLabel.textContent = `${fmt(video.currentTime)} / ${fmt(video.duration)}`;
    });

    video.addEventListener("timeupdate", () => {
        const dur = video.duration || 1;
        seekSlider.value = String((video.currentTime / dur) * 100);
        timeLabel.textContent = `${fmt(video.currentTime)} / ${fmt(dur)}`;
        sendProgress(false, false);
    });

    video.addEventListener("play", () => {
        playBtn.textContent = "Pause";
        wakeHud();
    });
    video.addEventListener("pause", () => {
        playBtn.textContent = "Play";
        shell.classList.remove("is-idle");
        sendProgress(false, true);
    });
    video.addEventListener("ended", () => {
        sendProgress(true, true);
        if (nextEpPanel && nextUrl) {
            nextEpPanel.hidden = false;
            if (!autoplayNext) {
                nextCountdown.textContent = "Ready";
                return;
            }
            let sec = 5;
            nextCountdown.textContent = `${sec}s`;
            countdownTimer = setInterval(() => {
                sec -= 1;
                if (sec <= 0) {
                    clearInterval(countdownTimer);
                    window.location.href = nextUrl;
                } else {
                    nextCountdown.textContent = `${sec}s`;
                }
            }, 1000);
        }
    });

    cancelNextBtn?.addEventListener("click", () => {
        clearInterval(countdownTimer);
        if (nextEpPanel) nextEpPanel.hidden = true;
    });

    const togglePlay = () => (video.paused ? video.play().catch(() => {}) : video.pause());
    playBtn?.addEventListener("click", togglePlay);
    video.addEventListener("click", togglePlay);

    seekSlider?.addEventListener("input", () => {
        if (video.duration) {
            video.currentTime = ((parseFloat(seekSlider.value) || 0) / 100) * video.duration;
        }
    });

    volSlider?.addEventListener("input", () => {
        video.volume = parseFloat(volSlider.value);
        video.muted = video.volume === 0;
    });

    muteBtn?.addEventListener("click", () => {
        video.muted = !video.muted;
        muteBtn.textContent = video.muted ? "Unmute" : "Mute";
    });

    speedSelect?.addEventListener("change", () => {
        video.playbackRate = parseFloat(speedSelect.value) || 1;
    });

    subtitleSelect?.addEventListener("change", () => {
        const chosen = subtitleSelect.value;
        Array.from(video.textTracks || []).forEach((track) => {
            track.mode = track.language === chosen ? "showing" : "disabled";
        });
    });

    fullscreenBtn?.addEventListener("click", () => {
        if (!document.fullscreenElement) shell.requestFullscreen?.().catch(() => {});
        else document.exitFullscreen?.().catch(() => {});
    });

    window.addEventListener("pagehide", () => sendProgress(false, true));
    shell.addEventListener("mousemove", wakeHud);
});
