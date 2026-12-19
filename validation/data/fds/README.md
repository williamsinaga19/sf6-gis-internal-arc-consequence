# Keluaran FDS untuk V11

Berkas mentah dari dua run FDS (gas pasif SF6, satu mesh 50 x 45 x 20 sel, 3600 s) yang dibuat oleh `validation/fds/make_fds_input.py`. Input yang dijalankan ada di `validation/fds/inputs/` (`sf6_room_low.fds`, `sf6_room_high.fds`).

| Berkas | Isi |
|---|---|
| `sf6_room_low_devc.csv`, `sf6_room_high_devc.csv` | keluaran `DEVC`: fraksi volume SF6 rata-rata per lapisan (L01-L20), seluruh ruangan (ALL), titik orang 1,6 m (PERSON), titik dekat GIS (NEAR); tiap 5 s |
| `sf6_room_low_mass.csv`, `sf6_room_high_mass.csv` | massa gas di domain (kg) menurut spesies, keluaran `MASS_FILE` |

Dijalankan dengan FDS 6.11.1 (FDS-6.11.1-0-gff928db-release, Windows, Intel MPI, 1 proses MPI) pada 19 Desember 2026.
Input ditulis dan diperiksa terhadap tabel parameter FDS 6.9.1 (`validation/fds/fds691_parameters.json`); FDS 6.11.1 membacanya tanpa kesalahan.
Satu-satunya peringatan di log adalah dari ramp internal FDS (`RSRVD PRESSURE PROFILE`), bukan dari input ini.

Dua posisi exhaust dipilih sebagai dua kasus ekstrem. Keduanya bukan data ruangan tertentu. Berkas ini bukan pengukuran.
Tiap run hanya dijalankan satu kali, jadi tidak ada ukuran ketidakpastian numerik (grid, langkah waktu) untuk hasil FDS.
