# OINK 1.8.0 upgrade evidence

ORG PR: https://github.com/hugegraph/hugegraph-doc/pull/76

This branch preserves evidence separately from the implementation branch. It is not a publication branch.

## Provenance

- Current implementation: `0c21c97cf1673551fa2d4c1df074ba2a3a15867f` (OINK 1.8.0).
- Retained paired After: `8068e91693bdc6cc68e9cb37f3d49ed2f3f2d274` (CI #440).
- Paired baseline: `309011eab90ae2ab259e525a5030e8c8ecaaa8b8` (OINK 1.6.0).
- Hugo 0.170.1 standard and Go 1.27.4; no unreleased upstream commits.
- Natural CI: https://github.com/hugegraph/hugegraph-doc/actions/runs/46267543687
- CI #440 passed all blocking checks, 111 visual states, 11 paired captures and 20 search samples per revision.
- Manual image review found an English top-help label overlapping a keycap. Commit `0c21c97` fixes inherited wrapping and adds a geometry regression.
- Latest CI #441 is pending: https://github.com/hugegraph/hugegraph-doc/actions/runs/46271712896
- The retained #440 measurements below are not relabeled as a retest of the later fixes.

## Recorded comparison: CI #440

[Provenance and checksums](runs/440/provenance.json) identify the immutable sources and the downloaded artifact.
The unmodified [capture report](runs/440/review.json), [Before browser samples](runs/440/before-browser/metrics.json)
and [After browser samples](runs/440/after-browser/metrics.json) preserve the actual results.

| Query | Cold median, Before → After (ms) | Warm median, Before → After (ms) |
| --- | ---: | ---: |
| EN title: server quickstart | 230.6 → 336.9 | 91.0 → 104.3 |
| CN title: Server 快速上手 | 220.7 → 256.3 | 98.2 → 108.9 |
| EN body: auth.token_secret | 278.8 → 321.6 | 86.8 → 100.1 |
| CN body: 重启后继续有效 | 283.5 → 221.1 | 91.8 → 104.1 |

This sample does not establish a search speedup. Warm medians increased 10.7–13.3 ms; cold results increased for three queries and decreased for one.
The native BM25 engine and its 80 ms input debounce are unchanged; this measurement also includes rendering and the next animation frame.
No cause is assigned without a profile. The final run supplies a second paired observation.

| Latest artifact metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| All CSS bytes | 761,804 | 848,712 | +11.41% |
| All JavaScript bytes | 10,620,847 | 10,910,671 | +2.73% |
| All search JSON bytes | 3,294,910 | 3,294,734 | −176 B |
| Single build observation | 17.312 s | 16.490 s | −0.822 s |

About 75.5% of the JavaScript growth comes from the emitted Mermaid asset; emitted assets are not all loaded by each page.
The real EN/CN indexes remain below the native 2 MiB split threshold. The production sample therefore uses one index per language;
the larger-index fixture separately verifies native splitting, lazy body loading, Save-Data and retry behavior.

### Representative real content

These are unchanged raw CI captures of the HugeGraph 1.8 release-notes page, aligned to the same section.
The Timeline clarifies Java version requirements and Update groups compatibility information; the extra spacing trades density for clearer scanning.
The later helper and top-help fixes do not modify this page, but these images still identify their actual source as `8068e91`.

| Before: OINK 1.6.0 | After: OINK 1.8.0, CI #440 |
| --- | --- |
| ![Before release notes](runs/440/before/cn-upgrade-release-mobile-light.png) | ![After release notes](runs/440/after/cn-upgrade-release-mobile-light.png) |

## Measurement boundaries

Paired measurements cover Latest at the two recorded commits, including the associated content and integration changes.
They do not measure all five versions or the live ASF/CDN environment, and differences cannot all be attributed to the theme library alone.

Search uses Chromium, one worker, no retries, an unthrottled local artifact server and five fresh browser contexts for each of four queries.
Cold timing includes opening the search palette, input handling and required index requests until the correct title enters the first three results
and the next animation frame. Warm timing repeats the query in the same context, reusing the in-memory engine.
These timings exclude initial page navigation, browser startup and typing. Report per-query medians, not p95 or statistical significance.
Both raw browser reports must be complete, with five samples per query. Routed Resource Timing transfer sizes may be unavailable;
a zero transfer size does not prove a cache hit. Request records cover the cold and warm pair together.

Asset totals include all emitted Latest CSS, JavaScript and search JSON, including lazy-loaded/vendor assets.
They are not first-page transfer totals and exclude images, fonts, HTML and third-party resources. Gzip values are level-9 estimates.
Build timing is one observation per revision from isolated Hugo caches, in fixed Before/After order; other system/Go caches are not reset.
It is not a statistical build-speed claim. Upstream headline measurements are not used as HugeGraph results.

## Historical cache

The independent cache exercise used source `30f93c73008a9b4896f0738585fe76f1cd181993`.
`cache/summary.json` and `cache/audit.json` record tools, immutable historical commits, commands, fingerprints and checks.
All four historical versions were built cold, restored under identical fingerprints and validated again. Tree digests match,
receipts were not rewritten, and the earlier evidence remained unchanged. Latest is always non-reusable and is separately built in CI.

Two workers, one observation per path: cold build + validation **140.947 s**; cache restore + validation **50.238 s**.
This measures the cache path, not a theme-version speedup. Raw logs and plans are retained in `cache/`.

## Dependency and failure recovery

`browser-recovery.log` records two independent invocations. The second intentionally changed the installed npm version
and emptied the task-only managed browser cache. The updater restored locked Playwright 1.62.1 and downloaded Firefox/WebKit again.
Local browser launch was blocked by the environment; installation recovery is not an interaction result. CI supplies browser validation.

`validation/source-drift-before-fix.log` shows six real Git regression scenarios exposing incorrect successful reports in the old helper.
`validation/source-drift-after-fix.log` and `validation/source-drift-regressions.log` record the passing fix and related 55-test suite.
Checks cover tracked changes, ignored static inputs and a clean worktree whose HEAD advanced, during either capture.
The helper retains failure reports and user changes. Its boundary checks require an unchanged checkout and are not an atomic snapshot.

## Rollout boundary

No automatic merge, approval, manual CI rerun or Production deployment was performed. Real ASF Staging remains separate.
The GitHub integration rejected ASF PR creation with HTTP 403. The trusted ASF master workflow still needs its toolchain prerequisite,
and the candidate branch must be available in the ASF repository. WebKit automation does not replace Safari/iOS device acceptance.
