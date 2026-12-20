# Mesin deteksi di IndoPII-Bench (480 dokumen, CC BY-SA 4.0, data tidak di repo)

Hasil otomatis dari `bench/kalimat_sulit/run.py`. Data: `C:/Users/ASUS/orca/data/indopii-bench/test_topeng.jsonl` (480 dokumen sintetis, belum dicek manusia).
Tertangkap = semua huruf/angka entitas tertutup deteksi (label apa pun).

## Ringkasan

| Mesin | Dok. bocor | Recall total | Salah deteksi (span) | Kalimat bersih tersentuh | ms/kalimat |
| --- | --- | --- | --- | --- | --- |
| kawalLM 0.4.0 | 380/390 | 448/1781 (25%) | 22 | 7/86 | 0.1 |
| IndoPII Mini (aturan saja) | 340/390 | 740/1781 (42%) | 7 | 2/86 | 0.3 |
| IndoPII Mini (aturan+model) | 87/390 | 1653/1781 (93%) | 112 | 18/86 | 8.3 |
| Redakta PDP 278M (ONNX int8) | 135/390 | 1560/1781 (88%) | 282 | 22/86 | 34.2 |
| Presidio bawaan (en) | 302/390 | 1044/1781 (59%) | 3219 | 85/86 | 27.7 |
| topeng: kawalLM + IndoPII Mini | 87/390 | 1655/1781 (93%) | 88 | 12/86 | 7.9 |
| topeng: kawalLM + IndoPII Mini + rapikan kapital | 87/390 | 1655/1781 (93%) | 89 | 12/86 | 8.1 |
| topeng: kawalLM + IndoPII Mini + Redakta | 34/390 | 1735/1781 (97%) | 172 | 19/86 | 48.9 |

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
| topeng: kawalLM + IndoPII Mini + Redakta | 234/247 | 250/250 | 24/24 | 1006/1038 | 142/142 | 21/21 | 17/18 | 41/41 |

