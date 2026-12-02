# Public accessibility — 2 December 2026

Lighthouse 12.8.2 initially scored the login screen 98/100 for accessibility and identified a shared footer h3 following the main h1 without an intervening h2. Footer section headings now use h2; their existing type, sizing, spacing and responsive rules are retained.

After a successful production rebuild, actual Lighthouse accessibility runs scored 100/100 on `/login`, `/signup`, `/join` (guest/no invitation) and `/`. No audit returned a failing score. Sanitized results are in `2026-12-02-public-accessibility.json`; raw local reports remain outside Git. This is automated evidence for four public states, not a blanket accessibility, deployment or manual assistive-technology pass. No runtime dependency was added.

Changed UI files: `apps/web/components/PublicShell.tsx` and its two footer-heading selectors in `apps/web/app/globals.css`. All other UI remains unchanged in this batch.
