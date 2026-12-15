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

## Sources and revisions

[Coin Metrics Community Data](https://github.com/coinmetrics/data) supplies the BTC, ETH and LTC daily archives. Compressed CSV files carry Git blob checksums. Later JSON responses retain SHA-256 hashes, URLs and acquisition times with seven days of revision overlap. The latest validated vintage wins by date. To reproduce older vintages use the corresponding Git commit. Provider data remains subject to its original terms. No wrappers or layer totals are added. ETH residual is issuance less supply change, a burn proxy sensitive to supply accounting. Aggregate windows use opening and closing stock and total issuance. This cannot separate blob fees, penalties and execution burn.

The SEC source mapping links to individual Coinbase reports. The input CSV contains transcribed fair values in USD thousands and cash in USD billions. Comparative year ends come from the following September report. Investment holdings, liability fair value and cash outside fair value accounting represent distinct roles. The same units could circulate between books. Do not add the books or infer productive end use. SEC access failures keep the last reviewed data. The automated filing parser is provisional and requires matching units and headings.

The Lido sample records one Submitted event in wei. Without evidence about the pre-deposit economic role it remains unclassified. No aggregate activity inference is valid. The YCharts cross-check records rounded ETH transaction counts only. Historical series and all bounds are exported in JSON. Missing coverage counts denote no observations.

Method 1.2.0 uses fixed original weights and no completion thresholds. Theoretical prediction and destination are distinct. A fall in Bitcoin share can coexist with growth of another independent economy. A rise in native demand without monetary feedback can indicate failed transmission. These diagnostics cannot establish causality.

### Channel update 1.2.1

Daily refresh also runs evidence.py. Rebuild from data/evidence using the same publish command. Each compressed vintage stores changed source observations, request hashes or Ethereum log hashes, retrieval times and source links. Issuer workbooks are bulk-only downloads. Only changes are retained. Funding history expands backwards in 90-day batches. The daily input cache uses seven days of overlap. Run scripts/check_sources.py only for independent diagnostics.

* IBIT, ETHA and IAU net assets use reported shares outstanding times USD NAV. The bank comparison converts FRED DPSACBW027SBOG from billions to dollars. Exact Wednesday alignment excludes unmatched dates. One issuer compared to all US commercial bank deposits is a scale test with mismatched ownership and uses. Gold is separate.
* Estimated daily primary issuance equals share-count change times current NAV. Sum positive and absolute negative observations separately over 365 days. Days without a record remain missing. Long gaps and large discontinuities suppress affected windows. These estimates can miss intraday offsets or corporate actions. Neither in-kind issuance nor exchange transfers identify productive endpoints.
* Bitfinex funding stats field 8 is used principal. Sample the last UTC hour and convert with same-day Coin Metrics prices. No collateral or unused commitments added. Match denominations to trust shares on reporting dates. Venue activity cannot establish independent settlement.
* Compound v2 positions use ETH and USDC underlying units at daily USD prices. Match mint or redeem method, sender, contract and amounts against logs. Exclude multiple position changes per transaction. An unmatched leg stays unknown. Direct liquid wallet activity is a proxy, never proof of savings intent. Values in the same currency can share execution and settlement while differing in monetary classification.
* The migration bar shows bounds on its 30 points. Approved inputs alone contribute to the 100-point index. Stripes are unresolved weights. config/metrics.json records channel formulas. No reported proxy is approved as milestone completion.
