# TH5 FFT-augmented tree evaluation

Danh-authored AI-assisted reference for Nhat. Both scikit-learn classifiers
use depth 3, seed 339, and the same 18,144 train and 7,776 test rows per split.
Temporal test begins April 13 UTC. The grouped-random test keeps each original
three-window burst intact with zero overlap. The only added inputs are X-axis
20–30 and 45–55 Hz band powers in g². The archived baseline C source was
reproduced byte for byte.

| Split | Always normal | RMS and peak | RMS, peak and bands |
| --- | ---: | ---: | ---: |
| Temporal | 0.2820 | 0.3557 | 0.7591 |
| Grouped random | 0.2921 | 0.5331 | 0.7986 |

All values in the table are macro F1. Temporal class F1 is 0.8360 normal,
0.4623 imbalance, and 0.9791 loose mount for the FFT tree. The FFT model
correctly identified 1,080 of 1,080 temporal loose windows. It also
classified 1,439 of 5,700 temporal normal windows as imbalance, plus six
as loose. Grouped-random imbalance recall is only 238 of 780. The data
describe one simulated pump scenario. Physical generalization is unmeasured.

[evaluation.json](evaluation.json) contains the confusion matrices, per-class
F1, supports, hashes, and host parity counts. All 7,794 vectors agreed on each
split in host C, including probes on both sides of each learned threshold.
Private ESP32 QEMU matched all 7,794 temporal holdout and threshold vectors.
Wokwi ESP32 matched all 6,018 independent and threshold vectors.
[QEMU parity summary](qemu-parity.json) and [Wokwi parity summary](wokwi-parity.json).
