from pydbus import SessionBus
import subprocess
import time
import os
import signal
import sys

# ===== CONFIG =====
OUT_DIR = "recordings"
MONITOR = "alsa_output.pci-0000_00_1f.3.analog-stereo.monitor"
POLL_INTERVAL = 0.05
MAX_RUNTIME = 4 * 60 * 60  # 4 hours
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
start_time = time.time()
seen_first_track = False


def start_record(wav_path):
    print(f"▶ Recording started: {os.path.basename(wav_path)}")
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
    print(f"✓ Converting to MP3: {os.path.basename(mp3_path)}")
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
        print("■ Stopping recording")
        ffmpeg_proc.send_signal(signal.SIGINT)
        ffmpeg_proc.wait()
        wav_to_mp3(current_wav)
        ffmpeg_proc = None
        current_wav = None


try:
    while True:
        if time.time() - start_time >= MAX_RUNTIME:
            print("⏱ 4 hours reached — exiting program")
            stop_record()
            sys.exit(0)

        metadata = player.Metadata
        track_id = metadata.get("mpris:trackid")

        # ---- SKIP INITIAL TRACK ----
        if not seen_first_track:
            last_track_id = track_id
            seen_first_track = True
            time.sleep(POLL_INTERVAL)
            continue
        # ----------------------------

        if track_id != last_track_id:
            stop_record()

            title = metadata.get("xesam:title", "Unknown")
            artists = metadata.get("xesam:artist", ["Unknown"])
            artist = ", ".join(artists)

            safe_name = f"{artist} - {title}".replace("/", "_")
            mp3_path = os.path.join(OUT_DIR, safe_name + ".mp3")
            wav_path = os.path.join(OUT_DIR, safe_name + ".wav")

            if os.path.exists(mp3_path):
                print(f"↷ Skipping (already exists): {artist} - {title}")
                last_track_id = track_id
                time.sleep(POLL_INTERVAL)
                continue

            print(f"🎵 New track detected: {artist} - {title}")
            current_wav = wav_path
            ffmpeg_proc = start_record(current_wav)
            last_track_id = track_id

        time.sleep(POLL_INTERVAL)

except KeyboardInterrupt:
    print("✋ Interrupted by user")
    stop_record()
    sys.exit(0)

