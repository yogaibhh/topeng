# Mesin deteksi di dataset v0.1 (600 dokumen)

Hasil otomatis dari `bench/kalimat_sulit/run.py`. Data: `bench/data/v0.1/dokumen.jsonl` (600 dokumen sintetis, belum dicek manusia).
Tertangkap = semua huruf/angka entitas tertutup deteksi (label apa pun).

## Ringkasan

| Mesin | Dok. bocor | Recall total | Salah deteksi (span) | Kalimat bersih tersentuh | ms/kalimat |
| --- | --- | --- | --- | --- | --- |
| kawalLM 0.4.0 | 526/526 | 868/2005 (43%) | 26 | 4/74 | 0.1 |
| IndoPII Mini (aturan saja) | 501/526 | 921/2005 (46%) | 27 | 4/74 | 0.2 |
| IndoPII Mini (aturan+model) | 151/526 | 1838/2005 (92%) | 41 | 4/74 | 5.9 |
| Redakta PDP 278M (ONNX int8) | 242/526 | 1697/2005 (85%) | 126 | 12/74 | 23.4 |
| Presidio bawaan (en) | 425/526 | 1299/2005 (65%) | 2911 | 74/74 | 19.3 |
| topeng: kawalLM + IndoPII Mini | 147/526 | 1843/2005 (92%) | 11 | 0/74 | 5.5 |
| topeng: kawalLM + IndoPII Mini + rapikan kapital | 139/526 | 1851/2005 (92%) | 10 | 0/74 | 5.8 |
| topeng: kawalLM + IndoPII Mini + Redakta | 21/526 | 1984/2005 (99%) | 26 | 2/74 | 32.6 |

## Recall per jenis

| Mesin | ALAMAT | HP | JKN | NAMA | NIK | NIP | NPWP | PLAT |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| kawalLM 0.4.0 | 0/238 | 278/280 | 101/101 | 0/829 | 205/226 | 141/141 | 82/94 | 61/96 |
| IndoPII Mini (aturan saja) | 0/238 | 241/280 | 95/101 | 83/829 | 192/226 | 129/141 | 87/94 | 94/96 |
| IndoPII Mini (aturan+model) | 232/238 | 280/280 | 100/101 | 677/829 | 223/226 | 139/141 | 91/94 | 96/96 |
| Redakta PDP 278M (ONNX int8) | 138/238 | 264/280 | 51/101 | 794/829 | 225/226 | 136/141 | 89/94 | 0/96 |
| Presidio bawaan (en) | 0/238 | 277/280 | 79/101 | 609/829 | 199/226 | 47/141 | 73/94 | 15/96 |
| topeng: kawalLM + IndoPII Mini | 232/238 | 280/280 | 101/101 | 677/829 | 224/226 | 141/141 | 92/94 | 96/96 |
| topeng: kawalLM + IndoPII Mini + rapikan kapital | 232/238 | 280/280 | 101/101 | 685/829 | 224/226 | 141/141 | 92/94 | 96/96 |
| topeng: kawalLM + IndoPII Mini + Redakta | 235/238 | 280/280 | 101/101 | 813/829 | 226/226 | 141/141 | 92/94 | 96/96 |

