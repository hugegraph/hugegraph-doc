# OINK 1.8.0 upgrade report and evidence

[ORG PR #76](https://github.com/hugegraph/hugegraph-doc/pull/76) is open and non-draft. Implementation and ORG CI are complete; ASF CI and real Staging remain
pending.
This branch stores evidence separately from the implementation and is not a publication branch.

## Source and scope

- Implementation: `685795ccbe2ba3e54506c9ce4d9d1381b8bd2e9a`, branch `chore/oink-1.6.0-upgrade`, official OINK 1.8.0.
- Paired baseline: `309011eab90ae2ab259e525a5030e8c8ecaaa8b8`, OINK 1.6.0. The complete PR also includes the preceding 1.5.1 migration.
- Toolchain: Hugo 0.170.1 standard and Go 1.27.4. No Sass/Extended requirement or unreleased upstream commits.
- Final natural CI: [#442](https://github.com/hugegraph/hugegraph-doc/actions/runs/46273288852), completed successfully; publication skipped.
- Machine-readable outcome: [acceptance.json](acceptance.json). Exact sources, artifact checksum and file hashes: [442 provenance](runs/442/provenance.json).

The six native reading presets are available with Slate as default. Purple top navigation and Kapa branding remain, while reading colors follow the theme.
The top help entry uses the native 29-command panel; external videos use link cards and local media can play within the existing CSP.
Paired English/Chinese HugeGraph 1.8 release notes use Timeline and Update to clarify Java requirements and compatibility changes.
BM25 full-text search, native fields, Duo View, synchronized scrolling, explicit Kapa consent, Print, Markdown, RSS and historical navigation remain covered.

The Shell entry stays thin; Python owns upgrade checks, frozen baselines, dependency recovery, upstream review and reports.
Quick iteration and full acceptance stay distinct. Capture rejects mismatched baseline pins, changed source HEADs, uncommitted Hugo inputs and unsafe outputs.
Native Playwright installation checks handle cache recovery without an additional installed-browser state cache.

## Verified final head

| Check | Result |
| --- | --- |
| Five versions | Latest, 1.7, 1.5, 1.3 and 1.0 validated |
| Aggregate | 1,189 HTML documents, 3,926 files, 10 error documents |
| Python | 325 passed before the build; the one deferred rendered-download test passed afterward: 326 completed |
| Node | 83 UI/AI and 26 workflow/metrics contracts passed |
| Browsers | Chromium 495/495; Firefox/WebKit 52/52; no failed or flaky cases |
| Help regression | EN/CN in all three engines passed the actual-text geometry check |
| Visual states | 111/111 passed; three representative pairs independently inspected |
| Paired capture | 11 screenshots and 20 search samples per revision, all passed |
| Current historical cache | Four restored versions revalidated; Latest rebuilt; the aggregate validated all five again |

Complete [prepare](runs/442/logs/prepare.log), [build/cache](runs/442/logs/build-group-0.log),
[aggregate/browser](runs/442/logs/aggregate.log) and [visual](runs/442/logs/visual.log) logs are retained unchanged.

Review covered 13 new inline findings: 12 valid issues fixed and verified, one false positive rebutted with evidence.
One additional optional state-cache recommendation was declined in favor of Playwright's native idempotent installer.
Fifteen threads were closed during this work, including two older discussions; all 20 current threads are resolved.
[acceptance.json](acceptance.json) links each finding to its response and fix commit. Independent agents reviewed native integration/CSP, orchestration and UX.

Manual image review of CI #440 found an English help label overlapping a keycap. A scoped `white-space: normal` restored native wrapping.
CI #441 then exposed a measurement false positive: Range also included the clipped screen-reader availability note.
The final check excludes only that native note, retains all 29 visible labels and the 4px separation, and passes in all three engines.

## Final paired measurements: CI #442

Before and After ran on the same Intel Xeon 6975P-C runner with Chromium 151.0.7922.34 and Node 24.22.3.
Both browser reports are complete; independent recalculation confirms four queries with five unique samples each and the recorded medians.
Raw files: [Before](runs/442/before-browser/metrics.json), [After](runs/442/after-browser/metrics.json),
[artifact metrics](runs/442/after-metrics.json), and the unmodified [capture report](runs/442/review.json).

| Query | Cold median, Before → After (ms) | Warm median, Before → After (ms) |
| --- | ---: | ---: |
| EN title: server quickstart | 255.0 → 274.9 | 93.0 → 104.7 |
| CN title: Server 快速上手 | 263.4 → 279.7 | 92.8 → 107.7 |
| EN body: auth.token_secret | 244.6 → 271.1 | 87.2 → 97.5 |
| CN body: 重启后继续有效 | 248.1 → 276.3 | 91.1 → 100.3 |

Warm medians increased 9.2–14.9 ms in this run. All four also increased in CI #440, by 10.7–13.3 ms; this consistent direction remains a performance
observation.
No search speedup is established. The native BM25 engine and 80ms debounce are unchanged; these timings also include UI work and the next animation frame.
The measurements do not identify the cause or establish an equivalent increase in BM25 computation. Recheck this observation in real ASF Staging.

| Latest artifact metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| All CSS bytes | 761,804 | 848,731 | +11.41% |
| All JavaScript bytes | 10,620,847 | 10,910,671 | +2.73% |
| All search JSON bytes | 3,294,910 | 3,294,734 | −176 B |
| Single build observation | 15.952 s | 15.037 s | −0.915 s |

These are all emitted Latest assets, not first-page transfers. About 75.5% of JavaScript growth is the emitted Mermaid asset, which is not loaded by every page.
Actual EN/CN indexes remain below the native 2 MiB split threshold and use one index per language; the large-index fixture separately tests splitting,
lazy body loading, Save-Data and retry behavior. The two observed build pairs were slightly shorter after the upgrade, but each has only one build per revision.

<details>
<summary>First paired observation: CI #440</summary>

[Raw evidence](runs/440/provenance.json) retains After `8068e91`; it is not relabeled as the final head.
Its CPU was AMD EPYC 9V74, while CI #442 used Intel Xeon 6975P-C. Each pair used the same runner internally; the two runs must not be pooled as a same-runner
n=10.

| Query | Cold median, Before → After (ms) | Warm median, Before → After (ms) |
| --- | ---: | ---: |
| EN title | 230.6 → 336.9 | 91.0 → 104.3 |
| CN title | 220.7 → 256.3 | 98.2 → 108.9 |
| EN body | 278.8 → 321.6 | 86.8 → 100.1 |
| CN body | 283.5 → 221.1 | 91.8 → 104.1 |

Cold results increased for three queries and decreased for one. Build observations were 17.312 → 16.490s.
The final After CSS is 19 bytes larger than #440; JavaScript and search JSON totals are identical.

</details>

## Representative real screenshots

All pairs below are unmodified captures of the same section/state, Before `309011e` and After `685795c`.
The Timeline separates Java version requirements and Update groups compatibility information, trading some density for easier scanning.

| Before: OINK 1.6.0 | After: OINK 1.8.0 |
| --- | --- |
| ![Before release notes](runs/442/before/cn-upgrade-release-mobile-light.png) | ![After release notes](runs/442/after/cn-upgrade-release-mobile-light.png) |

<details>
<summary>Mobile theme selection and desktop help</summary>

The complete mobile appearance panel offers six choices with Slate selected. Long English help descriptions wrap clear of their keycaps.

| Before: mobile appearance | After: mobile appearance |
| --- | --- |
| ![Before appearance](runs/442/before/cn-appearance-mobile-dark.png) | ![After appearance](runs/442/after/cn-appearance-mobile-dark.png) |

| Before: top help | After: top help |
| --- | --- |
| ![Before help](runs/442/before/en-upgrade-help-desktop-light.png) | ![After help](runs/442/after/en-upgrade-help-desktop-light.png) |

</details>

The full visual artifact contains 111 visual states and all 11 paired captures per revision, subject to Actions retention.
This branch preserves raw reports, samples, complete job logs and selected screenshots instead of duplicating the full image set.

## Measurement boundaries

Paired evidence covers Latest at the recorded commits, including content/integration changes; it does not measure all five versions or the live ASF/CDN site.
Search uses one worker, no retries, an unthrottled local artifact server and five fresh browser contexts per query.
Cold timing runs from opening the search palette through input handling and required index requests to a correct top-three title and the next animation frame.
Warm timing repeats the query in the same context, reusing the in-memory engine. Initial navigation, browser startup and typing are excluded.
These are per-query medians, not p95 or statistical significance. Routed Resource Timing transfer sizes can be unavailable; zero does not prove a cache hit.

Asset totals exclude images, fonts, HTML and externally hosted resources; gzip sizes are level-9 estimates.
Build timing uses separate empty Hugo caches in fixed Before/After order; other system/Go caches are not reset.
Upstream headline performance figures are not presented as HugeGraph measurements.

## Cache and failure recovery evidence

The independent cache exercise used source `30f93c7`. [Summary](cache/summary.json) and [audit](cache/audit.json) record immutable historical commits and
checks.
All four historical versions were built cold, restored with matching fingerprints, and validated again; digests and receipts remained unchanged.
Two workers, one observation per path: cold build plus validation 140.947s; restore plus validation 50.238s.
That measures the cache path, not a theme-version speedup. Final CI #442 independently records four actual historical hits with revalidation and a fresh Latest
build.

[browser-recovery.log](browser-recovery.log) records two invocations after deliberately changing the installed npm version and clearing a task-only browser
cache.
The updater restored pinned dependencies and downloaded Firefox/WebKit again. Local browser launch was blocked; installation recovery is not an interaction
pass.
[Source-drift regressions](validation/source-drift-regressions.log) cover tracked/ignored inputs and HEAD changes during either capture.
The helper keeps failure reports and user changes; boundary checks are not an atomic snapshot.

## Follow-up and future upgrades

[ASF PR #578](https://github.com/apache/hugegraph-doc/pull/578) now exists as a Draft on the same source head.
[ASF CI #1851](https://github.com/apache/hugegraph-doc/actions/runs/46276916495) is running; ORG success is not relabeled as an ASF result.
The earlier API creation attempt returned HTTP 403; the PR appeared later during final verification.
Updating its body also returned HTTP 403. The [updated English description](asf-pr.md) is prepared but has not been applied by this integration.
Real ASF Staging also needs the [trusted master workflow
prerequisite](https://github.com/hugegraph/hugegraph-doc/commit/aabf5ddc77b9ebbfbca21226570a6526c322e0c7)
and a candidate branch in the ASF repository. Coordinate the prerequisite separately because merging it can trigger the existing Production workflow.
Staging acceptance should include the observed warm-search response increase. WebKit automation does not replace Safari/iOS device acceptance.
No merge, approval, +1, manual CI rerun or Production publication was performed.

```sh
scripts/update-oink.sh vX.Y.Z
```

Use the original evidence directory with `--resume --accept-reviewed --mode quick` during compatibility work and `--mode full` for final local acceptance.
See the [version-independent SOP](https://github.com/hugegraph/hugegraph-doc/blob/685795ccbe2ba3e54506c9ce4d9d1381b8bd2e9a/scripts/oink-upgrade.md)
and [native component guide](https://github.com/hugegraph/hugegraph-doc/blob/685795ccbe2ba3e54506c9ce4d9d1381b8bd2e9a/scripts/oink-features.md).
