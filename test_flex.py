#!/usr/bin/env python3
"""Phase 3 Verification Script 2: Five Flex Sensors Live Test (via Arduino Nano USB).

Run from ~/sign_glove_translator:
    python scripts/test_flex.py [--samples 30] [--interval 0.2] [--simulate]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hardware.arduino_nano import ArduinoNanoADC
from hardware.flex_sensors import FINGER_ORDER, FlexSensorArray
from utils.config_loader import load_calibration, load_settings


def _bar(value: float, width: int = 12) -> str:
    filled = int(round(max(0.0, min(1.0, value)) * width))
    return "#" * filled + "-" * (width - filled)


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify all 5 flex sensors via Arduino Nano USB.")
    parser.add_argument("--samples", type=int, default=30, help="Number of updates (0 = continuous).")
    parser.add_argument("--interval", type=float, default=0.2, help="Seconds between readings.")
    parser.add_argument("--simulate", action="store_true", help="Run in simulation mode.")
    args = parser.parse_args()

    settings = load_settings()
    calibration = load_calibration()
    cfg = settings["hardware"]["arduino_nano"]

    adc = ArduinoNanoADC(
        port=cfg.get("serial_port", "auto"),
        baudrate=int(cfg.get("baudrate", 115200)),
        vref_volts=float(cfg.get("vref_volts", 5.0)),
        simulate=args.simulate,
    )
    flex = FlexSensorArray(
        adc=adc,
        channel_map=cfg["flex_channels"],
        extra_channels=cfg.get("extra_analog_channels"),
        calibration=calibration.get("flex"),
        open_circuit_threshold=cfg["open_circuit_adc_threshold"],
        short_circuit_threshold=cfg["short_circuit_adc_threshold"],
        bend_resistance_ratio=float(cfg.get("bend_resistance_ratio", 2.8)),
        divider_polarity=str(cfg.get("divider_polarity", "decreasing")),
    )

    print("=== Phase 3 Test 2: Five Flex Sensors (Arduino Nano A0..A4) ===")
    print(f"Calibration active: {calibration.get('calibrated', False)}")
    print("Bend each finger one by one and confirm its raw ADC drops and bar fills smoothly.\n")

    seen_min = {f: 1023 for f in FINGER_ORDER}
    seen_max = {f: 0 for f in FINGER_ORDER}

    count = 0
    try:
        with adc:
            while args.samples == 0 or count < args.samples:
                reading = flex.read()
                line_parts = []
                for f in FINGER_ORDER:
                    raw = reading.raw_adc[f]
                    norm = reading.normalized[f]
                    seen_min[f] = min(seen_min[f], raw)
                    seen_max[f] = max(seen_max[f], raw)
                    line_parts.append(f"{f[:3].upper()}:{raw:4d}[{_bar(norm, 8)}]")
                print(" | ".join(line_parts))
                if reading.faults:
                    print("  [WARN] Faults:", "; ".join(reading.faults))
                count += 1
                time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped by user.")
    except Exception as exc:
        print(f"\n[FAIL] Flex sensor test failed: {exc}", file=sys.stderr)
        return 1

    print("\nObserved raw ADC ranges during test:")
    for f in FINGER_ORDER:
        span = seen_max[f] - seen_min[f]
        print(f"  {f:<7s}: min={seen_min[f]:4d}, max={seen_max[f]:4d}, span={span:4d}")
    print("\n[PASS] Flex sensor read loop completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
