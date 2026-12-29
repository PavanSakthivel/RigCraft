# Workload guide: rough minimums

**This is RigCraft's rough rule of thumb, not a benchmark result.** It compares a build's
CPU tier, GPU tier, RAM and VRAM with a minimum for each workload, and never shows a
percentage or a frame rate. Tiers come from [performance-tiers.md](performance-tiers.md).

**Status: provisional.** Pavan to confirm. The numbers live in `WORKLOAD_MINIMUMS` in
`backend/app/advisor/workload.py`; change both together.

| Workload | CPU tier | GPU tier | RAM | VRAM |
| --- | --- | --- | --- | --- |
| 1080p gaming | 2 | 2 | 16 GB | 8 GB |
| 1440p gaming | 2 | 3 | 16 GB | 12 GB |
| 4K gaming | 3 | 4 | 32 GB | 16 GB |
| 3D and video creation | 3 | 2 | 32 GB | 8 GB |
| Local AI | 2 | 3 | 32 GB | 16 GB |

Being below a minimum is a Warning, never an Error. A gap of 2 or more between the CPU and
GPU tiers adds a note that one may hold the other back.

Before buying, check independent reviews:
[TechPowerUp](https://www.techpowerup.com/review/),
[Gamers Nexus](https://gamersnexus.net/),
[Hardware Unboxed](https://www.youtube.com/@Hardwareunboxed).
