"""Verification suite for Modul 5 LEO Satellite Simulation GRC & Python blocks."""

import math
import os
import subprocess
import sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RADIOCONDA_ROOT = r"C:\Users\aryqn\radioconda"
GRCC_EXE = os.path.join(RADIOCONDA_ROOT, "Scripts", "grcc.exe")
PYTHON_EXE = os.path.join(RADIOCONDA_ROOT, "python.exe")

sys.path.insert(0, BASE_DIR)
import epy_leo_channel
import epy_doppler_comp
import epy_sat_dashboard


def _radioconda_env():
    env = os.environ.copy()
    rc_paths = [
        RADIOCONDA_ROOT,
        os.path.join(RADIOCONDA_ROOT, "Library", "mingw-w64", "bin"),
        os.path.join(RADIOCONDA_ROOT, "Library", "usr", "bin"),
        os.path.join(RADIOCONDA_ROOT, "Library", "bin"),
        os.path.join(RADIOCONDA_ROOT, "Scripts"),
    ]
    env["PATH"] = os.pathsep.join(rc_paths) + os.pathsep + env.get("PATH", "")
    env["CONDA_PREFIX"] = RADIOCONDA_ROOT
    env["GRC_BLOCKS_PATH"] = os.path.join(RADIOCONDA_ROOT, "Library", "share", "gnuradio", "grc", "blocks")
    env["QT_PLUGIN_PATH"] = os.path.join(RADIOCONDA_ROOT, "Library", "plugins")
    return env


def run_grcc_compile():
    print("[1/3] Compiling .grc files via grcc.exe ...")
    env = _radioconda_env()
    for grc_name in ("percobaan1_leo_wbfm.grc", "percobaan2_leo_doppler_telemetry.grc"):
        grc_path = os.path.join(BASE_DIR, grc_name)
        res = subprocess.run(
            [GRCC_EXE, "-o", BASE_DIR, grc_path],
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        if res.returncode != 0:
            print("STDOUT:", res.stdout)
            print("STDERR:", res.stderr)
            raise RuntimeError(f"grcc failed for {grc_name} with code {res.returncode}")
        py_out = os.path.join(BASE_DIR, grc_name.replace(".grc", ".py"))
        assert os.path.exists(py_out) and os.path.getsize(py_out) > 1000, f"Missing {py_out}"
        print(f"  OK: {grc_name} -> {os.path.basename(py_out)}")


def run_dsp_unit_tests():
    print("[2/3] Running LEO orbit physics & DSP unit tests ...")

    # Test 1: Zenith (pass_pos = 0.0)
    ch = epy_leo_channel.blk(
        samp_rate=240000.0, fc_mhz=145.8, orbit_km=550.0, auto_pass=0, pass_pos=0.0, rain_db=0.0
    )
    x = np.ones(4096, dtype=np.complex64)
    y_rf = np.zeros(4096, dtype=np.complex64)
    y_dop = np.zeros(4096, dtype=np.float32)
    y_el = np.zeros(4096, dtype=np.float32)
    n = ch.work([x], [y_rf, y_dop, y_el])
    assert n == 4096
    assert abs(float(y_el[0]) - 90.0) < 0.05, f"Expected 90 deg zenith, got {y_el[0]}"
    assert abs(float(y_dop[0])) < 1e-3, f"Expected 0 Hz Doppler at zenith, got {y_dop[0]}"
    assert abs(np.mean(np.abs(y_rf)) - 1.0) < 1e-4, "Zenith clear-sky gain should be ~1.0"

    # Test 2: Max Doppler at approaching horizon (pass_pos = -1.0) across VHF, UHF, S-Band
    expected_dop = {145.8: 3400.0, 437.0: 10200.0, 2200.0: 51300.0}
    for fc, exp_hz in expected_dop.items():
        ch_b = epy_leo_channel.blk(
            samp_rate=240000.0, fc_mhz=fc, orbit_km=550.0, auto_pass=0, pass_pos=-0.999, rain_db=0.0
        )
        ch_b.work([x], [y_rf, y_dop, y_el])
        dop_val = float(y_dop[0])
        assert abs(dop_val - exp_hz) / exp_hz < 0.03, f"Band {fc} MHz Doppler {dop_val} != ~{exp_hz}"
        assert float(y_el[0]) < 1.0, f"Horizon elevation should be near 0, got {y_el[0]}"
        gain_horizon = float(np.mean(np.abs(y_rf)))
        delta_fspl = -20.0 * math.log10(gain_horizon)
        assert 13.0 < delta_fspl < 14.5, f"Expected ~13.8 dB FSPL delta, got {delta_fspl:.2f} dB"

    # Test 3: LOS gate (|pass_pos| > 1.0)
    ch_los = epy_leo_channel.blk(auto_pass=0, pass_pos=1.08)
    ch_los.work([x], [y_rf, y_dop, y_el])
    assert float(y_el[0]) < 0.0, "LOS should output negative elevation"
    assert float(np.max(np.abs(y_rf))) == 0.0, "LOS should mute RF output"

    # Test 4: Doppler Compensator locks rotating QPSK symbol on S-Band
    ch_s = epy_leo_channel.blk(
        samp_rate=240000.0, fc_mhz=2200.0, orbit_km=550.0, auto_pass=0, pass_pos=-0.8, rain_db=0.0
    )
    sym = np.full(4096, 0.7071 + 0.7071j, dtype=np.complex64)
    rx = np.zeros(4096, dtype=np.complex64)
    dop = np.zeros(4096, dtype=np.float32)
    el = np.zeros(4096, dtype=np.float32)
    ch_s.work([sym], [rx, dop, el])

    comp_off = epy_doppler_comp.blk(samp_rate=240000.0, tracking_enable=0, manual_offset_hz=0.0)
    out_off = np.zeros(4096, dtype=np.complex64)
    comp_off.work([rx, dop], [out_off])
    phase_span_off = np.std(np.angle(out_off))

    comp_on = epy_doppler_comp.blk(samp_rate=240000.0, tracking_enable=1, manual_offset_hz=0.0)
    out_on = np.zeros(4096, dtype=np.complex64)
    comp_on.work([rx, dop], [out_on])
    phase_std_on = float(np.std(np.unwrap(np.angle(out_on))))
    assert phase_span_off > 1.0, "Without tracking, constellation phase must rotate"
    assert phase_std_on < 1e-3, f"With Auto-Track, phase std must collapse, got {phase_std_on}"

    # Test 5: Dashboard headless work() & stop()
    dash = epy_sat_dashboard.blk(fc_mhz=437.0, orbit_km=550.0, rain_db=3.0, noise_amp=0.05)
    n_d = dash.work([np.full(512, 0.3, dtype=np.float32), dop[:512], el[:512]], [])
    assert n_d == 512
    assert dash.stop() is True

    print("  OK: All orbit physics, Doppler lock, and dashboard unit tests passed.")


def run_live_gui_smoke_test():
    print("[3/3] Running live PyQt5 + GNU Radio runtime smoke tests (4s each) ...")
    smoke_code = """
import sys, os
sys.path.insert(0, r"{base_dir}")
from PyQt5 import QtCore, QtWidgets
import importlib

mod_name = sys.argv[1]
mod = importlib.import_module(mod_name)
qapp = QtWidgets.QApplication(sys.argv)
tb = getattr(mod, mod_name)()
tb.start()
tb.show()

def finish():
    try:
        tb.stop()
        tb.wait()
        tb.close()
    finally:
        qapp.quit()

QtCore.QTimer.singleShot(3500, finish)
rc = qapp.exec_()
print(f"SMOKE_OK {{mod_name}} rc={{rc}}")
""".format(base_dir=BASE_DIR.replace("\\", "\\\\"))

    env = _radioconda_env()
    for mod_name in ("percobaan1_leo_wbfm", "percobaan2_leo_doppler_telemetry"):
        res = subprocess.run(
            [PYTHON_EXE, "-", mod_name],
            input=smoke_code,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if res.returncode != 0 or f"SMOKE_OK {mod_name}" not in res.stdout:
            print("STDOUT:", res.stdout)
            print("STDERR:", res.stderr)
            raise RuntimeError(f"Live GUI smoke test failed for {mod_name}")
        print(f"  OK: {mod_name} ran cleanly with live QT GUI + Satellite Dashboard.")


if __name__ == "__main__":
    run_grcc_compile()
    run_dsp_unit_tests()
    run_live_gui_smoke_test()
    print("ALL VERIFICATION CHECKS PASSED.")
