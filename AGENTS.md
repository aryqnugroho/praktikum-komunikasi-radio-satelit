# AGENTS.md — Repository Guide for AI Coding Agents

## 1. Project Overview
This repository contains laboratory practicum materials, temporary lab reports, and GNU Radio Companion (GRC) simulation software for the course **Praktikum Sistem Komunikasi Radio dan Satelit** (*Radio & Satellite Communication Systems Practicum*), **4 STr Teknik Telekomunikasi, Politeknik Elektronika Negeri Surabaya (PENS)**.

- **Modules 1–4 (`laporan/Praktikum 1–4.pdf`, `laporan/Lapsem 1–4.pdf`):** Cover foundational GRC workflow, runtime QT GUI controls, signal types (`byte`, `float`, `complex`), Nyquist sampling, AM/FM, LPF/HPF/BPF, digital modulations (ASK/PSK/FSK/QAM), RTL-SDR Blog V4 FM receivers, and custom Embedded Python Blocks.
- **Module 5 (`modul_5_satelit_leo/`):** A **100% full-software LEO (Low Earth Orbit) satellite communication simulation** designed for indoor labs where VHF RTL-SDR antennas cannot reliably receive live satellites. It bridges prior WBFM, filtering, digital modulation, and Python block concepts to real orbital link phenomena.

> **Current Phase Status:** Phase 1 (working GRC flowgraphs, Python DSP/UI blocks, verification suite, and simulation tutorial) is complete. Phase 2 (authoring the formal Indonesian practicum handout `.docx` / `.pdf` in `laporan/` based on `modul_5_satelit_leo/`) has not been generated yet. Two earlier exploratory Module 5 drafts exist in `laporan/` (`Modul 5 - End-to-End Software-Defined Transceiver & Adaptive Signal Analyzer.pdf` and `Modul_5_RRC_ISI_Tutorial.docx`) and should be preserved unless explicitly asked otherwise.

---

## 2. Repository Structure
```text
.
├── AGENTS.md                           # AI agent engineering context (this file)
├── README.md                           # Human-readable project overview & quick start
├── .gitignore                          # Excludes Python bytecode caches & OS temp files
├── laporan/                            # Existing practicum modules (1-4), lab reports (1-4), & earlier Module 5 drafts
├── fig/                                # Practicum documentation figures
└── modul_5_satelit_leo/                # Module 5 LEO Satellite GRC Simulation Package
    ├── percobaan1_leo_wbfm.grc         # Exp 1: WBFM Downlink + LEO Channel + Ground Station Monitor
    ├── percobaan1_leo_wbfm.py          # Compiled flowgraph output from grcc
    ├── percobaan2_leo_doppler_telemetry.grc  # Exp 2: Dual-Service (WBFM + BPSK/QPSK) + Doppler Tracking
    ├── percobaan2_leo_doppler_telemetry.py   # Compiled flowgraph output from grcc
    ├── epy_leo_channel.py              # Standalone source of Embedded Python Block: LEO Satellite Channel
    ├── epy_doppler_comp.py             # Standalone source of Embedded Python Block: Doppler Compensator
    ├── epy_sat_dashboard.py            # Standalone source of Embedded Python Block: PyQt5 Ground Station Monitor
    ├── verify_grc.py                   # Automated grcc compilation, physics/DSP unit tests, & live GUI smoke test
    └── TUTORIAL_SIMULASI.md            # Step-by-step Indonesian simulation guide
```

---

## 3. Technical Architecture & Invariants (`modul_5_satelit_leo/`)

### Signal & Frequency Plan (`samp_rate = 240000`, `audio_rate = 48000`)
- **`samp_rate = 240 kHz`** is chosen as an exact integer multiple of standard `48 kHz` audio (`audio_decimation = 5` in `analog_wfm_rcv`, Nyquist range `±120 kHz`).
- **Experiment 1 (`percobaan1_leo_wbfm.grc`):**
  - `Signal Source` (48 kHz cosine, `audio_freq`) → `WBFM Transmit` (`quad_rate=240k`, `max_dev=15e3`) → `Throttle` → `LEO Satellite Channel` → `Add (+ Fast Noise Source)` → `QT GUI Waterfall Sink` / `QT GUI Frequency Sink` & `LPF (fc=25 kHz)` → `WBFM Receive` → `Multiply Const (volume)` → `Audio Sink` & `QT GUI Time Sink`.
  - `LPF` output also feeds `RMS` → `Satellite Ground Station Dashboard` alongside `doppler_hz` and `elev_deg`.
- **Experiment 2 (`percobaan2_leo_doppler_telemetry.grc`):**
  - **Channel 1 (Analog WBFM):** Centered at `0 Hz` (Carson BW ~32 kHz).
  - **Channel 2 (Digital Telemetry BPSK/QPSK):** `Random Source (int, 0..4)` → `Chunks to Symbols` → `Repeat (60)` (`Rs = 4 kbaud`) → upconverted to **`+60 kHz`** (`amp = 0.45`), summed with WBFM before `Throttle`.
  - **Live BPSK ↔ QPSK Switching Trick:** `Random Source` outputs `0..3` and both symbol tables in `mod_scheme` have length 4 (`[-1+0j, 1+0j, -1+0j, 1+0j]` for BPSK; `[-0.7071-0.7071j, ...]` for QPSK) so students can switch modulation live via `QT GUI Chooser` without restarting the flowgraph.
  - **Anti-Aliasing Margin:** Worst-case S-Band Doppler (`±51.3 kHz`) shifts the `+60 kHz` subcarrier to `60 + 51.3 = 111.3 kHz < 120 kHz` Nyquist limit. **Do not increase the subcarrier above `+65 kHz` or lower `samp_rate` below `240 kHz` without recalculating S-Band aliasing.**

### Orbital Physics (`epy_leo_channel.py`)
- Circular LEO model: `R_E = 6371.0 km`, `MU = 398600.4418 km^3/s^2`, default `orbit_km = 550.0 km`, pass sweep `p ∈ [-1.12, +1.12]`.
- Horizon occurs at `|p| = 1.0` (`slant_km ≈ 2704 km`); `|p| > 1.0` triggers LOS (`elev_deg = -10.0`, RF output muted to `0+0j`).
- Multi-band equivalent carrier (`fc_mhz`):
  - **VHF `145.8 MHz`:** Max Doppler `±3.40 kHz`, FSPL `130.5–144.4 dB`, `alpha_rain = 0.15`
  - **UHF `437.0 MHz`:** Max Doppler `±10.20 kHz`, FSPL `140.1–153.9 dB`, `alpha_rain = 0.40`
  - **S-Band `2200.0 MHz`:** Max Doppler `±51.27 kHz`, FSPL `154.1–167.9 dB`, `alpha_rain = 1.00`
- Uses a continuous phase accumulator (`self._phase`) across chunks to avoid phase discontinuities in audio and waterfall plots.

---

## 4. Critical Engineering & Compatibility Rules

1. **Cross-Version GNU Radio Compatibility (Windows `3.10.12.0` & Linux Lab `3.10.5.1`):**
   - Always use `blocks_throttle` (not `throttle2`) and `window.WIN_HAMMING` / `window.WIN_BLACKMAN_hARRIS` so `.grc` files open identically on the lab's Ubuntu/Linux GRC `3.10.5.1`.
   - Use only built-in GNU Radio 3.10 blocks and standard `PyQt5` / `numpy` / `math` / `threading` — no external `pip` dependencies.
2. **Thread-Safe GUI for Embedded Python Blocks (`epy_sat_dashboard.py`):**
   - Never run `Tkinter` or `matplotlib` GUIs inside a worker thread from GNU Radio's `work()` loop.
   - `epy_sat_dashboard.py` uses **`PyQt5` (`QtWidgets.QWidget` + `QPainter` + `QTimer`)** on the main Qt thread already owned by GNU Radio's `qt_gui` top block, guarded by `QtWidgets.QApplication.instance() is not None` (so headless unit tests pass), with `threading.Lock()` for data handoff and `QtCore.QMetaObject.invokeMethod(..., "close", QtCore.Qt.QueuedConnection)` in `stop()`.
3. **Sync Rule Between `epy_*.py` and `.grc` Files:**
   - GRC stores Embedded Python Block source inline under `parameters._source_code` and `parameters._io_cache` inside each `.grc` YAML file.
   - **Whenever you edit `epy_leo_channel.py`, `epy_doppler_comp.py`, or `epy_sat_dashboard.py`, you MUST re-embed both `_source_code` and the updated `_io_cache` (via `gnuradio.grc.core.utils.epy_block_io.extract`) into both `.grc` files and recompile with `grcc`.**
4. **Dashboard UI Design Standard:**
   - `epy_sat_dashboard.py` follows a restrained **light-mode scientific RF instrument** aesthetic (`#F4F6F8` canvas, `#FFFFFF` panels with `1px #CBD5E1` borders, `#1D4ED8` engineering accent, `Segoe UI` + tabular `Consolas` readouts). Do not revert to dark neon gradients, rounded pill badges, or decorative effects.

---

## 5. Build & Verification Commands (Windows Radioconda)

Radioconda is installed at `C:\Users\aryqn\radioconda\`. Run the full verification suite after any edit to Python blocks or `.grc` files:

```powershell
C:\Users\aryqn\radioconda\python.exe modul_5_satelit_leo\verify_grc.py
```

`verify_grc.py` performs three checks and must exit with code `0` (`ALL VERIFICATION CHECKS PASSED`):
1. Compiles both `.grc` files via `C:\Users\aryqn\radioconda\Scripts\grcc.exe`.
2. Runs orbital physics, FSPL, rain fade, LOS gating, and S-Band QPSK Doppler-lock unit tests.
3. Launches both compiled flowgraphs with live `PyQt5` QT GUI + `Satellite Ground Station Dashboard` for 3.5 seconds each to verify zero runtime exceptions.
