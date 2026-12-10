# Simulasi Sistem Komunikasi Satelit LEO Berbasis GNU Radio Companion

[![GNU Radio 3.10+](https://img.shields.io/badge/GNU%20Radio-3.10%2B-orange)](https://www.gnuradio.org/)
[![Python 3 + PyQt5](https://img.shields.io/badge/UI-PyQt5%20%2F%20QT%20GUI-blue)](https://wiki.gnuradio.org/)
[![Full-Software Simulation](https://img.shields.io/badge/Mode-100%25%20Full--Software-green)](#arsitektur-sistem)

Repositori ini berisi perangkat lunak simulasi *end-to-end* untuk sistem komunikasi satelit LEO (*Low Earth Orbit*, ketinggian orbit $h = 550\text{ km}$) pada GNU Radio Companion (GRC 3.10+), lengkap dengan kode sumber *Embedded Python Block*, skrip pengujian otomatis, panduan simulasi, dan laporan hasil percobaan proyek (4 STr Teknik Telekomunikasi, Politeknik Elektronika Negeri Surabaya).

Simulasi dirancang 100% berbasis perangkat lunak agar karakteristik fisika kanal satelit LEO (pergeseran Doppler membentuk kurva-S, *Free-Space Path Loss* dinamis, redaman hujan bergantung sudut elevasi dan frekuensi, kondisi *Acquisition/Loss of Signal*, serta kompensasi Doppler otomatis pada sinyal analog WBFM dan telemetri digital BPSK/QPSK) dapat diamati secara *real-time* di laboratorium dalam ruangan tanpa memerlukan perangkat keras RTL-SDR maupun antena pelacak luar ruangan.

## Tautan Penting

- [Panduan Lengkap Simulasi (`docs/TUTORIAL_SIMULASI.md`)](docs/TUTORIAL_SIMULASI.md): Langkah instalasi, pengenalan kontrol GUI, skenario pengamatan Percobaan 1 & 2, eksperimen mandiri, dan *troubleshooting*.
- [Laporan Hasil Percobaan Proyek (PDF)](laporan/Laporan%20Hasil%20Percobaan%20Proyek%20-%20Simulasi%20Sistem%20Komunikasi%20Satelit%20LEO%20Berbasis%20GNU%20Radio%20Companion.pdf): Dokumen lengkap dasar teori, desain sistem, langkah percobaan, tabel pengamatan, analisis proyek, dan lampiran kode (36 halaman).
- [Laporan Hasil Percobaan Proyek (DOCX)](laporan/Laporan%20Hasil%20Percobaan%20Proyek%20-%20Simulasi%20Sistem%20Komunikasi%20Satelit%20LEO%20Berbasis%20GNU%20Radio%20Companion.docx): Dokumen Word yang dapat disunting dan diisi tabel pengamatannya.

![PENS Ground Station: LEO Pass & Link Monitor saat mendekati Zenith](docs/screenshots/p2_dash_zenith.jpg)
*Tampilan instrumen PENS Ground Station Monitor (`epy_sat_dashboard.py`) saat satelit melintas mendekati Zenith (elevasi 86,3°, slant range 551,0 km, SNR +35,1 dB).*

---

## Arsitektur Sistem

Seluruh sistem dimodelkan pada domain *complex baseband* dengan laju cuplik utama `samp_rate = 240 kHz` (kelipatan bulat 5 dari laju audio `audio_rate = 48 kHz`, rentang Nyquist `±120 kHz`) dan terbagi menjadi tiga segmen utama sebagaimana ditunjukkan pada diagram blok sistem di bawah ini.

![Diagram Blok Sistem Komunikasi Satelit LEO](laporan/latex/theory_figs/fig_teori1_blok_sistem_leo.drawio.png)

1. Segmen Antariksa (Payload Satelit)
   - Percobaan 1 membangkitkan sinyal audio WBFM pita dasar (`quad_rate = 240 kHz`, deviasi puncak `15 kHz`, bandwidth Carson sekitar `32 kHz`) terpusat di `0 Hz`.
   - Percobaan 2 menambahkan muatan telemetri digital (`4 kbaud`, `Repeat = 60`) yang dimodulasikan secara BPSK maupun QPSK dan dinaikkan ke subcarrier `+60 kHz` (amplitudo `0.45`), membentuk kanal *Dual-Service Payload* (WBFM + Telemetri Digital).
2. Kanal Propagasi Satelit LEO ([`simulasi/epy_leo_channel.py`](simulasi/epy_leo_channel.py))
   - Memodelkan orbit melingkar dengan jari-jari Bumi $R_E = 6.371\text{ km}$, konstanta gravitasi $\mu = 398.600{,}4418\text{ km}^3/\text{s}^2$, dan ketinggian default $h = 550\text{ km}$ (lintasan cakrawala AOS/LOS sekitar `2.704 km`).
   - Menghitung sudut geosentris, *slant range*, sudut elevasi $\theta$, kecepatan radial, dan pergeseran Doppler sesaat untuk setiap cuplikan dengan akumulator fase kontinu agar sinyal audio dan *waterfall* bebas diskontinuitas fase.
   - Menerapkan *Free-Space Path Loss* (FSPL) relatif terhadap Zenith, redaman hujan bergantung sudut elevasi $\propto 1/\sin\theta_{\text{eff}}$ dan koefisien pita frekuensi $\alpha_{\text{rain}}$, serta pemutusan sinyal RF (`0+0j`) ketika satelit berada di bawah horizon (`|pass_pos| > 1.0`).
3. Segmen Stasiun Bumi ([`simulasi/epy_doppler_comp.py`](simulasi/epy_doppler_comp.py) & [`simulasi/epy_sat_dashboard.py`](simulasi/epy_sat_dashboard.py))
   - Menggeser balik pergeseran frekuensi Doppler baik secara otomatis (`AUTO-TRACK ON`) menggunakan umpan maju estimasi Doppler maupun secara manual (`OFF / Manual Tuning`), dengan margin anti-aliasing S-Band pada Percobaan 2 sebesar `60 + 51,27 = 111,27 kHz < 120 kHz` (batas Nyquist).
   - Mendemodulasi audio WBFM melalui LPF `25 kHz` dan memisahkan sinyal telemetri subcarrier `+60 kHz` melalui *down-conversion* `-60 kHz` serta LPF `8 kHz` menuju *QT GUI Constellation Sink*.
   - Menampilkan instrumen PyQt5 *PENS Ground Station: LEO Pass & Link Monitor* yang berjalan aman pada *thread* utama Qt GNU Radio.

---

## Karakteristik Pita Frekuensi yang Disimulasikan

| Pita Frekuensi | Frekuensi Pembawa | Doppler Maksimum ($h = 550\text{ km}$) | Rentang FSPL (Zenith–Horizon) | Faktor Redaman Hujan ($\alpha_{\text{rain}}$) | Dampak ke Filter LPF RX 25 kHz (Tanpa Tracking) |
| :--- | :---: | :---: | :---: | :---: | :--- |
| VHF (ISS / CubeSat) | 145,8 MHz | ±3,40 kHz | 130,5 – 144,4 dB | 0,15 | Sinyal masih berada dalam passband LPF, audio terdengar |
| UHF (CubeSat) | 437,0 MHz | ±10,20 kHz | 140,1 – 153,9 dB | 0,40 | Tepi spektrum mulai terpotong pada elevasi rendah |
| S-Band (Telemetry) | 2.200,0 MHz | ±51,27 kHz | 154,1 – 167,9 dB | 1,00 | Spektrum keluar dari passband LPF saat elevasi rendah, audio terputus |

---

## Rincian Percobaan dan Hasil Simulasi

### Percobaan 1: Downlink WBFM dan Dinamika Kanal LEO

File flowgraph: [`simulasi/percobaan1_leo_wbfm.grc`](simulasi/percobaan1_leo_wbfm.grc)

Percobaan ini memvisualisasikan kurva-S pergeseran Doppler pada *Waterfall Sink*, pengaruh perubahan jarak miring terhadap SNR dan FSPL pada mode *Auto-Pass* (30 detik per lintasan) maupun *Manual Slider*, pergeseran spektrum melewati batas filter penerima saat pita S-Band dipilih pada elevasi rendah, serta peningkatan redaman hujan terhadap frekuensi kerja.

| Diagram Alir GRC Percobaan 1 | Spektrum S-Band Keluar dari LPF (`pass_pos = -0,85`) |
| :---: | :---: |
| ![Diagram Blok GRC Percobaan 1](docs/screenshots/bd_p1_1.jpeg) | ![Spektrum RX S-Band keluar LPF](docs/screenshots/p1_sband_spec.jpeg) |

![Efek Rain Fade 8 dB pada pita S-Band di Dashboard](docs/screenshots/p1_rain_sband.jpeg)
*Pengujian redaman hujan Zenith 8 dB pada pita S-Band 2,20 GHz saat elevasi 12,0° menghasilkan Slant Rain Loss sebesar 30,00 dB dan penurunan SNR hingga +1,9 dB (`AOS · DEGRADED`).*

### Percobaan 2: Dual-Service Payload dan Kompensasi Doppler Otomatis

File flowgraph: [`simulasi/percobaan2_leo_doppler_telemetry.grc`](simulasi/percobaan2_leo_doppler_telemetry.grc)

Percobaan 2 menggabungkan layanan suara WBFM (`0 Hz`) dengan telemetri digital BPSK/QPSK pada subcarrier `+60 kHz`, lalu membandingkan spektrum sebelum dan sesudah kompensasi Doppler (*Pre-Tracking vs Post-Tracking*) serta kestabilan diagram konstelasi QPSK/BPSK. Pemilihan skema BPSK dan QPSK dilakukan secara langsung melalui tabel simbol berpanjang 4 elemen pada blok *QT GUI Chooser* tanpa perlu memulai ulang simulasi.

| Diagram Alir GRC Percobaan 2 | Kontrol GUI & Waterfall Kurva-S Pre-Tracking |
| :---: | :---: |
| ![Diagram Blok GRC Percobaan 2](docs/screenshots/bd_p2_1.jpeg) | ![Waterfall dan kontrol GUI Percobaan 2](docs/screenshots/p2_waterfall_ctrl.jpg) |

| Spektrum Pre-Tracking vs Post-Tracking Terkunci | Konstelasi QPSK Berputar Saat Tracking OFF |
| :---: | :---: |
| ![Spektrum Pre-Tracking vs Post-Tracking](docs/screenshots/p2_spectrum.jpg) | ![Konstelasi QPSK berputar saat Doppler belum dikompensasi](docs/screenshots/p2_constellation.jpg) |

---

## Cara Instalasi dan Menjalankan

### Prasyarat
- GNU Radio Companion (GRC) versi 3.10 atau lebih baru:
  - Windows: [Radioconda](https://github.com/ryanvolz/radioconda) (sudah menyertakan GNU Radio, Python 3, NumPy, dan PyQt5).
  - Linux (Ubuntu/Debian lab): paket `gnuradio` (misalnya versi 3.10.5.1+) beserta `python3-pyqt5` dan `python3-numpy`.
- Tidak memerlukan perangkat keras SDR eksternal maupun instalasi pustaka `pip` tambahan.

### Langkah Cepat Menjalankan Simulasi
1. *Clone* repositori ini ke komputer lokal:
   ```bash
   git clone https://github.com/aryqnugroho/praktikum-komunikasi-radio-satelit.git
   cd praktikum-komunikasi-radio-satelit
   ```
2. Buka GNU Radio Companion, lalu buka [`simulasi/percobaan1_leo_wbfm.grc`](simulasi/percobaan1_leo_wbfm.grc) atau [`simulasi/percobaan2_leo_doppler_telemetry.grc`](simulasi/percobaan2_leo_doppler_telemetry.grc) dan tekan `F6` (*Execute*).
3. Ikuti skenario pengujian lengkap di [Panduan Simulasi (`docs/TUTORIAL_SIMULASI.md`)](docs/TUTORIAL_SIMULASI.md).

### Verifikasi Otomatis (Windows Radioconda)
Untuk mengompilasi ulang kedua `.grc` memakai `grcc`, menjalankan *unit test* fisika orbit & penguncian fase Doppler S-Band, serta melakukan *smoke test* GUI PyQt5 secara otomatis:

```powershell
C:\Users\aryqn\radioconda\python.exe simulasi\verify_grc.py
```

---

## Laporan Hasil Percobaan dan Kompilasi Dokumen

Dokumen laporan proyek tersedia dalam format PDF dan Word di folder `laporan/`:
- [Laporan Hasil Percobaan Proyek (PDF)](laporan/Laporan%20Hasil%20Percobaan%20Proyek%20-%20Simulasi%20Sistem%20Komunikasi%20Satelit%20LEO%20Berbasis%20GNU%20Radio%20Companion.pdf)
- [Laporan Hasil Percobaan Proyek (DOCX)](laporan/Laporan%20Hasil%20Percobaan%20Proyek%20-%20Simulasi%20Sistem%20Komunikasi%20Satelit%20LEO%20Berbasis%20GNU%20Radio%20Companion.docx)

Jika ingin mengompilasi ulang dokumen dari sumber LaTeX di [`laporan/latex/`](laporan/latex/):
```powershell
# Kompilasi PDF via XeLaTeX (dari direktori laporan/latex/)
xelatex -interaction=nonstopmode modul5_satelit_leo.tex
xelatex -interaction=nonstopmode modul5_satelit_leo.tex

# Ekspor DOCX hitam-putih terformat via Pandoc + python-docx (dari root repositori)
python laporan\latex\build_docx.py
```

---

## Struktur Direktori Repositori

```text
.
├── .gitignore
├── AGENTS.md                           # Panduan konteks teknis untuk AI coding agents
├── README.md                           # Dokumentasi utama proyek (berkas ini)
├── docs/
│   ├── TUTORIAL_SIMULASI.md            # Panduan langkah demi langkah percobaan simulasi
│   └── screenshots/                    # Tangkapan layar flowgraph, waterfall, spektrum, konstelasi, dan dashboard
├── simulasi/
│   ├── percobaan1_leo_wbfm.grc         # Flowgraph Percobaan 1 (WBFM + Kanal LEO)
│   ├── percobaan1_leo_wbfm.py          # Hasil kompilasi grcc Percobaan 1
│   ├── percobaan2_leo_doppler_telemetry.grc  # Flowgraph Percobaan 2 (WBFM + BPSK/QPSK + Doppler Tracking)
│   ├── percobaan2_leo_doppler_telemetry.py   # Hasil kompilasi grcc Percobaan 2
│   ├── epy_leo_channel.py              # Embedded Python Block: Kanal Propagasi LEO
│   ├── epy_doppler_comp.py             # Embedded Python Block: Kompensator Doppler
│   ├── epy_sat_dashboard.py            # Embedded Python Block: Dashboard PyQt5 Stasiun Bumi
│   └── verify_grc.py                   # Suite verifikasi grcc, unit test fisika, dan smoke test GUI
└── laporan/
    ├── Laporan Hasil Percobaan Proyek - Simulasi Sistem Komunikasi Satelit LEO Berbasis GNU Radio Companion.pdf
    ├── Laporan Hasil Percobaan Proyek - Simulasi Sistem Komunikasi Satelit LEO Berbasis GNU Radio Companion.docx
    └── latex/
        ├── modul5_satelit_leo.tex      # Sumber LaTeX laporan proyek
        ├── build_docx.py               # Konverter LaTeX -> DOCX akademik monokrom
        ├── gen_theory_figs.py          # Generator grafik teori geometri dan kurva Doppler/FSPL
        └── theory_figs/                # Diagram blok Draw.io dan grafik teori orbit
```
