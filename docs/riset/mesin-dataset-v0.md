# Mesin deteksi di dataset v0 (600 dokumen)

Hasil otomatis dari `bench/kalimat_sulit/run.py`. Data: `bench/data/v0/dokumen.jsonl` (600 dokumen sintetis, belum dicek manusia).
Tertangkap = semua huruf/angka entitas tertutup deteksi (label apa pun).

## Ringkasan

| Mesin | Dok. bocor | Recall total | Salah deteksi (span) | Kalimat bersih tersentuh | ms/kalimat |
| --- | --- | --- | --- | --- | --- |
| kawalLM 0.4.0 | 541/541 | 908/1941 (47%) | 15 | 3/59 | 0.1 |
| IndoPII Mini (aturan saja) | 499/541 | 938/1941 (48%) | 15 | 3/59 | 0.2 |
| IndoPII Mini (aturan+model) | 62/541 | 1878/1941 (97%) | 26 | 3/59 | 5.8 |
| Redakta PDP 278M (ONNX int8) | 242/541 | 1625/1941 (84%) | 102 | 5/59 | 24.5 |
| Presidio bawaan (en) | 434/541 | 1227/1941 (63%) | 3085 | 59/59 | 19.9 |
| topeng: kawalLM + IndoPII Mini | 53/541 | 1887/1941 (97%) | 9 | 0/59 | 5.6 |
| topeng: kawalLM + IndoPII Mini + rapikan kapital | 33/541 | 1908/1941 (98%) | 9 | 0/59 | 6.0 |
| topeng: kawalLM + IndoPII Mini + Redakta | 19/541 | 1922/1941 (99%) | 16 | 0/59 | 33.6 |

## Recall per jenis

| Mesin | ALAMAT | HP | JKN | NAMA | NIK | NIP | NPWP | PLAT |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| kawalLM 0.4.0 | 0/269 | 245/245 | 97/97 | 0/755 | 225/225 | 157/157 | 94/101 | 90/92 |
| IndoPII Mini (aturan saja) | 0/269 | 222/245 | 89/97 | 86/755 | 209/225 | 148/157 | 92/101 | 92/92 |
| IndoPII Mini (aturan+model) | 269/269 | 244/245 | 97/97 | 701/755 | 223/225 | 152/157 | 100/101 | 92/92 |
| Redakta PDP 278M (ONNX int8) | 165/269 | 234/245 | 49/97 | 709/755 | 223/225 | 153/157 | 92/101 | 0/92 |
| Presidio bawaan (en) | 0/269 | 241/245 | 74/97 | 568/755 | 195/225 | 71/157 | 76/101 | 2/92 |
| topeng: kawalLM + IndoPII Mini | 269/269 | 245/245 | 97/97 | 701/755 | 225/225 | 157/157 | 101/101 | 92/92 |
| topeng: kawalLM + IndoPII Mini + rapikan kapital | 269/269 | 245/245 | 97/97 | 722/755 | 225/225 | 157/157 | 101/101 | 92/92 |
| topeng: kawalLM + IndoPII Mini + Redakta | 269/269 | 245/245 | 97/97 | 736/755 | 225/225 | 157/157 | 101/101 | 92/92 |

