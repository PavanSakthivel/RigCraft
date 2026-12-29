# How performance tiers are assigned

`performance_tier` (1 to 5) on CPUs and GPUs feeds the workload tier-balance guide in
Phase 1b. It is a rough class, never a benchmark result, so it comes only from the maker's
own product class, which anyone can check against the model name.

**Status: accepted by Pavan on 2026-12-29** for the workload guide; it may be revised later.

| Tier | CPU (maker's segment) | GPU (class within its generation) |
| --- | --- | --- |
| 1 | Core i3, Ryzen 3 | xx50 |
| 2 | Core i5, Ryzen 5 | xx60, xx60 Ti, Radeon x600 |
| 3 | Core i7, Ryzen 7 | xx70, xx70 Ti, Radeon x700 |
| 4 | Core i9, Ryzen 9 | xx80, Radeon x800 / x900 |
| 5 | (unused for now) | xx90 |

Known limits: it ignores generation (a Core i5-14400F and a Core i5-12400 get the same
tier) and it puts a 16 GB xx60 Ti with its 8 GB xx60. Benchmarks from TechPowerUp,
Gamers Nexus or Hardware Unboxed should decide where a rubric this coarse is wrong, and
any such override is noted in the part's file.
