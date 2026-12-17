# Approximate compute

One dense supervised step predicts up to 32 positions on 52 rows, with 96 positions through the backbone. With dense matrix multiplication and the usual forward + backward factor of three, the main projection cost is approximately
6 × 52 × (96 × 6 × 12 × 320² + 32 × 8192 × 320)
or 247 GFLOP. An additional stopped four-block pass on a 32-token future reply costs about
2 × 52 × 32 × 4 × 12 × 320²
or 16.4 GFLOP. A 640 to 384 to 320 predictor adds ~0.12 GFLOP. Together about 6.7% extra. Attention scores, normalizations, optimizer, EMA updates and memory traffic are omitted. Use a modestly longer ordinary run and also record actual timing. Timings reflect sharing a laptop and do not substitute for paired training evidence.
