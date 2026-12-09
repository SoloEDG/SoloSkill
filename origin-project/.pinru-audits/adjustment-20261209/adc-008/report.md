# ADC-008 native rebuild evidence

Status: native baseline verified; all candidate P5/P6 and final prompt acceptance pending.

Host: macOS-26.5.2-arm64-arm-64bit

## Verified execution
- npm run test:all: exit 0; see full-check.log.
- Python CLI tests: both CPU and Metal, tail reference, fixed seed and invalid shape.
- C++ hand arithmetic, input sensitivity, repeated writes, tails: ASan/UBSan exit 0.
- Frontend typecheck, domain report contract and build: exit 0.
- GPU is genuine Metal on Apple M4, no CPU fallback.
- Old scalar simulator, fake register count and duplicate navigation removed.

## Latest measurements
- cpu 32×64×48: unfused 0.024125 ms; fused 0.018042 ms; fused max abs error 1.983e-06; 11 samples after 3 warmups.
- cpu 127×65×131: unfused 0.190584 ms; fused 0.139875 ms; fused max abs error 3.349e-06; 11 samples after 3 warmups.
- cpu 256×256×256: unfused 1.347792 ms; fused 1.134375 ms; fused max abs error 1.389e-05; 11 samples after 3 warmups.
- metal 32×64×48: unfused 0.029250 ms; fused 0.023625 ms; fused max abs error 1.983e-06; 11 samples after 3 warmups.
- metal 127×65×131: unfused 0.029417 ms; fused 0.023500 ms; fused max abs error 3.349e-06; 11 samples after 3 warmups.
- metal 256×256×256: unfused 0.238167 ms; fused 0.221250 ms; fused max abs error 1.389e-05; 11 samples after 3 warmups.

## Limitations
- Logical buffer capacity is calculated, RSS is measured at process scope; neither is a measured per-kernel GPU peak.
- Timings exclude compile, allocation, uploads and readback; sample ordering is not randomized.
- No browser screenshot/visual smoke run performed by this worker.
- Candidate unsupported-option probes establish absent entry points only; candidate correctness/performance and simple-strategy rejection still require specific reference implementations and real experiments.
- 15 candidate goals are not final prompts or proven difficult tasks. Root prompt and shared TXT/acceptance were not modified.
- source-manifest.json records current project sources separately from old acceptance snapshots.
