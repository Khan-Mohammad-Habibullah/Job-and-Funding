# Open funding and job calls

Live page: https://khan-mohammad-habibullah.github.io/Job-and-Funding/

Four tabs:

- Assistant professor calls in Europe (`#jobs`)
- Research funding calls Sweden EU (`#funding`)
- Assistant professor calls worldwide (`#jobs-world`)
- Research funding calls worldwide, open from Sweden (`#funding-world`)

## Daily update

`.github/workflows/daily.yml` runs `scripts/collect.py` every day and saves the results to `data/auto.json`. It is scheduled for 04:17 UTC, but GitHub often starts it hours later. To run it at once: Actions → "Daily update of open calls" → Run workflow.

Automatic sources: EURAXESS, jobs.ac.uk, Varbi vacancy feeds of 12 Swedish universities, Jobbnorge, EconJobMarket, Science Careers, Chronicle of Higher Education, EU Funding & Tenders Portal, Vinnova, Forte, the Swedish Research Council, Formas, NordForsk, Nordic Innovation, STINT, SSF, the Knut and Alice Wallenberg Foundation and Grants.gov. The collector follows each site's robots.txt.

Not collected automatically: most private foundations, universities with other vacancy systems, and sites that refuse automated reading (for example Nature Careers, Times Higher Education feeds, AcademicPositions, AcademicTransfer).

Automatic rows are not checked by hand, and hand-added rows (last reviewed 25 December 2026) are not updated automatically. Confirm every deadline at the source.
