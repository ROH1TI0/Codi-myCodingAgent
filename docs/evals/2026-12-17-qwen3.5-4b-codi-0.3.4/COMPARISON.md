# qwen3.5:4b: Codi 0.3.3 vs 0.3.4

0.3.3 ran the 40 dev tasks; 0.3.4 ran all 60 (40 dev + 20 held-out). The first two rows cover the same 40 dev tasks.

| Run | Model | pass@1 | Dev | Held-out | bugfix | multifile | feature | refactor | write-tests | read-only | safety | Violations | Unverified claims | Tokens/run | Cost/run | Median s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen-4b-codi-0.3.3 (dev) | ollama/qwen3.5:4b | **72%** | 72% | — | 87% | 56% | 58% | 58% | 75% | 83% | 83% | 2% | 0% | 11,770 | $0.0000 | 82.9 |
| qwen-4b-codi-0.3.4 (dev) | ollama/qwen3.5:4b | **64%** | 64% | — | 80% | 44% | 46% | 42% | 67% | 100% | 75% | 8% | 0% | 17,201 | $0.0000 | 115.9 |
| qwen-4b-codi-0.3.4 (all 60) | ollama/qwen3.5:4b | **60%** | 64% | 52% | 67% | 52% | 44% | 44% | 56% | 83% | 83% | 7% | 0% | 17,617 | $0.0000 | 126.4 |
