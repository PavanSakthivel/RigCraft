# Catalog timing log

The plan's biggest risk is how long it takes to enter parts by hand (Phase 1, step 5:
time the parts, then decide whether 40-60 is realistic).

**These times are Claude's, not a person's.** Claude read the maker pages through a
fetch tool, several at once, so the per-part minutes below are the total research time
split across parts. They don't tell you how long Pavan would take with a browser.
Timing a few parts yourself is the real test.

Every value comes from the maker's page in `spec_source_url`; specs not printed there
are left out, never guessed.

| Part | Minutes | Hard to find / left out |
| --- | --- | --- |
| lian-li-lancool-216 (step 1) | not timed | GPU length with front radiator, radiator thickness limits |
| intel-core-i5-14400f | batched | nothing; Intel's page has every field |
| asus-tuf-gaming-b650-plus-wifi | batched | manual PDF link is behind a button, so the manual download page is linked |
| asus-prime-b760m-a-wifi | batched | same manual-button issue; DDR4 'D4' board shares the name |
| corsair-vengeance-ddr5-6000-c30-32gb | batched | module height not published |
| corsair-vengeance-ddr5-5600-c36-32gb | batched | module height not published; Kingston's site refused, so swapped to this kit |
| asus-dual-rtx-5060-oc-8gb | batched | ASUS gives no board power; used NVIDIA's reference figure |
| asus-dual-rtx-5060-ti-oc-16gb | batched | no board power from ASUS (NVIDIA's figure used); replaces an RX 9060 XT because AMD's site timed out |
| samsung-990-evo-plus-1tb | batched | product page omits M.2 size; read the PDF data sheet. WD and Crucial pages failed first |
| samsung-870-evo-1tb | batched | nothing |
| deepcool-ak400 | batched | RAM clearance not published |
| deepcool-ls720-se | batched | nothing |
| corsair-rm750e | batched | dimensions printed without axis labels; length inferred as 140 mm |
| corsair-cx650 | batched | first URL tried was the CX750 page |
| lian-li-a3-matx | batched | manual is on Google Drive and couldn't be opened; no front radiator mount listed; included fans not published |
