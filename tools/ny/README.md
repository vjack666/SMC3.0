# New York historical recovery

`run_daily.py` supports only an explicit, immutable, local recovery of the
08:00-08:15 `America/New_York` M15 snapshot. It has no publication,
scheduler, task, server, or `latest.json` path.

```text
<python> tools\ny\run_daily.py --repo <repo> --historical-recovery --no-publish --date YYYY-MM-DD --offset <seconds>
```

The mode is accepted only on the same UTC date as generation. It requires a
guarded DEMO account, a live `max_last_tick_time` clock matching the explicit
offset, the complete 33-symbol catalog, and the exact opening M15 proof for
every available symbol. Canonical symbols remain report labels; verified MT5
broker symbols are used only for market reads.

`UKOUSD` and `USOUSD` are intentionally unavailable without a verified broker
mapping. Their presence yields a non-publishable `PARTIAL` report rather than a
guessed mapping or `PASS`. Output is written once under
`reports/ict3_newyork/snapshots/<date>/local_recovery_<id>/`.
