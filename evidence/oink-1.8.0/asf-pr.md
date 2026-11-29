# ASF PR #578 updated description

Title: chore: upgrade OINK to 1.8.0 and improve reading and upgrade workflows

## Purpose and status

Upgrade the HugeGraph website from OINK 1.5.1 to the official **1.8.0** release through the reviewed 1.6.0 migration, improving reading and future upgrade
maintenance.

Companion: [ORG PR #76](https://github.com/hugegraph/hugegraph-doc/pull/76). Source: `hugegraph:chore/oink-1.6.0-upgrade`,
head `685795ccbe2ba3e54506c9ce4d9d1381b8bd2e9a`. **ORG CI #442 has passed**; the final paired measurements describe this exact head.
[ASF PR #578](https://github.com/apache/hugegraph-doc/pull/578) exists as a Draft.
[ASF CI #1851](https://github.com/apache/hugegraph-doc/actions/runs/46276916495) is running.

## Reader-facing changes

- **D1 — Six reading themes, Slate by default.** Readers can choose Paper, Slate, GitHub, Ink, News or Terminal, with light/dark appearance and responsive
  layouts.
- **D2 — Consistent branding and native article colors.** Purple navigation and Kapa branding remain recognizable; article links and accents follow the selected
  reading theme.
- **D3 — Accessible help in the top bar.** Keep the familiar help entry and reuse the native grouped panel, shortcut availability, preference controls and
  modal. A scoped wrapping fix prevents long English descriptions from covering keycaps.
- **D4 — Predictable video behavior.** External platform videos default to link cards through `video_embeds: []`; local playback remains available within the
  existing CSP.
- **D5 — Improve representative content.** The English and Chinese HugeGraph 1.8 release notes use native Timeline and Update components to clarify Java
  requirements and compatibility information. Facts, URLs and anchors remain intact; historical parameter tables are not rewritten in bulk.

Search retains native BM25, split-index support and demand loading. Selected current Server, PD and Store configuration pages use native fields with searchable
destinations, preserving the existing 35 ranking cases. Reading width, rich copy, local history, Duo View and synchronized scrolling use upstream behavior.

## Implementation and upgrade automation

Pin **standard Hugo 0.170.1 and Go 1.27.4** in `toolchain.json`, migrate to native CSS, and remove the Sass/Extended requirement. Use the formal release without
unreleased upstream commits. Retain the small SVG adapter needed by ASF CSP, explicit Kapa consent, AI-disabled behavior, Print, Markdown, RSS and historical
navigation.

The upgrade entry point remains:

```sh
scripts/update-oink.sh vX.Y.Z
```

Shell stays thin; Python handles preflight, frozen baseline capture, dependency updates, upstream-interface review, validation and reports. Quick iteration
cannot substitute for full acceptance. Historical builds reuse immutable manifests, bounded parallelism and validated caches; Latest is rebuilt.

Recovery validates the frozen baseline's actual theme pin, restores locked npm dependencies across processes, and lets Playwright verify its real installation
cache. Local and CI upgrades both use `GOTOOLCHAIN=local`. Evidence capture rejects changed HEADs and uncommitted Hugo inputs, including ignored static files,
while correctly handling Unicode filenames. Checks run between captures and before success; failures retain reports and user changes.

The existing read-only visual job collects paired evidence independently of earlier advisory screenshot failures. It selects the nearest theme transition,
refuses incompatible toolchain comparisons, and never advances the reviewed inventory. Firefox/WebKit and Chromium remain blocking checks; publication requires
their successful outcome and consumes the static artifact through the trusted workflow.

See [the upgrade SOP](https://github.com/hugegraph/hugegraph-doc/blob/685795ccbe2ba3e54506c9ce4d9d1381b8bd2e9a/scripts/oink-upgrade.md) for recovery and
acceptance, and [native component guidance](https://github.com/hugegraph/hugegraph-doc/blob/685795ccbe2ba3e54506c9ce4d9d1381b8bd2e9a/scripts/oink-features.md).

## Verification and remaining gates

[CI #442](https://github.com/hugegraph/hugegraph-doc/actions/runs/46273288852), source **`685795c`**, passed all build, browser and visual jobs; publication was
skipped.

- Latest, 1.7, 1.5, 1.3 and 1.0 validated; aggregate checks covered 1,189 HTML documents, 3,926 files and 10 error documents.
- Python: 325 source checks plus the deferred rendered-download check passed, 326 in total. UI/AI contracts: 83/83; workflow/metrics: 26/26.
- Chromium **495/495**, Firefox/WebKit **52/52**, visual states **111/111**, and eleven paired screenshots plus twenty search samples per revision passed.
- All four historical versions were restored and revalidated; Latest was rebuilt. The aggregate validated all five versions again.

The help wrapping fix was checked in both languages across all three engines. Its geometry assertion excludes only the native clipped screen-reader annotation,
while preserving all 29 visible labels and the 4px separation requirement. Three representative screenshot pairs were independently inspected.
Review processed thirteen new inline findings: twelve fixes and one evidenced false positive; one optional state-cache recommendation was declined.
All twenty existing threads are resolved. Independent agents reviewed native integration, CSP, orchestration and UX.

Local browser launch was blocked by the execution environment, so interaction evidence comes from CI.
Linux headless WebKit's native copy-command coverage does not establish OS shortcut behavior or real Safari/iOS acceptance.

## Measured incremental comparison

[Reports, raw samples and checksums](https://github.com/hugegraph/hugegraph-doc/blob/evidence/oink-1.8.0-upgrade/evidence/oink-1.8.0/README.md) identify Before
**`309011e` / OINK 1.6.0** and After **`685795c` / OINK 1.8.0**.
Each query has five samples per revision on the same Intel Xeon 6975P-C runner, Chromium 151.0.7922.34 and Node 24.22.3.
The HugeGraph comparison includes content/integration changes and does not use upstream headline figures.

| Latest artifact | Before → After |
| --- | --- |
| All emitted CSS | 761,804 → 848,731 bytes (+11.41%) |
| All emitted JavaScript | 10,620,847 → 10,910,671 bytes (+2.73%) |
| Search JSON | 3,294,910 → 3,294,734 bytes |
| Single build observation | 15.952 → 15.037 seconds |

Warm-search medians increased **9.2–14.9ms**; cold medians increased **16.3–28.2ms** across the four queries.
The earlier CI #440 pair also showed higher warm medians, by 10.7–13.3ms. This consistent direction remains an observation to recheck in Staging;
**no search speedup is established**. The two runs used different CPUs and must not be pooled as a same-runner sample.

The unthrottled local measurement includes the unchanged 80ms debounce, UI work and the next animation frame; it does not isolate BM25 computation or model CDN
behavior.
Asset totals are not first-page transfers; one build per revision establishes no statistical speed claim.
Actual indexes remain below the native 2 MiB split threshold; a larger fixture verifies splitting and lazy loading.

## Representative screenshots

Real HugeGraph release notes, aligned to the same section, **Before `309011e` / After `685795c`**.

| Before: OINK 1.6.0 | After: OINK 1.8.0 |
| --- | --- |
| ![Before release notes](https://raw.githubusercontent.com/hugegraph/hugegraph-doc/refs/heads/evidence/oink-1.8.0-upgrade/evidence/oink-1.8.0/runs/442/before/cn-upgrade-release-mobile-light.png) | ![After release notes](https://raw.githubusercontent.com/hugegraph/hugegraph-doc/refs/heads/evidence/oink-1.8.0-upgrade/evidence/oink-1.8.0/runs/442/after/cn-upgrade-release-mobile-light.png) |

[Mobile six-theme
selection](https://github.com/hugegraph/hugegraph-doc/blob/evidence/oink-1.8.0-upgrade/evidence/oink-1.8.0/runs/442/after/cn-appearance-mobile-dark.png) and
[fixed top
help](https://github.com/hugegraph/hugegraph-doc/blob/evidence/oink-1.8.0-upgrade/evidence/oink-1.8.0/runs/442/after/en-upgrade-help-desktop-light.png)
provide two further representative views. Earlier [1.5.1 → 1.6.0 field-search
evidence](https://github.com/hugegraph/hugegraph-doc/tree/bcbe7360d8ec53e47b63e1b8754fe9246824f147/evidence/oink-1.6.0)
retains its original phase attribution.

## ASF rollout

Keep the upgrade unmerged until real ASF Staging acceptance, including a recheck of the measured warm-search response increase. The [trusted-workflow
prerequisite](https://github.com/hugegraph/hugegraph-doc/commit/aabf5ddc77b9ebbfbca21226570a6526c322e0c7) remains unmerged, and the candidate branch must exist
in the ASF repository. Coordinate that prerequisite separately because its merge can trigger the existing production workflow. Production publication requires
separate authorization; this work does not approve, merge, manually rerun CI or deploy Production.
