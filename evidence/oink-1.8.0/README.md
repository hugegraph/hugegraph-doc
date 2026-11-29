# OINK 1.8.0 upgrade evidence

Validated source: `30f93c73008a9b4896f0738585fe76f1cd181993`.
ORG PR: https://github.com/hugegraph/hugegraph-doc/pull/76

This branch stores evidence separately from the implementation branch. It is not a publication branch.

## Historical cache

`cache/summary.json` and `cache/audit.json` identify the source, tools, immutable historical commits, commands, fingerprints and checks.
All four historical versions were built cold, then restored under identical fingerprints and revalidated. Tree digests match, receipts were not rewritten,
and the earlier validation evidence remained unchanged. Latest is always non-reusable and was separately built in CI.

Two workers; one observation per path: cold build + validation 140.947 s, cache restore + validation 50.238 s. This measures the cache path, not a theme-version speedup.
Raw logs and plans are retained in `cache/`.

## Browser dependency recovery

`browser-recovery.log` records two independent invocations. The second deliberately changed the installed npm version and cleared the task-only managed browser cache.
The updater restored locked @playwright/test 1.62.1 and downloaded Firefox 153 / WebKit 26.5 again. The CDN's normal Microsoft fallback handled blocked primary URLs.
Missing host libraries and the local sandbox's Unix-socket prohibition prevented local browser launches; these installation results are not interaction results.

Full browser, visual and paired 1.6.0 → 1.8.0 evidence is provided by the naturally triggered GitHub Actions run:
https://github.com/hugegraph/hugegraph-doc/actions/runs/46254909364

No Production deployment or ASF Staging pass is implied by these artifacts.
