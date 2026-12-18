# Little Voices
## Sampai Pagi Dulu

Buat dan render film pendek vertikal berbahasa Indonesia dari 15 adegan di folder ini. Gunakan sudut pandang aku. Sang pemuda ikut bahagia ketika temannya lulus, lalu mendengar pertanyaan yang selama ini ia tujukan kepada dirinya sendiri. Ingatan tentang adiknya, Putri, membuatnya berani meminta bantuan.

## Mulai di sini

1. Baca Little_Voices_Naskah.txt dan Video/Timeline.json. Naskah adalah acuan kata demi kata. Urutan 01 sampai 15 sengaja melompat dalam waktu. Pertahankan urutan tersebut.
2. Video/Pratinjau.mp4 adalah contoh urutan dan tempo baca tanpa audio. Gunakan sumber gambar di Ilustrasi untuk membuat video baru. Setiap JPG di sana sudah terpisah dari teks. Berkas PNG di Sumber memuat lima ilustrasi per lembar dalam kualitas asli.
3. Video/render.py menghasilkan versi dasar dengan judul, ilustrasi dan subtitle. Jalankan dari direktori ini dengan Python 3.9 atau yang lebih baru dan FFmpeg yang mendukung libass dan libx264. Perintahnya `python3 Video/render.py`. Di Windows gunakan `py Video/render.py`. Skrip tidak memerlukan paket Python tambahan.
4. Kembangkan versi dasar dengan penyuntingan gambar, rekaman narasi bila tersedia, tata suara dan musik orisinal. Jika sudah ada campuran audio lengkap, perintah `python3 Video/render.py mix.wav` menyatukannya dengan gambar. Sesuaikan durasi adegan dan subtitle dengan rekaman sebelum render. Skrip menggunakan durasi di timeline dan akan membatasi audio sepanjang video.
5. Simpan MP4 final, SRT yang sesuai dan kode yang dapat dijalankan kembali di folder Hasil. Lakukan pemeriksaan video sebelum menyerahkan hasil.

## Arah penyutradaraan

Gunakan potongan langsung antarmomen. Bangun suasana malam di kios dengan bunyi hujan, lampu mesin dan kertas. Sisakan jeda setelah pertanyaan pertama. Saat air jatuh ke ember, sambungkan bunyinya ke bola yang masuk selokan. Biarkan cahaya hangat sore mengantar kilas balik. Kembali ke malam saat tokoh memahami arti kata “Kita.” Biarkan kata itu muncul sendirian.

Pertahankan humor kecil saat Dimas melihat ember di kursi. Dekatkan perhatian ke kertas hangat pada adegan 14. Tahan gambar terakhir sampai baris “Aku menempuhnya dalam dua tahun.” selesai dibaca. Biarkan penutup itu berdiri sendiri.

## Suara dan teks

Video/Narasi.txt berisi isi cerita tanpa judul dan penanda waktu. Pakai suara pemuda yang intim dan tenang. Suara batin terdengar seperti orang yang sama. Beri Putri nada spontan dan Dimas nada akrab. Bunyi “Plung.” dapat diwujudkan sebagai efek suara. Materi awal tidak memuat rekaman suara, musik atau efek suara. Utamakan audio orisinal yang tersedia atau dapat dibuat secara lokal.

Video/Little_Voices_ID.srt berisi 88 potongan teks. Waktu pada judul seperti 23.17 adalah jam di dunia cerita. Waktu putar video ada di SRT dan Timeline.json. Atribut akhir_frame menunjukkan bingkai pertama sesudah adegan berakhir.

## Gambar dan keluaran

Gunakan format 1080 × 1920, 24 fps, H.264, audio AAC bila ada. Durasi acuan 2 menit 59 detik. Gunakan warna dan tipografi dari Carousel serta PDF sebagai rujukan. Folder Font sudah memuat jenis huruf dan lisensinya. Gambar sumber berbentuk panorama. Jaga proporsi dan posisi wajah, gunakan ruang di atas dan bawah ilustrasi untuk teks. Jangan menimpa halaman carousel dengan subtitle kedua.

Periksa 15 adegan, keterbacaan teks, kecocokan suara, dan transisi antara malam, masa kecil dan pagi. Pastikan akhir video tidak terpotong.
