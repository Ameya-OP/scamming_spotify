from pydbus import SessionBus
import subprocess
import time
import os
import signal

# ===== CONFIG =====
OUT_DIR = "recordings"
MONITOR = "alsa_output.pci-0000_00_1f.3.analog-stereo.monitor"
POLL_INTERVAL = 0.05  # seconds
# ==================

os.makedirs(OUT_DIR, exist_ok=True)

bus = SessionBus()
player = bus.get(
    "org.mpris.MediaPlayer2.spotify",
    "/org/mpris/MediaPlayer2"
)

ffmpeg_proc = None
last_track_id = None
current_wav = None


def start_record(wav_path):
    return subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-f", "pulse",
            "-i", MONITOR,
            "-ac", "2",
            "-ar", "48000",
            wav_path
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )


def wav_to_mp3(wav_path):
    mp3_path = wav_path.replace(".wav", ".mp3")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i", wav_path,
            "-codec:a", "libmp3lame",
            "-qscale:a", "2",
            mp3_path
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    os.remove(wav_path)


def stop_record():
    global ffmpeg_proc, current_wav
    if ffmpeg_proc:
        ffmpeg_proc.send_signal(signal.SIGINT)
        ffmpeg_proc.wait()
        wav_to_mp3(current_wav)
        ffmpeg_proc = None
        current_wav = None


while True:
    metadata = player.Metadata
    track_id = metadata.get("mpris:trackid")

    if track_id != last_track_id:
        stop_record()

        title = metadata.get("xesam:title", "Unknown")
        artists = metadata.get("xesam:artist", ["Unknown"])
        artist = ", ".join(artists)

        safe_name = f"{artist} - {title}".replace("/", "_")
        mp3_path = os.path.join(OUT_DIR, safe_name + ".mp3")
        wav_path = os.path.join(OUT_DIR, safe_name + ".wav")

        # ---- DUPLICATE CHECK ----
        if os.path.exists(mp3_path):
            print(f"Skipping (already recorded): {artist} - {title}")
            last_track_id = track_id
            time.sleep(POLL_INTERVAL)
            continue
        # -------------------------

        current_wav = wav_path
        print(f"Recording: {artist} - {title}")
        ffmpeg_proc = start_record(current_wav)
        last_track_id = track_id

    time.sleep(POLL_INTERVAL)

