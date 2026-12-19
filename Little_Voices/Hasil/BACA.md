# Little Voices · Sampai Pagi Dulu — Hasil

| Berkas | Isi |
|---|---|
| `Little_Voices_Sampai_Pagi_Dulu.mp4` | Film final 1080 × 1920, 24 fps, H.264 + AAC 48 kHz stereo |
| `Little_Voices.srt` | 88 potongan teks, kata demi kata sesuai naskah, waktu sesuai film final |
| `Laporan_Periksa.txt`, `Periksa_Adegan.jpg` | Hasil pemeriksaan otomatis dan satu bingkai per adegan |
| `kode/` | Kode yang dapat dijalankan ulang |

## Menjalankan ulang

Dari folder proyek (`Little_Voices/`), dengan Python 3.9+, `numpy`, `Pillow` dan FFmpeg (libass, libx264):

```
python3 Hasil/kode/build.py              # tanpa narasi
python3 Hasil/kode/build.py narasi.wav   # dengan rekaman narasi
```

Urutannya: `timeline.py` (jeda arahan → `timeline_final.json` + SRT), `audio.py` (tata suara dan musik → `kode/build/mix.wav`), `visual.py` (gambar, teks, mux) dan `periksa.py`.

## Keputusan penyuntingan

- **Jeda tambahan** (`timeline.py`, `GAPS`): 1,0 s setelah “Kamu kapan?”, 0,5 s setelah “Tiga puluh ribu lembar.”, 0,5 s sebelum ia mengangguk, 0,75 s sebelum “Kita.”, dan tahan 1,5 s setelah baris penutup sebelum fade. Durasi menjadi 3:03,25 (acuan 2:59 + 4,25 s jeda). Setiap potongan teks tetap tampil selama durasi aslinya.
- **Gambar**: setiap ilustrasi diperbesar 2× (Lanczos) lalu digerakkan pelan dengan sasaran per adegan, misalnya senyum ke dasi (02), mata (03), ember (06) dan kertas hangat (14, dorongan paling dekat). Proporsi panorama dijaga. Teks berada di atas dan di bawah pita gambar. Potongan langsung antaradegan. Grading per adegan: kilatan cahaya sore saat “Plung.” (09), memori yang mendingin menjadi malam lalu menghilang sehingga “Kita.” muncul sendirian (11), dan cahaya fajar yang menghangat (14). Hujan prosedural dipakai di adegan luar ruang (01, 13, 15), ditambah grain halus.
- **Tipografi dan warna** diambil dari carousel: navy `#0F1F2F`/`#0A1825` dengan aksen amber untuk malam, krem dengan aksen karat untuk siang, kilas balik dan pagi. Huruf yang dipakai Fraunces (judul), Lora (teks), dan DM Mono (jam cerita dan nomor adegan). Suara batin dan pesan ditulis miring berwarna aksen.
- **Suara**: semua disintesis di `audio.py`, tanpa sampel. Di kios terdengar hujan di luar dan di balik dinding, seng atap, dengung lampu dan kipas mesin fotokopi, serta kertas, jilid, pensil dan kalkulator. Angin juga mengangkat seng. Tetesan ke ember berlanjut hingga “Plung.” yang menyambung ke bola di selokan. Hujan diturunkan sebelum “Kalau aku yang habis, siapa yang tahu?”. Ketikan di ponsel, tiga ketukan pintu, ketikan yang melambat, mesin fotokopi dan kertas keluar, burung fajar, serta 17 langkah di bawah payung melengkapi lanskap suara.
- **Musik orisinal** (piano aditif, gitar Karplus–Strong, pad): sebuah tema “Kita” dalam D mayor. Kuint rendah yang sama menandai “Kamu kapan?” di awal dan di akhir, lalu dijawab akor D pada “Sekarang.”. Adegan 11 memakai tiga nada lalu empat nada (“Tiga dan empat”), hening, lalu satu akor untuk “Kita.”.

## Narasi

Materi awal tidak memuat rekaman suara. Model TTS berbahasa Indonesia tidak tersedia secara lokal di lingkungan render ini, jadi film ini dipandu teks. Untuk menambahkan narasi, rekam `Video/Narasi.txt` sesuai waktu di `Little_Voices.srt`, lalu jalankan `python3 Hasil/kode/build.py narasi.wav`. Musik dan suasana akan otomatis turun di bawah suara. Jika tempo rekaman berbeda, sesuaikan `mulai_ms`/`akhir_ms` di `Video/Timeline.json` lebih dulu.

## Tiga versi penutup

Supaya persahabatan Dimas dan tokoh aku terbaca sebagai setia kawan, adegan 13 dan 15 memakai ilustrasi baru, dan dua baris di adegan 15 ditulis ulang. Adegan 13 sama di ketiga versi: Dimas datang membawa kopi dan gorengan. Pengaturan tiap versi ada di `kode/varian.json`.

| Versi | Gambar adegan 15 | Cue 84–85 | Suara |
|---|---|---|---|
| A · Motor | `Ilustrasi/15A_motor.png` | “Sekarang.” Dimas menyalakan motornya. / Aku membonceng, memeluk skripsiku. | motor diselah lalu melaju |
| B · Payung untuk Skripsi | `Ilustrasi/15B_payung.png` | “Sekarang.” Dimas memayungi skripsiku. / Kami berdua basah kuyup. | 17 langkah, dua orang |
| C · Mengabari Putri | `Ilustrasi/15C_putri.png` | “Sekarang.” Kukirim pesan untuk Putri. / “Put, hari ini kita daftar sidang.” | pesan terkirim, langkah sendiri |

Baris lain, termasuk “Dari kios Bapak ke gerbang kampus / cuma tujuh belas langkah. / Aku menempuhnya dalam dua tahun.”, tidak berubah. Render satu versi dengan `python3 Hasil/kode/build.py A` (atau `B`/`C`). Hasilnya diberi nama `Little_Voices_Sampai_Pagi_Dulu_<versi>.mp4` beserta SRT dan laporan periksa yang sesuai. `Little_Voices_Sampai_Pagi_Dulu.mp4` tetap versi asli.
