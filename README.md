# Praktikum Sistem Komunikasi Radio dan Satelit — PENS

Repositori materi praktikum, laporan sementara, dan perangkat simulasi **GNU Radio Companion (GRC 3.10+)** untuk mata kuliah **Praktikum Sistem Komunikasi Radio dan Satelit** (4 STr Teknik Telekomunikasi, Politeknik Elektronika Negeri Surabaya).

## Fokus Utama: Simulasi Komunikasi Satelit LEO (`modul_5_satelit_leo/`)

Karena perangkat laboratorium (**RTL-SDR Blog V4**) menggunakan antena VHF dalam ruangan yang sulit menangkap sinyal satelit secara langsung, folder [`modul_5_satelit_leo/`](modul_5_satelit_leo/) menyediakan simulasi **100% *full-software*** pada GNU Radio Companion untuk mempelajari fenomena nyata lintasan satelit **LEO (*Low Earth Orbit*, $h = 550\text{ km}$)**:

- **Percobaan 1 ([`percobaan1_leo_wbfm.grc`](modul_5_satelit_leo/percobaan1_leo_wbfm.grc)):** Downlink audio **WBFM** melalui kanal satelit LEO dengan pilihan pita **VHF 145,8 MHz**, **UHF 437,0 MHz**, dan **S-Band 2,2 GHz**, mode **Auto-Pass (30s)** & **Manual Slider**, simulasi *Slant-Range FSPL*, *Rain Fade*, *AWGN*, kurva-S Doppler pada *Waterfall Sink*, serta instrumen visual **PENS Ground Station — LEO Pass & Link Monitor**.
- **Percobaan 2 ([`percobaan2_leo_doppler_telemetry.grc`](modul_5_satelit_leo/percobaan2_leo_doppler_telemetry.grc)):** *Dual-service payload* (audio **WBFM** di `0 Hz` + telemetri digital **BPSK/QPSK** di subcarrier `+60 kHz`), komparasi spektrum *Pre-Tracking vs Post-Tracking*, kompensasi Doppler (**OFF / Manual Tuning** vs **AUTO-TRACK ON**), dan pengamatan rotasi/penguncian konstelasi pada *QT GUI Constellation Sink*.

## Quick Start

1. Buka **GNU Radio Companion (GRC 3.10+)** di Windows (Radioconda) atau Linux lab (`gnuradio-companion`).
2. Buka `modul_5_satelit_leo/percobaan1_leo_wbfm.grc` atau `modul_5_satelit_leo/percobaan2_leo_doppler_telemetry.grc`, lalu tekan **`F6`** (*Execute*).
3. Ikuti panduan lengkap langkah demi langkah di **[`modul_5_satelit_leo/TUTORIAL_SIMULASI.md`](modul_5_satelit_leo/TUTORIAL_SIMULASI.md)**.

### Verifikasi Otomatis (Windows Radioconda)
```powershell
C:\Users\aryqn\radioconda\python.exe modul_5_satelit_leo\verify_grc.py
```

## Struktur Repositori

- [`modul_5_satelit_leo/`](modul_5_satelit_leo/) — Flowgraph `.grc`, 3 *Embedded Python Block* (`epy_leo_channel.py`, `epy_doppler_comp.py`, `epy_sat_dashboard.py`), skrip verifikasi, dan [`TUTORIAL_SIMULASI.md`](modul_5_satelit_leo/TUTORIAL_SIMULASI.md).
- [`laporan/`](laporan/) — Modul Praktikum 1–4, Laporan Sementara 1–4, dan draf referensi Modul 5 sebelumnya.
- [`fig/`](fig/) — Aset gambar pendukung praktikum.
- [`AGENTS.md`](AGENTS.md) — Dokumentasi konteks teknis lengkap berbahasa Inggris untuk *AI coding agents*.
