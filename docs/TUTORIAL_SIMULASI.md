# Tutorial Lengkap Simulasi Sistem Komunikasi Satelit LEO di GNU Radio Companion

> Navigasi Cepat: [Kembali ke README Utama](../README.md) | [Laporan Proyek (PDF)](../laporan/Laporan%20Hasil%20Percobaan%20Proyek%20-%20Simulasi%20Sistem%20Komunikasi%20Satelit%20LEO%20Berbasis%20GNU%20Radio%20Companion.pdf) | [Laporan Proyek (DOCX)](../laporan/Laporan%20Hasil%20Percobaan%20Proyek%20-%20Simulasi%20Sistem%20Komunikasi%20Satelit%20LEO%20Berbasis%20GNU%20Radio%20Companion.docx)

Folder [`simulasi/`](../simulasi/) berisi perangkat simulasi *end-to-end* 100% berbasis perangkat lunak (*full-software*) untuk memodelkan lintasan satelit LEO (*Low Earth Orbit*, ketinggian 550 km) pada GNU Radio Companion (GRC 3.10+) tanpa memerlukan perangkat keras RTL-SDR maupun antena satelit luar ruangan.

---

## 1. Daftar Berkas di Folder Simulasi

| Berkas | Fungsi |
| :--- | :--- |
| [`percobaan1_leo_wbfm.grc`](../simulasi/percobaan1_leo_wbfm.grc) | Flowgraph Percobaan 1: pemancar audio WBFM satelit LEO, kanal orbit LEO (Doppler, FSPL, *Rain Fade*, AOS/LOS), penerima WBFM, dan *Satellite Ground Station Dashboard*. |
| [`percobaan2_leo_doppler_telemetry.grc`](../simulasi/percobaan2_leo_doppler_telemetry.grc) | Flowgraph Percobaan 2: sistem *Dual-Service* (audio WBFM 0 Hz + telemetri digital BPSK/QPSK pada subcarrier +60 kHz), blok *Doppler Compensator* (*Auto-Track* vs *Manual Tuning*), dan *Constellation Sink*. |
| [`epy_leo_channel.py`](../simulasi/epy_leo_channel.py) | Kode sumber *Embedded Python Block* LEO Satellite Channel (sudah tertanam di dalam kedua `.grc`, disediakan terpisah untuk referensi dan modifikasi). |
| [`epy_doppler_comp.py`](../simulasi/epy_doppler_comp.py) | Kode sumber *Embedded Python Block* Doppler Compensator (sudah tertanam di dalam `percobaan2_leo_doppler_telemetry.grc`). |
| [`epy_sat_dashboard.py`](../simulasi/epy_sat_dashboard.py) | Kode sumber *Embedded Python Block* Satellite Ground Station Dashboard (jendela visual PyQt5 untuk elevasi, *slant range*, Doppler, FSPL, *rain loss*, dan estimasi SNR). |
| [`verify_grc.py`](../simulasi/verify_grc.py) | Skrip verifikasi otomatis (kompilasi `grcc`, *unit test* fisika orbit dan penguncian fase Doppler, serta *smoke test* GUI). |

Catatan: Berkas `.py` hasil kompilasi (`percobaan1_leo_wbfm.py` dan `percobaan2_leo_doppler_telemetry.py`) juga tersedia di [`simulasi/`](../simulasi/) agar dapat langsung dieksekusi maupun dikompilasi ulang melalui GRC.

---

## 2. Cara Membuka dan Menjalankan Simulasi

### 2.1 Di Windows (Radioconda)
1. Buka GNU Radio Companion dari Start Menu (`radioconda -> GNU Radio Companion`).
2. Klik `File -> Open`, lalu arahkan ke folder `simulasi\` dan pilih:
   - `percobaan1_leo_wbfm.grc` (disarankan mulai dari percobaan ini), atau
   - `percobaan2_leo_doppler_telemetry.grc`.
3. Tekan tombol *Execute the flow graph* (ikon Play hijau atau tombol `F6`).
4. Dua jendela akan terbuka secara bersamaan:
   - Jendela utama QT GUI (tombol pemilihan pita frekuensi, slider kontrol, Waterfall, Spektrum, dan Audio/Konstelasi).
   - Jendela `PENS Ground Station: LEO Satellite Monitor` yang menampilkan animasi lintasan satelit di atas Stasiun Bumi PENS Surabaya beserta panel telemetri *real-time*.

### 2.2 Di Linux (`gnuradio-companion` 3.10.5.1+)
1. Buka terminal, masuk ke direktori `simulasi/`, lalu jalankan:
   ```bash
   gnuradio-companion percobaan1_leo_wbfm.grc
   ```
2. Tekan `F6` untuk menjalankan simulasi. Seluruh blok memakai komponen standar GNU Radio 3.10 dan PyQt5 bawaan tanpa paket `pip` tambahan.

---

## 3. Panduan Langkah demi Langkah: Percobaan 1 (`percobaan1_leo_wbfm.grc`)

Percobaan 1 berfokus pada tiga fenomena utama kanal satelit LEO terhadap sinyal audio WBFM: pergeseran frekuensi Doppler (*Doppler Shift*), rugi-rugi lintasan bebas dinamis (*Free-Space Path Loss* / FSPL), dan redaman hujan (*Rain Fade*).

### 3.1 Mengenal Kontrol GUI Percobaan 1
- Pita Frekuensi Satelit (`band_fc`): Memilih pita kerja satelit (*complex baseband equivalent*):
  - `VHF 145.8 MHz (ISS/CubeSat)` dengan Doppler maksimum sekitar ±3,40 kHz
  - `UHF 437.0 MHz (CubeSat)` dengan Doppler maksimum sekitar ±10,20 kHz
  - `S-Band 2.2 GHz (Telemetry)` dengan Doppler maksimum sekitar ±51,27 kHz
- Mode Lintasan (`auto_pass`):
  - `Auto-Pass (30s)`: Satelit bergerak otomatis dari horizon Barat (AOS), melewati Zenith (90°), hingga horizon Timur (LOS) berulang setiap 30 detik.
  - `Manual Slider`: Menahan posisi satelit sesuai nilai slider `Posisi Lintasan Manual`.
- Posisi Lintasan Manual (`pass_pos`): Rentang `-1.1` hingga `+1.1` (aktif pada mode Manual Slider).
  - `|pass_pos| > 1.0`: satelit berada di bawah horizon (`LOS - NO SIGNAL`).
  - `pass_pos = -1.0`: satelit muncul di horizon Barat (AOS, Doppler positif maksimum).
  - `pass_pos = 0.0`: tepat di Zenith (90°, *Slant Range* 550 km, Doppler 0 Hz, sinyal terkuat).
  - `pass_pos = +1.0`: satelit tenggelam di horizon Timur (Doppler negatif maksimum).
- Redaman Hujan Zenith (`rain_db`): Menambahkan redaman hujan `0–12 dB` pada arah Zenith; nilainya otomatis membesar pada elevasi rendah karena lintasan miring menembus lapisan atmosfer lebih panjang.
- Noise AWGN (`noise_amp`), Frekuensi Audio (`audio_freq`), dan Volume (`volume`): Mengatur derau kanal serta nada uji WBFM (default 1000 Hz).

### 3.2 Skenario Pengamatan Percobaan 1
1. Mengamati Kurva-S Doppler pada Waterfall (`Auto-Pass`):
   - Pastikan `Mode Lintasan = Auto-Pass (30s)` dan pilih pita `S-Band 2.2 GHz` agar pergeseran frekuensi terlihat kontras.
   - Buka tab `Waterfall & Spektrum RF (Kurva-S Doppler)`.
   - Selama ~30 detik satu siklus lintasan, jejak spektrum WBFM bergerak dari sisi kanan (`+51 kHz`), melintasi `0 Hz` saat Zenith, lalu bergeser ke kiri (`-51 kHz`) membentuk kurva huruf S khas satelit LEO.
   - Pada jendela `LEO Satellite Monitor`, *Slant Range* turun dari ~2704 km menjadi 550 km saat Zenith, FSPL berkurang ~13,8 dB, dan estimasi SNR mencapai puncaknya.

   ![Dashboard Percobaan 1 pada posisi manual -0,85 di pita VHF](screenshots/p1_dash_manual_085.jpeg)

2. Membandingkan Pita VHF, UHF, dan S-Band (`Manual Slider`):
   - Ubah `Mode Lintasan` ke `Manual Slider` dan atur `Posisi Lintasan Manual` ke `-0.85` (elevasi rendah, sekitar 3,7°).
   - Klik bergantian `VHF 145.8 MHz`, `UHF 437.0 MHz`, dan `S-Band 2.2 GHz`.
   - Pada VHF, spektrum hanya bergeser ~3,4 kHz sehingga masih lolos LPF 25 kHz dan audio tetap terdengar. Pada S-Band, spektrum bergeser ke sekitar `+51 kHz` sehingga keluar dari pita filter LPF 25 kHz dan audio teredam meskipun sinyal RF masih terlihat di spektrum.

   ![Spektrum RX S-Band 2,2 GHz bergeser keluar pita LPF 25 kHz pada elevasi rendah](screenshots/p1_sband_spec.jpeg)

3. Menguji Efek Redaman Hujan (*Rain Fade*) terhadap Pita Frekuensi:
   - Pada kondisi mendekati horizon (misalnya elevasi 12°), naikkan `Redaman Hujan Zenith` ke `8 dB`.
   - Bandingkan pembacaan `Slant Rain Loss` antara VHF 145,8 MHz dan S-Band 2,2 GHz pada Dashboard: animasi hujan muncul pada panel geometri dan redaman pada S-Band jauh lebih besar dibandingkan VHF.

   ![Efek Rain Fade 8 dB pada pita S-Band di dashboard stasiun bumi](screenshots/p1_rain_sband.jpeg)

---

## 4. Panduan Langkah demi Langkah: Percobaan 2 (`percobaan2_leo_doppler_telemetry.grc`)

Percobaan 2 memperluas Percobaan 1 menjadi sistem *Dual-Service Payload* (Audio WBFM di `0 Hz` + Telemetri Digital BPSK/QPSK pada subcarrier `+60 kHz`) dan menambahkan blok kompensasi Doppler pada penerima Stasiun Bumi.

### 4.1 Kontrol Tambahan pada Percobaan 2
- Kompensasi Doppler RX (`tracking_enable`):
  - `OFF / Manual Tuning`: Penerima tidak melakukan pelacakan otomatis; frekuensi hanya digeser sebesar nilai slider `Manual Doppler Tuning (Hz)`.
  - `AUTO-TRACK ON`: Penerima melacak dan mengunci pergeseran Doppler secara koheren menggunakan estimasi frekuensi Doppler.
- Manual Doppler Tuning (`manual_offset`): Slider `-60 kHz` hingga `+60 kHz` untuk penalaan manual.
- Modulasi Telemetri (`mod_scheme`): Berpindah secara langsung (*live*) antara `BPSK` (2 titik konstelasi) dan `QPSK` (4 titik konstelasi) tanpa menghentikan simulasi.

### 4.2 Skenario Pengamatan Percobaan 2
1. Efek Doppler pada Konstelasi Digital (`OFF / Manual Tuning`):
   - Atur `Mode Lintasan = Manual Slider`, `Posisi Lintasan = -0.5` (atau `-0.8`), `Pita Frekuensi = VHF 145.8 MHz`, `Kompensasi Doppler RX = OFF / Manual Tuning` (`manual_offset = 0`), dan `Modulasi Telemetri = QPSK`.
   - Buka tab `Konstelasi Telemetri BPSK/QPSK`. Titik-titik QPSK terlihat berputar membentuk cincin karena adanya sisa offset frekuensi Doppler yang menyebabkan rotasi fase berkelanjutan.

   ![Konstelasi QPSK berputar membentuk cincin ketika kompensasi Doppler tidak aktif](screenshots/p2_constellation.jpg)

2. Percobaan Manual Doppler Tuning:
   - Masih pada mode `OFF / Manual Tuning`, amati nilai `Doppler Shift` di Dashboard (misalnya sekitar `+2400 Hz`).
   - Geser slider `Manual Doppler Tuning (Hz)` mendekati nilai tersebut. Putaran konstelasi melambat ketika selisih frekuensi mengecil, namun sulit dipertahankan stabil pada mode `Auto-Pass` karena Doppler berubah terus terhadap waktu.

3. Mengaktifkan `AUTO-TRACK ON`:
   - Ubah `Mode Lintasan = Auto-Pass (30s)` dan pilih pita `S-Band 2.2 GHz` (pergeseran Doppler hingga ±51,27 kHz).
   - Buka tab `Spektrum & Waterfall (Pre vs Post Tracking)`:
     - Jejak waterfall menunjukkan kurva-S Doppler sebelum pelacakan untuk layanan WBFM (`0 Hz`) dan telemetri (`+60 kHz`).
     - Saat `AUTO-TRACK ON` diaktifkan, kurva spektrum `Post-Tracking (Locked)` terkunci kokoh di `0 Hz` dan `+60 kHz` sepanjang lintasan.
   - Pada tab `Konstelasi Telemetri BPSK/QPSK`, keempat titik QPSK terkunci stabil di empat kuadran.

   ![Tampilan kontrol GUI dan Waterfall Pre-Tracking pada Percobaan 2](screenshots/p2_waterfall_ctrl.jpg)

   ![Perbandingan spektrum Post-Tracking yang terkunci di 0 Hz dan +60 kHz](screenshots/p2_spectrum.jpg)

4. Membandingkan Ketahanan BPSK dan QPSK terhadap *Rain Fade* dan *Noise*:
   - Dengan `AUTO-TRACK ON`, atur `pass_pos = -0.8` dan naikkan `Noise AWGN` (`0.12`) atau `Redaman Hujan` (`8 dB`).
   - Ganti tombol `Modulasi Telemetri` antara `BPSK` dan `QPSK`: pada BPSK jarak antar simbol lebih lebar sehingga pemisahan titik masih terlihat jelas, sedangkan pada QPSK penyebaran titik lebih cepat mendekati batas antar kuadran.

---

## 5. Eksperimen Tambahan dan Modifikasi Mandiri

- Mengganti Nada Uji dengan Rekaman Audio/Beacon (`.wav`):
  Pada `percobaan1_leo_wbfm.grc`, blok paling kiri (`Signal Source`, 48 kHz) dapat diganti dengan blok `Wav File Source` (`Repeat: Yes`) yang memutar berkas audio mono 48 kHz (misalnya rekaman suara atau sinyal *beacon* Morse), sehingga efek *fading* saat satelit muncul dan tenggelam di horizon terdengar lebih realistis.
- Mengubah Ketinggian Orbit (`orbit_km`):
  Klik dua kali blok `LEO Satellite Channel` dan `Satellite Ground Station Dashboard`, lalu ubah `orbit_km` dari `550.0` menjadi `1200.0` atau `350.0` untuk mengamati perubahan *Slant Range* serta puncak Doppler.

---

## 6. Pemecahan Masalah (*Troubleshooting*)

1. Pesan *Audio Underrun* (`aU`) atau tidak ada suara:
   - Pastikan perangkat audio/headset terhubung dan `Volume Audio` tidak bernilai `0`.
   - Jika `aU` muncul berulang pada CPU dengan beban tinggi, naikkan `Update Time` pada *sink* grafik atau pilih tab grafik yang sedang diamati saja.
2. Jendela `LEO Satellite Monitor` tertutup di belakang jendela QT GUI:
   - Pilih ikon jendela Python/Qt kedua pada *taskbar* untuk menampilkan `PENS Ground Station: LEO Satellite Link Monitor` berdampingan dengan jendela QT GUI utama.
3. Verifikasi Otomatis dari Terminal (Windows Radioconda):
   ```powershell
   C:\Users\aryqn\radioconda\python.exe simulasi\verify_grc.py
   ```
