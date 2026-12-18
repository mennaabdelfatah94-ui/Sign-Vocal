#!/usr/bin/env python3
"""Phase 3 Verification Script 4: MAX98357A I2S Amplifier & Offline Speech Test.

Run from ~/sign_glove_translator:
    python scripts/test_audio.py [--dry-run]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hardware.audio_output import I2SAudioOutput
from utils.config_loader import load_settings


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify MAX98357A I2S speaker output.")
    parser.add_argument("--dry-run", action="store_true", help="Do not call aplay (dev testing).")
    args = parser.parse_args()

    settings = load_settings()
    acfg = settings["hardware"]["audio"]

    audio = I2SAudioOutput(
        alsa_device=acfg["alsa_device"],
        sample_rate_hz=acfg["sample_rate_hz"],
        channels=acfg["channels"],
        sample_format=acfg["sample_format"],
        dry_run=args.dry_run,
    )

    print("=== Phase 3 Test 4: MAX98357A I2S Speaker Output ===")
    print(f"ALSA device: {audio.alsa_device} | dry_run={audio.dry_run}")
    audio.start()

    try:
        print("Playing 440 Hz test tone (0.5 s)...")
        audio.play_test_tone(frequency_hz=440.0, duration_s=0.5)
        print("Playing 660 Hz test tone (0.5 s)...")
        audio.play_test_tone(frequency_hz=660.0, duration_s=0.5)

        # Wait until playback finishes
        deadline = time.time() + 5.0
        while time.time() < deadline:
            status = audio.get_status()
            if status["state"] == "error":
                print(f"[FAIL] Audio error: {status['last_error']}", file=sys.stderr)
                return 1
            if status["state"] == "idle" and status["queued_items"] == 0:
                break
            time.sleep(0.1)
    finally:
        audio.shutdown()

    print("[PASS] Audio tone pipeline completed without errors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
