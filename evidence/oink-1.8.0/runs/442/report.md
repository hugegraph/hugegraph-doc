# OINK upgrade report

- Release: `v1.6.0` → `v1.8.0`
- Status: **ci-evidence-only** (ci-evidence-only)
- Baseline source: `309011eab90ae2ab259e525a5030e8c8ecaaa8b8`
- ASF Staging and Production are separate release gates.

## Measured latest artifact

| Metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| Build seconds | 15.952 | 15.037 | -0.915 |
| css | 761804 | 848731 | 86927 |
| js | 10620847 | 10910671 | 289824 |
| search | 3294910 | 3294734 | -176 |

Same runner; isolated Hugo caches. Toolchain versions recorded separately. One build sample per revision; not a benchmark claim.

See `review.json` for commands, logs, review impacts, recovery and resume instructions;
`before/` and `after/` for paired latest captures, `after-site/` for full aggregate captures,
and `before-browser/` and `after-browser/` for search samples.
