# Official TH5 two-feature tree

Danh-authored, AI-assisted reference for Nhat to reproduce and adapt.
The data source is the simulated TH5 pump, with one-second mean-centered features.

| Split | Depth | Tree macro F1 | Always-normal macro F1 |
| --- | --- | --- | --- |
| UTC chronological, test April 13–30 | 3 | 0.3557 | 0.2820 |
| Seed 339, random whole bursts | 3 | 0.5331 | 0.2921 |

The temporal tree classified 1 of 1,080 loose windows correctly and
assigned 1,079 to imbalance. The deterministic Wokwi inputs exercise
each C output. Physical diagnosis performance remains unknown.

Host C and private Espressif QEMU each matched 7,776 held-out rows and 21
threshold probes. Wokwi ESP32 matched an independent grid and 21 threshold
probes, 12,188 total. The model export hash is the same across both ESP32
runs. Official rows and parity inputs stay in ignored storage.
