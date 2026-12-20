# Mesin deteksi di IndoPII-Bench

Hasil otomatis dari `bench/kalimat_sulit/run.py`. Data: `C:/Users/ASUS/orca/data/indopii-bench/test_topeng.jsonl` (480 dokumen sintetis, belum dicek manusia).
Tertangkap = semua huruf/angka entitas tertutup deteksi (label apa pun).

## Ringkasan

| Mesin | Dok. bocor | Recall total | Salah deteksi (span) | Kalimat bersih tersentuh | ms/kalimat |
| --- | --- | --- | --- | --- | --- |
| kawalLM 0.4.0 | 380/390 | 448/1781 (25%) | 232 | 10/90 | 0.2 |
| IndoPII Mini (aturan saja) | 340/390 | 740/1781 (42%) | 479 | 6/90 | 0.4 |
| IndoPII Mini (aturan+model) | 87/390 | 1653/1781 (93%) | 861 | 22/90 | 12.2 |
| Redakta PDP 278M (ONNX int8) | 135/390 | 1560/1781 (88%) | 734 | 26/90 | 43.9 |
| Presidio bawaan (en) | 302/390 | 1044/1781 (59%) | 4101 | 89/90 | 53.3 |
| topeng: kawalLM + IndoPII Mini | 87/390 | 1655/1781 (93%) | 126 | 12/90 | 12.6 |
| topeng: kawalLM + IndoPII Mini + rapikan kapital | 87/390 | 1655/1781 (93%) | 127 | 12/90 | 12.8 |

## Recall per jenis

| Mesin | ALAMAT | HP | JKN | NAMA | NIK | NIP | NPWP | PLAT |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| kawalLM 0.4.0 | 0/247 | 247/250 | 22/24 | 0/1038 | 111/142 | 21/21 | 6/18 | 41/41 |
| IndoPII Mini (aturan saja) | 121/247 | 241/250 | 18/24 | 173/1038 | 110/142 | 21/21 | 15/18 | 41/41 |
| IndoPII Mini (aturan+model) | 226/247 | 250/250 | 21/24 | 936/1038 | 141/142 | 21/21 | 17/18 | 41/41 |
| Redakta PDP 278M (ONNX int8) | 162/247 | 246/250 | 16/24 | 953/1038 | 142/142 | 20/21 | 18/18 | 3/41 |
| Presidio bawaan (en) | 18/247 | 240/250 | 22/24 | 638/1038 | 112/142 | 6/21 | 7/18 | 1/41 |
| topeng: kawalLM + IndoPII Mini | 226/247 | 250/250 | 24/24 | 935/1038 | 141/142 | 21/21 | 17/18 | 41/41 |
| topeng: kawalLM + IndoPII Mini + rapikan kapital | 227/247 | 250/250 | 24/24 | 934/1038 | 141/142 | 21/21 | 17/18 | 41/41 |

## Catatan interpretasi

- **Sumber & lisensi:** [AIbnuHibban/indopii-bench](https://huggingface.co/datasets/AIbnuHibban/indopii-bench) split `default/test` (480 dokumen, 2.591 span, lisensi **CC BY-SA 4.0**), diunduh dan dikonversi di luar repo lewat `bench/konversi/indopii_bench.py`.
- **Bias pembuat:** **IndoPII Mini dievaluasi pada benchmark yang dibuat oleh pembuat modelnya sendiri (AIbnuHibban)** dengan pedoman anotasi yang sama. Angka IndoPII Mini (dan gabungan yang memakainya) berpotensi lebih tinggi dibanding teks lapangan di luar pedoman mereka.
- **Pengaruh `entitas_lain` pada kolom "Salah deteksi" dan "Kalimat bersih":** 810 dari 2.591 span IndoPII-Bench berlabel di luar 8 `EntityType` Topeng (`EMAIL`, `BIRTH_DATE`, `BIRTH_PLACE`, `GENDER`, `RELIGION`, `MARITAL_STATUS`, `BANK_ACCOUNT`, `CARD_NUMBER`, `KK`, `PASSPORT`, `SIM`, `IP_ADDRESS`, `USERNAME`) dan disimpan di `entitas_lain`. Karena `bench/kalimat_sulit/run.py` hanya membaca kolom `entitas`, deteksi benar IndoPII Mini dan Redakta terhadap `entitas_lain` ikut terhitung sebagai salah deteksi (861 dan 734), sementara `topeng: kawalLM + IndoPII Mini` menyaring keluaran ke 8 tipe `EntityType` (126 salah deteksi). Selain itu, 4 dari 90 dokumen ber-`entitas=[]` sebenarnya memuat `entitas_lain` (IndoPII-Bench mencatat 86 dokumen benar-benar tanpa data pribadi).
- **Efek `rapikan_kapital`:** Pada IndoPII-Bench, `topeng + rapikan kapital` tidak menurunkan dokumen bocor (tetap 87/390, recall 93%). Ini mengonfirmasi temuan minggu 1 bahwa perbaikan −38% di dataset v0 sebelumnya terutama berasal dari pengacau kapitalisasi acak per huruf buatan generator v0.


