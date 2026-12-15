# Economic Convergence Index by TwoWolves

A self-updating research dashboard tracking five economic transitions with public data, reproducible historical measurements, and transparent coverage gaps.

[Dashboard](https://dsap4004.github.io/economic-convergence-index/) · [Daily workflow](../../actions/workflows/refresh.yml)

In Chrome on Android open the dashboard, choose ⋮ → Add to Home screen → Install. Load once online before using offline. The timestamp and source health show how current the cached results are. Remove via the device’s app menu.

## Reproduce
Use Python 3.12 from the repository root. No Python packages or keys are required.
```
python3 eci.py publish
python3 -m unittest discover -s tests
python3 -m http.server 8310 --directory site --bind 127.0.0.1
```
Open http://127.0.0.1:8310/ or double click the generated ECI.html for a portable static copy. Use the annual coverage panel to export CSV or JSON. Run python3 eci.py ingest for incremental data only, backtest --start 2017-01-01 for offline recalculation or refresh for both. Run npm install --no-save puppeteer@24 then node tests/browser.cjs with the preview running to exercise responsive layouts and offline reload. Optional DOM smoke test uses jsdom.

## Operation
Use GitHub Free with a public repository, standard Ubuntu runners, Pages source GitHub Actions and default branch main. Allow Actions to commit observations. A 09:37 UTC schedule and manual dispatch run the same pipeline. See Actions for duration, source warnings and size checks. Delayed or disabled schedules can be recovered by enabling the workflow and running it manually. Errors retain prior data and stale warnings. A failed build leaves the previous deployment online. Public repositories may have schedules disabled after 60 days of inactivity. Watch the Pages 1 GB site limit and soft 100 GB/month bandwidth limit. See [Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) and [Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage).

## Measurement
The dashboard reports scoped observations, never calibrated milestones. See config/metrics.json and config/sources.json. No approved anchors exist. Every historical date therefore has 0% weighted coverage and logical bounds 0–100. No proxy goes directly into the score. Quarterly SEC stocks revalue with prices. They cannot prove flows, independent settlement or global adoption. Daily network activity is context only. Method 1.2.0 starts with the 2017–2026 Coin Metrics archive, nine Coinbase balance sheet dates and a bounded Lido deposit example. The two rounded YCharts dates are a separate cross-check. See the source links in the dashboard. Research use only.
