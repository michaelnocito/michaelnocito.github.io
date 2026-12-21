# Working notes for Claude

## No prices, and no "free" claims (Michael, 2026-11-30; updated 2026-12-20)

Never show a price, cost, "$0 minimum", "pay what you want", "paid
version", Buy Me a Coffee or any other money wording for Michael's own
products. Since 2026-12-20, also never call his books, guides, kits, apps
or pages free (Michael: "remove all free language just to be safe"; the
Gumroad books are being redone to sell). Price wording was removed on
2026-11-20 and came back through old copy on rebuilt pages, so:

- Gumroad book links say "Get the book on Gumroad" with no amount.
- The tip line says "Help keep the lights on: tip the author on Gumroad if it helped."
- App footers say "Names and data are fictional. © 2026 Michael Nocito".
- Facts about other companies' products stay (Tableau Public is free, an
  exam's free retake), and so do words that aren't about price
  (free-text, Free Lab, free datasets).
- When you copy or rebuild a page, check its footer and book pointer for
  old price text before you commit.
- Run `node tools/check-no-prices.js` before every commit. CI runs it too
  (`.github/workflows/no-prices.yml`) and fails on any price.
- Money inside lesson content (revenue, unit_price, exam fees) is fine.
