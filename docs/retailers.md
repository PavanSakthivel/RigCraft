# Retailer access decisions

Checked on 2026-12-19. This records whether RigCraft may fetch prices automatically from each
retailer, based on its robots.txt and its terms. It is not legal advice. Re-check before Phase 2
(when the collector is written) and again before public launch.

**Rule:** a retailer is fetched automatically only if its robots.txt allows product pages, its
terms don't forbid bots or reuse, and (ideally) it has said yes by email. Everyone else gets a
plain link to the product page, and prices can still be logged by hand as `manual_snapshot`.

| Retailer | robots.txt (product pages, `User-agent: *`) | Terms on bots / reuse | Decision |
| --- | --- | --- | --- |
| [MDComputers](https://mdcomputers.in) | Allowed. Blocks account, checkout, tag, search-AJAX and build-your-PC endpoints | [Terms & conditions](https://mdcomputers.in/terms-conditions) have no clause on bots or reuse. A separate "Terms of Use" page is linked but its text couldn't be read | Candidate: read the Terms of Use in a browser and email to ask before automating |
| [PrimeABGB](https://www.primeabgb.com) | Allowed. Blocks only admin, add-to-cart and WooCommerce internals | Terms page not found from here. Its [privacy policy](https://www.primeabgb.com/privacy-policy/) refers to "terms of use" | Pending: find the terms page (site footer) first |
| [Vedant Computers](https://www.vedantcomputers.com) | Allowed. Blocks sort, filter, limit and empty-page URL parameters | [Terms](https://www.vedantcomputers.com/terms-and-conditions) have no bot clause, but say no part of the site may be reproduced without written consent | Ask permission first; links only until they agree |
| [EliteHubs](https://elitehubs.com) | Allowed (Shopify store). Blocks cart, checkout, account, sort and filter URLs | [Terms of service](https://elitehubs.com/policies/terms-of-service) have no clause on bots or reuse | Candidate: email to ask before automating |
| [Amazon.in](https://www.amazon.in) | Couldn't be read from here (the fetch was refused) | Amazon's Conditions of Use ban data mining, robots and similar extraction tools. The amazon.in page itself couldn't be opened here, so confirm it in a browser | **Links only.** Official access would be Amazon's affiliate program, later |
| [Flipkart](https://www.flipkart.com) | Blocks search pages and many filter/seller/review URLs for all bots | [Terms](https://www.flipkart.com/pages/terms) forbid "page-scrape", "robot" and "spider" tools, and limit product information to personal, non-commercial use | **Links only** |

Notes:

- EliteHubs' robots.txt contains comments addressed to AI agents. They are not robots.txt
  rules and were ignored.
- Silence in the terms is not permission. Emailing first turns "probably fine" into a clear yes,
  and some shops are happy to be listed because it sends them buyers.

## Rules for the automated collector (Phase 2)

- Fetch only product pages for parts in the catalog, never search, cart or account pages.
- Re-read robots.txt at the start of every run, and skip any URL it disallows.
- Identify the bot with a User-Agent that names RigCraft and links to the project.
- Be slow: one request every few seconds at most, and each product once or twice a day.
- Store only the price, stock status, product URL and timestamp, never descriptions or images.
- If a retailer asks us to stop, stop that day and switch them to links only.

## Next steps

- [ ] Read MDComputers' Terms of Use and find PrimeABGB's terms in a browser; update the table
- [ ] Email MDComputers and EliteHubs asking permission for low-rate price checks
- [ ] Confirm the amazon.in Conditions of Use wording in a browser
