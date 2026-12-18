#!/usr/bin/env python3
"""Phase 3 Verification Script 3: MPU-6050 6-Axis IMU + Hand Position & Direction Test.

Run from ~/sign_glove_translator:
    python scripts/test_mpu6050.py [--samples 30] [--interval 0.15] [--simulate]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hardware.mpu6050 import MPU6050
from hardware.sensor_hub import classify_hand_position, classify_motion_direction
from utils.config_loader import load_calibration, load_settings


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify MPU-6050 I2C accelerometer, gyro, position & direction.")
    parser.add_argument("--samples", type=int, default=30, help="Number of updates (0 = continuous).")
    parser.add_argument("--interval", type=float, default=0.15, help="Seconds between readings.")
    parser.add_argument("--simulate", action="store_true", help="Run in simulation mode.")
    args = parser.parse_args()

    settings = load_settings()
    calibration = load_calibration()
    cfg = settings["hardware"]["mpu6050"]

    addr_raw = cfg["i2c_address"]
    i2c_addr = int(addr_raw, 16) if isinstance(addr_raw, str) else int(addr_raw)

    imu = MPU6050(
        i2c_bus=cfg["i2c_bus"],
        i2c_address=i2c_addr,
        full_scale_dps=cfg["full_scale_dps"],
        accel_full_scale_g=cfg.get("accel_full_scale_g", 4),
        dlpf_hz=cfg["dlpf_hz"],
        sample_rate_div=cfg["sample_rate_div"],
        gyro_deadband_dps=cfg["gyro_deadband_dps"],
        allow_compatible_clones=cfg.get("allow_compatible_clones", True),
        axis_map=tuple(cfg.get("axis_map", ("+x", "+y", "+z"))),
        simulate=args.simulate,
    )
    gcal = calibration.get("gyro", {})
    acal = calibration.get("accel", {})
    imu.set_bias(
        bias_x_dps=float(gcal.get("bias_x_dps", 0.0)),
        bias_y_dps=float(gcal.get("bias_y_dps", 0.0)),
        bias_z_dps=float(gcal.get("bias_z_dps", 0.0)),
        calibration_temp_c=gcal.get("calibration_temp_c"),
        accel_bias_x_g=float(acal.get("bias_x_g", 0.0)),
        accel_bias_y_g=float(acal.get("bias_y_g", 0.0)),
        accel_bias_z_g=float(acal.get("bias_z_g", 0.0)),
    )
    if calibration.get("calibrated", False) and all(k in acal for k in ("rest_x_g", "rest_y_g", "rest_z_g")):
        imu.set_normal_orientation(
            float(acal["rest_x_g"]),
            float(acal["rest_y_g"]),
            float(acal["rest_z_g"]),
        )

    print("=== Phase 3 Test 3: MPU-6050 6-Axis IMU (Accel + Gyro + Position/Direction) ===")
    print("Hold glove flat palm-down (Position=PALM_DOWN, |A|~1.00 g, gyro~0 dps),")
    print("then raise upright (HAND_UPRIGHT), flip palm up (PALM_UP), and rotate.\n")

    count = 0
    accel_mags = []
    try:
        with imu:
            print(f"Detected WHO_AM_I: 0x{imu.who_am_i:02X} on I2C{imu.i2c_bus} @ 0x{imu.i2c_address:02X}\n")
            print(
                f"{'Ax(g)':>6s} {'Ay(g)':>6s} {'Az(g)':>6s} {'Pitch':>6s} {'Roll':>6s} "
                f"{'Gx':>7s} {'Gy':>7s} {'Gz':>7s} {'Position':<14s} {'Direction':<12s} {'Temp':>6s}"
            )
            print("-" * 98)
            while args.samples == 0 or count < args.samples:
                r = imu.read()
                accel_mags.append(r.accel_magnitude_g)
                lin_a = abs(r.accel_magnitude_g - 1.0) if r.accel_magnitude_g > 0.1 else 0.0
                pos = classify_hand_position(r.ax_g, r.ay_g, r.az_g)
                direction = classify_motion_direction(r.gx_dps, r.gy_dps, r.gz_dps, lin_a, 0.0)
                print(
                    f"{r.ax_g:6.2f} {r.ay_g:6.2f} {r.az_g:6.2f} {r.pitch_deg:5.1f}d {r.roll_deg:5.1f}d "
                    f"{r.gx_dps:7.1f} {r.gy_dps:7.1f} {r.gz_dps:7.1f} "
                    f"{pos:<14s} {direction:<12s} {r.temp_c:5.1f}C"
                )
                count += 1
                time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped by user.")
    except Exception as exc:
        print(f"\n[FAIL] MPU-6050 test failed: {exc}", file=sys.stderr)
        return 1

    if accel_mags:
        mean_mag = sum(accel_mags) / len(accel_mags)
        if not (0.65 <= mean_mag <= 1.45):
            print(
                f"\n[WARN] Mean acceleration magnitude was {mean_mag:.3f} g (expected ~1.00 g at rest). "
                "Check sensor mounting or accel_full_scale_g."
            )

    print("\n[PASS] MPU-6050 I2C 6-axis communication succeeded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
