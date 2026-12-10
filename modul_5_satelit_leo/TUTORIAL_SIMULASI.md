# Tutorial Lengkap Simulasi Sistem Komunikasi Satelit LEO di GNU Radio Companion (Modul 5)

Folder `modul_5_satelit_leo/` berisi perangkat simulasi *end-to-end* **100% *full-software*** untuk memodelkan lintasan satelit **LEO (*Low Earth Orbit*, ketinggian 550 km)** pada **GNU Radio Companion (GRC 3.10+)** tanpa memerlukan perangkat keras RTL-SDR maupun antena satelit luar ruangan.

---

## 1. Daftar File di Dalam Folder

| File | Fungsi |
| :--- | :--- |
| `percobaan1_leo_wbfm.grc` | **Flowgraph Percobaan 1:** Pemancar audio WBFM satelit LEO + Kanal orbit LEO (Doppler, FSPL, *Rain Fade*, AOS/LOS) + Penerima WBFM + *Satellite Ground Station Dashboard*. |
| `percobaan2_leo_doppler_telemetry.grc` | **Flowgraph Percobaan 2:** Sistem *Dual-Service* (Audio WBFM + Telemetri Digital BPSK/QPSK pada subcarrier +60 kHz) + Blok **Doppler Compensator** (*Auto-Track* vs *Manual Tuning*) + *Constellation Sink*. |
| `epy_leo_channel.py` | Kode sumber *Embedded Python Block* **LEO Satellite Channel** (sudah tertanam di dalam kedua `.grc`, disediakan terpisah untuk referensi & modifikasi). |
| `epy_doppler_comp.py` | Kode sumber *Embedded Python Block* **Doppler Compensator** (sudah tertanam di dalam `percobaan2_leo_doppler_telemetry.grc`). |
| `epy_sat_dashboard.py` | Kode sumber *Embedded Python Block* **Satellite Ground Station Dashboard** (jendela visual PyQt5 orbit satelit, elevasi, *slant range*, Doppler, FSPL, *rain loss*, dan estimasi SNR). |
| `verify_grc.py` | Skrip verifikasi otomatis (kompilasi `grcc`, *unit test* fisika orbit & penguncian fase Doppler, serta *smoke test* GUI). |

> **Catatan:** File `.py` hasil kompilasi (`percobaan1_leo_wbfm.py` dan `percobaan2_leo_doppler_telemetry.py`) juga sudah digenerate oleh `grcc` dan bisa langsung dijalankan maupun dibuka lewat GRC.

---

## 2. Cara Membuka dan Menjalankan Simulasi

### A. Di Windows (Radioconda)
1. Buka **GNU Radio Companion** dari Start Menu (`radioconda -> GNU Radio Companion`).
2. Klik **File → Open**, lalu arahkan ke folder `modul_5_satelit_leo\` dan pilih:
   - `percobaan1_leo_wbfm.grc` (mulai dari ini terlebih dahulu), atau
   - `percobaan2_leo_doppler_telemetry.grc`.
3. Tekan tombol **Execute the flow graph** (ikon segitiga hijau **Play** atau tekan **`F6`**).
4. Akan muncul **2 jendela** secara bersamaan:
   - **Jendela Utama QT GUI** (berisi tombol pilihan pita frekuensi, *slider* kontrol, *Waterfall*, Spektrum, Audio/Konstelasi).
   - **Jendela `PENS Ground Station — LEO Satellite Monitor`** (visual animasi satelit melintas di atas Stasiun Bumi PENS Surabaya + panel telemetri *real-time*).

### B. Di Linux Lab (`gnuradio-companion` 3.10.5.1)
1. Buka terminal, masuk ke direktori folder `modul_5_satelit_leo`, lalu jalankan:
   ```bash
   gnuradio-companion percobaan1_leo_wbfm.grc
   ```
2. Tekan **`F6`** untuk menjalankan simulasi. Seluruh blok menggunakan komponen standar GNU Radio 3.10 dan PyQt5 bawaan sehingga berjalan identik di Linux lab.

---

## 3. Panduan Langkah demi Langkah — Percobaan 1 (`percobaan1_leo_wbfm.grc`)

Percobaan 1 berfokus memahami **tiga fenomena utama komunikasi satelit LEO** pada sinyal audio **WBFM** (kelanjutan Modul 2 & 3): **Doppler Shift**, **Free-Space Path Loss (FSPL) dinamis**, dan **Redaman Hujan (*Rain Fade*)**.

### Mengenal Kontrol GUI Percobaan 1
- **Pita Frekuensi Satelit (`band_fc`)**: Memilih pita kerja satelit (*complex baseband equivalent*):
  - `VHF 145.8 MHz (ISS/CubeSat)` → Doppler maks $\approx \pm 3{,}40\text{ kHz}$
  - `UHF 437.0 MHz (CubeSat)` → Doppler maks $\approx \pm 10{,}20\text{ kHz}$
  - `S-Band 2.2 GHz (Telemetry)` → Doppler maks $\approx \pm 51{,}3\text{ kHz}$
- **Mode Lintasan (`auto_pass`)**:
  - `Auto-Pass (30s)`: Satelit bergerak otomatis dari horizon Barat (**AOS**) → puncak langit (**Zenith 90°**) → horizon Timur (**LOS**) berulang setiap 30 detik.
  - `Manual Slider`: Membekukan posisi satelit sesuai nilai *slider* `Posisi Lintasan Manual`.
- **Posisi Lintasan Manual (`pass_pos`)**: Rentang `-1.1` hingga `+1.1` (aktif saat mode *Manual Slider*).
  - `|pass_pos| > 1.0` = satelit di bawah horizon (**LOS - NO SIGNAL**).
  - `pass_pos = -1.0` = satelit baru muncul di Barat (**AOS**, Doppler positif maksimum).
  - `pass_pos = 0.0` = tepat di atas kepala (**Zenith 90°**, *Slant Range* 550 km, Doppler 0 Hz, sinyal terkuat).
  - `pass_pos = +1.0` = satelit tenggelam di Timur (Doppler negatif maksimum).
- **Redaman Hujan Zenith (`rain_db`)**: Menambahkan simulasi cuaca hujan ($0\text{–}12\text{ dB}$ pada zenith; otomatis membesar saat elevasi rendah karena lintasan miring menembus atmosfer lebih tebal).
- **Noise AWGN (`noise_amp`)**: Mengatur intensitas derau kanal.
- **Frekuensi Audio (`audio_freq`) & Volume (`volume`)**: Mengatur nada uji WBFM (default 1000 Hz) dan volume ke speaker/headset.

### Skenario Pengamatan Percobaan 1
1. **Mengamati Kurva-S Doppler pada Waterfall (`Auto-Pass`):**
   - Pastikan `Mode Lintasan = Auto-Pass (30s)` dan pilih pita **S-Band 2.2 GHz** agar pergeseran frekuensi sangat kontras.
   - Buka tab **`Waterfall & Spektrum RF (Kurva-S Doppler)`**.
   - Tunggu ~15–30 detik: Anda akan melihat jejak spektrum WBFM bergeser dari sisi **kanan (`+51 kHz`)**, melintas tepat di **`0 Hz` saat Zenith**, lalu bergeser ke sisi **kiri (`-51 kHz`)** membentuk **kurva huruf S** yang merupakan ciri khas lintasan satelit LEO.
   - Perhatikan juga di jendela **LEO Satellite Monitor**: saat satelit melintasi Zenith, *Slant Range* turun dari ~2704 km ke **550 km**, FSPL turun ~13,8 dB, dan estimasi **SNR** mencapai puncak; sebaliknya saat mendekati horizon (AOS/LOS), noise pada audio terdengar meningkat hingga akhirnya terputus saat **LOS**.
2. **Membandingkan Pita VHF, UHF, dan S-Band (`Manual Slider`):**
   - Pindahkan `Mode Lintasan` ke **`Manual Slider`** dan geser `Posisi Lintasan Manual` ke `-0.85` (elevasi rendah mendekati horizon).
   - Klik bergantian **VHF 145.8 MHz → UHF 437.0 MHz → S-Band 2.2 GHz**.
   - Amati pada panel telemetri dan *Spektrum Frekuensi RX*: puncak spektrum WBFM pada **VHF** hanya bergeser ~3 kHz (masih lolos filter LPF 25 kHz sehingga audio tetap terdengar), sedangkan pada **S-Band** spektrum terlempar jauh keluar pita filter LPF (±45–50 kHz) sehingga **audio hilang/rusak** meskipun sinyal masih ada!
3. **Menguji Efek Redaman Hujan (*Rain Fade*) terhadap Pita Frekuensi:**
   - Pada `pass_pos = -0.6`, naikkan `Redaman Hujan Zenith` ke `8 dB`.
   - Bandingkan **VHF 145.8 MHz** vs **S-Band 2.2 GHz** di Dashboard: terlihat animasi titik hujan muncul, dan **Rain Fade Loss** jauh lebih besar pada S-Band dibanding VHF (sesuai sifat fisika propagasi gelombang radio).

---

## 4. Panduan Langkah demi Langkah — Percobaan 2 (`percobaan2_leo_doppler_telemetry.grc`)

Percobaan 2 mengembangkan Percobaan 1 menjadi sistem **Dual-Service Payload** (Audio WBFM di `0 Hz` + Telemetri Digital **BPSK/QPSK** pada subcarrier `+60 kHz`) dan memperkenalkan **Kompensasi Doppler** di Stasiun Bumi penerima.

### Kontrol Tambahan pada Percobaan 2
- **Kompensasi Doppler RX (`tracking_enable`)**:
  - `OFF / Manual Tuning`: Receiver tidak melakukan pelacakan Doppler otomatis; frekuensi hanya digeser sesuai nilai *slider* `Manual Doppler Tuning (Hz)`.
  - `AUTO-TRACK ON`: Receiver mengunci pergeseran Doppler secara koheren berdasarkan estimasi orbit.
- **Manual Doppler Tuning (`manual_offset`)**: Penggeser frekuensi manual (`-60 kHz` s.d. `+60 kHz`) untuk mencoba mengunci sinyal secara manual.
- **Modulasi Telemetri (`mod_scheme`)**: Berpindah secara *live* antara **BPSK** (2 titik konstelasi) dan **QPSK** (4 titik konstelasi).

### Skenario Pengamatan Percobaan 2
1. **Efek Doppler pada Konstelasi Digital (Tracking OFF):**
   - Setel `Mode Lintasan = Manual Slider`, `Posisi Lintasan = -0.5` (atau `-0.8`), `Pita Frekuensi = VHF 145.8 MHz`, `Kompensasi Doppler RX = OFF / Manual Tuning` (`manual_offset = 0`), dan `Modulasi Telemetri = QPSK`.
   - Buka tab **`Konstelasi Telemetri BPSK/QPSK`**.
   - Amati: titik-titik QPSK **tidak diam di 4 kuadran**, melainkan **berputar cepat membentuk lingkaran** karena adanya sisa pergeseran frekuensi Doppler ($\Delta f \neq 0 \Rightarrow \Delta \phi(t) = 2\pi \Delta f t$).
2. **Percobaan Manual Doppler Tuning:**
   - Masih dalam mode `OFF / Manual Tuning`, lihat nilai **Doppler Shift** pada tab `Audio WBFM & Metrik Orbit` atau jendela Dashboard (misal `+2400 Hz`).
   - Geser *slider* `Manual Doppler Tuning (Hz)` mendekati nilai tersebut. Perhatikan putaran konstelasi melambat hingga mendekati diam ketika selisihnya kecil, tetapi sulit diam sempurna jika satelit bergerak (`Auto-Pass`).
3. **Mengaktifkan `AUTO-TRACK ON`:**
   - Ubah `Mode Lintasan = Auto-Pass (30s)`, pilih pita **S-Band 2.2 GHz** (Doppler sangat besar hingga $\pm 51\text{ kHz}$).
   - Buka tab **`Spektrum & Waterfall (Pre vs Post Tracking)`**:
     - Kurva biru (**Pre-Tracking**) tetap bergerak ke kiri-kanan mengikuti Doppler.
     - Aktifkan **`AUTO-TRACK ON`**: kurva merah (**Post-Tracking**) langsung **terkunci kokoh di tengah (`0 Hz` untuk WBFM dan `+60 kHz` untuk Telemetri BPSK/QPSK)** sepanjang lintasan satelit!
   - Buka tab **`Konstelasi Telemetri BPSK/QPSK`**: keempat titik QPSK kini **terkunci diam** di masing-masing kuadran.
4. **Membandingkan Ketahanan BPSK vs QPSK terhadap *Rain Fade* & *Noise*:**
   - Dengan `AUTO-TRACK ON`, atur `pass_pos = -0.8` (elevasi rendah) dan naikkan `Noise AWGN` (`0.12`) atau `Redaman Hujan` (`8 dB`).
   - Bandingkan **QPSK** vs **BPSK** lewat tombol `Modulasi Telemetri`: pada BPSK jarak antar simbol lebih lebar sehingga dua awan titiknya masih terpisah jelas, sementara pada QPSK awan keempat titik lebih cepat melebar dan mendekati batas keputusan kuadran.

---

## 5. Eksperimen Tambahan & Modifikasi Mandiri

- **Mengganti Nada Uji dengan Rekaman Suara/Beacon (`.wav`):**
  Pada `percobaan1_leo_wbfm.grc`, blok paling kiri (`Signal Source`, 48 kHz) dapat diganti dengan blok **`Wav File Source`** (`Repeat: Yes`) yang memutar file audio mono 48 kHz (misalnya rekaman suara manusia atau sinyal *beacon* Morse), sehingga efek *fading* saat satelit muncul/tenggelam di horizon terdengar jauh lebih realistis.
- **Mengubah Ketinggian Orbit (`orbit_km`):**
  Klik dua kali blok **`LEO Satellite Channel`** dan **`Satellite Ground Station Dashboard`**, lalu ubah `orbit_km` dari `550.0` menjadi `1200.0` (MEO rendah) atau `350.0` (VLEO/ISS mendekati re-entry) dan amati perubahan *Slant Range* serta besarnya puncak Doppler.

---

## 6. Troubleshooting

1. **Pesan *Audio Underrun* (`aU`) atau tidak ada suara keluar:**
   - Pastikan speaker/headset komputer terpasang dan `Volume Audio` tidak bernilai `0`.
   - Jika mengalami `aU` berulang di laptop dengan CPU lambat, naikkan `Update Time` pada sink grafik atau tutup sementara tab grafik yang tidak diamati.
2. **Jendela `LEO Satellite Monitor` tertutup di belakang jendela QT GUI:**
   - Klik ikon Python/QT kedua pada *taskbar* Windows/Linux untuk menampilkan jendela `PENS Ground Station — LEO Satellite Monitor` di samping jendela QT GUI utama.
3. **Verifikasi Ulang dari Terminal (Opsional):**
   Untuk memastikan semua file `.grc` dan blok Python bebas error tanpa membuka GUI manual:
   ```powershell
   C:\Users\aryqn\radioconda\python.exe modul_5_satelit_leo\verify_grc.py
   ```
