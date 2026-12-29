# Help me choose: how the recommender picks a build

`POST /recommend` (code: `backend/app/advisor/recommend.py`). It picks parts from the
catalog only, gives the same answer every time for the same answers, and never shows
prices, percentages or frame rates. **These are RigCraft's own rules: Pavan to confirm.**

## Questions

| Question | Answers |
| --- | --- |
| What the PC is for | everyday/office, 1080p, 1440p or 4K gaming, 3D and video creation, local AI |
| Performance | entry, mid-range, high-end (not money: there are no prices yet) |
| CPU brand | any, AMD, Intel |
| Graphics brand | any, NVIDIA, AMD Radeon, Intel Arc (the chip maker, not the card brand) |
| Case size | any, mid tower (takes ATX), compact (Micro-ATX at most), small (Mini-ITX only) |
| CPU cooling | any, the stock cooler from the CPU box, air, liquid (AIO) |
| Storage | at least 500 GB, 1 TB or 2 TB |

## Targets

- Tiers follow [performance-tiers.md](performance-tiers.md). Each level aims for a CPU and
  GPU tier: entry 1/1, mid 2/3, high 3/4. They are never set below the use case's rough
  minimum in [workload-guide.md](workload-guide.md); when that raises them, the result says so.
- Everyday/office use: CPU tier 1, GPU tier 1, 16 GB RAM (rough guide, like the workloads).
- RAM: the use case's rough minimum, and at least 32 GB for high-end.

## How parts are chosen

1. In this order: CPU, case, motherboard, cooler, graphics card, RAM, power supply, storage.
2. Each candidate is checked against the parts already chosen with the real compatibility
   checks. An **Error rules it out**. Among the rest, the one that adds the **fewest Warnings
   and Unknowns** wins; ties go to the best match below. If a later step has nothing that
   works, it steps back and tries the next choice.
3. Best match, per category:
   - CPU and graphics card: at or above the target tier first, then the closest; then lower
     rated power (CPU TDP, GPU board power); graphics cards meeting the VRAM guide first.
   - CPU, within a tier: mid and high builds try CPUs that take DDR5 first (AMD's AM5
     chips; every Intel CPU in the catalog takes DDR5); entry builds try DDR4-only AMD
     chips (AM4) first, which cost less to build on. Intel 12th-14th gen picks are
     unaffected, since they take both. Without this, a high-end AMD build picked the Ryzen 7
     5700X over the AM5 Ryzen 7 chips, because they share a tier and a 65 W TDP. **To confirm.**
   - Case: the most graphics-card room first.
   - Motherboard: the board size the case is made for first, then more M.2 slots.
   - Cooler: with no preference, air coolers first (their height is published and checked),
     then the stock cooler, then liquid. High-end tries the biggest radiator first; other
     levels the smallest, which fits more cases. Radiator on top first, then front.
   - RAM: the smallest kit that meets the guide, faster first.
   - Power supply: smallest wattage first; one with a native 12V-2x6 cable first when the
     graphics card uses that connector.
   - Storage: the smallest NVMe drive that meets the size asked for.
4. If no build meets every answer, answers are set aside one at a time, in this order:
   cooling, case size, graphics brand, CPU brand. The result names each one that wasn't met
   and what was picked instead.

## Stock coolers

The stock option exists only when the CPU maker's own page says a cooler is in the box. Its
height is checked against the case only when the maker publishes it (Intel publishes up to
47 mm for the Laminar RM1); otherwise the height check is Unknown with a plain reason, e.g.
"AMD doesn't publish the height of the AMD Wraith Prism". It is never a Pass by default.
