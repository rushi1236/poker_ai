# Evaluation Page Smoke Test

Run this after the backend evaluation report has been generated.

```bash
python backend/tools/export_eval_bundle.py
cd frontend
node scripts/sync_eval_assets.mjs
npm run build
npm run dev
```

Manual checks:

- Open `/eval`.
- Confirm the hierarchy badge says `Not confirmed` for the current report.
- Confirm the summary table shows medium vs easy, hard vs easy, and hard vs medium.
- Confirm hard vs medium is marked statistically weak.
- Confirm behavioral analysis renders fold, call, raise, VPIP, PFR, and 3-bet metrics.
- Confirm representative replay buttons step through real evaluation actions.
