
import ctypes
import time
import os
import pygame

from pycaw.pycaw import AudioUtilities, IAudioMeterInformation

# ================= SETTINGS =================

IDLE_SECONDS = 120          # Change to 180 for 3 minutes
CHECK_INTERVAL = 0.5
STATUS_INTERVAL = 1

#Add your unwanted audio prosses here, either for prefrence or other stuff that interferences with the detection
IGNORED_PROCESSES = {
    "python.exe",
    "rainmeter.exe",
}

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MUSIC_FILE = os.path.join(SCRIPT_DIR, "01 Main.mp3")


# ================= INPUT DETECTION =================

class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_uint),
        ("dwTime", ctypes.c_uint)
    ]


def get_idle_time():
    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(info)

    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info))

    elapsed = (
        ctypes.windll.kernel32.GetTickCount() - info.dwTime
    ) & 0xFFFFFFFF

    return elapsed / 1000


# ================= AUDIO MONITOR =================

def get_audio_sessions():
    sessions = []
    other_audio = False

    try:
        for session in AudioUtilities.GetAllSessions():

            process = session.Process

            if process is None:
                name = "Unknown"
                pid = "Unknown"
                ignored = False
            else:
                name = process.name()
                pid = process.pid
                ignored = name.lower() in IGNORED_PROCESSES

            try:
                meter = session._ctl.QueryInterface(
                    IAudioMeterInformation
                )
                peak = meter.GetPeakValue()
            except Exception:
                peak = 0.0

            active = session.State == 1

            if active and not ignored and peak > 0.001:
                other_audio = True

            sessions.append({
                "name": name,
                "pid": pid,
                "peak": peak,
                "active": active,
                "ignored": ignored
            })

    except Exception as e:
        return [], True, str(e)

    return sessions, other_audio, None


# ================= DASHBOARD =================

def draw_dashboard(idle, audio, playing, sessions, error=None):

    # Move cursor to top-left and clear the screen
    print("\033[2J\033[H", end="")

    print("=" * 72)
    print("                  PS4 IDLE SOUND - SYSTEM MONITOR")
    print("=" * 72)

    print(f"Music file       : {os.path.basename(MUSIC_FILE)}")
    print(f"Idle limit       : {IDLE_SECONDS} seconds")
    print(f"Current idle     : {idle:.1f} seconds")
    print(f"Other audio      : {'YES' if audio else 'NO'}")
    print(f"PS4 music        : {'PLAYING' if playing else 'STOPPED'}")

    print("=" * 72)
    print("                       AUDIO SESSIONS")
    print("=" * 72)

    print(
        f"{'PROCESS':<24}"
        f"{'PID':<12}"
        f"{'PEAK':<12}"
        f"{'STATE':<12}"
        f"MODE"
    )

    print("-" * 72)

    for s in sessions:
        state = "ACTIVE" if s["active"] else "IDLE"
        mode = "IGNORED" if s["ignored"] else "MONITORED"

        print(
            f"{s['name'][:22]:<24}"
            f"{str(s['pid']):<12}"
            f"{s['peak']:<12.5f}"
            f"{state:<12}"
            f"{mode}"
        )

    if error:
        print(f"\n[AUDIO ERROR] {error}")

    print("=" * 72)
    print("Press CTRL+C to exit.")


# ================= INITIALIZATION =================

if not os.path.isfile(MUSIC_FILE):
    raise FileNotFoundError(MUSIC_FILE)

pygame.mixer.init()
pygame.mixer.music.load(MUSIC_FILE)

playing = False

print("\033[?25l", end="")  # Hide terminal cursor

try:
    while True:

        now = time.monotonic()
        idle = get_idle_time()

        sessions, audio, error = get_audio_sessions()

        # Music logic
        if idle >= IDLE_SECONDS and not audio:
            if not playing:
                pygame.mixer.music.play(-1)
                playing = True
        else:
            if playing:
                pygame.mixer.music.stop()
                playing = False

        # Refresh dashboard
        draw_dashboard(
            idle,
            audio,
            playing,
            sessions,
            error
        )

        time.sleep(STATUS_INTERVAL)

except KeyboardInterrupt:
    pass

finally:
    pygame.mixer.music.stop()
    pygame.mixer.quit()

    print("\033[?25h", end="")  # Restore cursor
    print("\n[EXIT] Monitor stopped.")
