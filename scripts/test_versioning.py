#!/usr/bin/env python3
#
# Licensed to the Apache Software Foundation (ASF) under one or more
# contributor license agreements. See the NOTICE file distributed with
# this work for additional information regarding copyright ownership.
# The ASF licenses this file to You under the Apache License, Version 2.0.

import argparse
import hashlib
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import versioning


ORIGIN = "https://hugegraph.apache.org/"


def _walk_docs_nav_pages(nodes):
    for node in nodes:
        yield node["page"]
        yield from _walk_docs_nav_pages(node.get("children", []))


def _write_page(root: Path, relative: str, body: str = "<html></html>") -> Path:
    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body, encoding="utf-8")
    return target


class VersionUrlTest(unittest.TestCase):
    def test_version_urls_preserve_language_and_order(self) -> None:
        manifest = {
            "versions": [
                {"id": "latest", "name": "latest", "publishPath": "", "archived": False},
                {"id": "1.7", "name": "1.7", "publishPath": "1.7", "archived": True},
                {"id": "1.5", "name": "1.5", "publishPath": "1.5", "archived": True},
                {"id": "1.3", "name": "1.3", "publishPath": "1.3", "archived": True},
                {"id": "1.0", "name": "1.0", "publishPath": "1.0", "archived": True},
            ]
        }
        self.assertEqual(
            [item["url"] for item in versioning.version_urls(manifest, ORIGIN, "en")],
            [
                f"{ORIGIN}docs/",
                f"{ORIGIN}1.7/docs/",
                f"{ORIGIN}1.5/docs/",
                f"{ORIGIN}1.3/docs/",
                f"{ORIGIN}1.0/docs/",
            ],
        )
        self.assertEqual(
            [item["url"] for item in versioning.version_urls(manifest, ORIGIN, "cn")],
            [
                f"{ORIGIN}cn/docs/",
                f"{ORIGIN}1.7/cn/docs/",
                f"{ORIGIN}1.5/cn/docs/",
                f"{ORIGIN}1.3/cn/docs/",
                f"{ORIGIN}1.0/cn/docs/",
            ],
        )
        self.assertEqual(
            versioning.language_version_params(manifest, ORIGIN, "en")["version_menu"],
            "Releases",
        )
        self.assertEqual(
            versioning.language_version_params(manifest, ORIGIN, "cn")["version_menu"],
            "版本",
        )
        self.assertEqual(
            versioning.language_version_params(manifest, ORIGIN, "cn")[
                "url_latest_version"
            ],
            f"{ORIGIN}cn/docs/",
        )

    def test_direct_hugo_config_is_derived_from_five_version_manifest(self) -> None:
        manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
        expected = ["latest", "1.7", "1.5", "1.3", "1.0"]
        # A latest-only build renders one native version; the menu lists every
        # release as an external entry.
        config = versioning.matrix_config(manifest, ("latest",), {}, None, ORIGIN)
        self.assertEqual(config["versions"], {"latest": {"weight": 1}})
        self.assertEqual(
            [item["version"] for item in config["params"]["versions"]], expected
        )
        for language in ("en", "cn"):
            self.assertEqual(
                [
                    item["version"]
                    for item in config["languages"][language]["params"]["versions"]
                ],
                expected,
            )
        self.assertNotIn("canonifyURLs", config)
        self.assertNotIn("1.2", json.dumps(config))

    def test_llms_full_contract_requires_latest_locales_and_forbids_history(
        self,
    ) -> None:
        manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
        latest = manifest["versions"][0]
        archived = manifest["versions"][-1]
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            en = root / "docs/llms-full.txt"
            cn = root / "cn/docs/llms-full.txt"
            en.parent.mkdir(parents=True)
            cn.parent.mkdir(parents=True)
            en.write_text(
                (
                    "Source: https://hugegraph.apache.org/docs/index.md\n\n"
                    "LLMS index: [llms.txt](/llms.txt)\n"
                ),
                encoding="utf-8",
            )
            cn.write_text(
                (
                    "Source: https://hugegraph.apache.org/cn/docs/index.md\n\n"
                    "LLMS 索引： [llms.txt](/cn/llms.txt)\n"
                ),
                encoding="utf-8",
            )
            versioning.validate_llms_full_outputs(root, latest, ORIGIN)

            cn.unlink()
            with self.assertRaisesRegex(SystemExit, "Chinese LLMSFULL"):
                versioning.validate_llms_full_outputs(root, latest, ORIGIN)
            cn.write_text(
                (
                    "Source: https://hugegraph.apache.org/cn/docs/index.md\n\n"
                    "LLMS index: [llms.txt](/llms.txt)\n"
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(SystemExit, "locale contract"):
                versioning.validate_llms_full_outputs(root, latest, ORIGIN)

            with self.assertRaisesRegex(SystemExit, "historical artifact"):
                versioning.validate_llms_full_outputs(root, archived, ORIGIN)

    def test_llms_full_contract_validates_every_source_line(self) -> None:
        latest = versioning.load_manifest(
            versioning.ROOT / "versions.json"
        )["versions"][0]
        invalid_sources = (
            "https://hugegraph.apache.org/cn/docs/config/index.md",
            "https://example.com/docs/config/index.md",
            "https://hugegraph.apache.org/1.7/docs/config/index.md",
            "https://hugegraph.apache.org/versions/1.7/docs/config/index.md",
            "javascript:alert(1)",
            "https://hugegraph.apache.org/docs/config/index.md?",
            "https://hugegraph.apache.org/docs/config/index.md#",
            "https://hugegraph.apache.org/docs/%63onfig/index.md",
            "https://hugegraph.apache.org/docs/./config/index.md",
            "https://[invalid/docs/config/index.md",
            "",
            "https://hugegraph.apache.org/docs/index.md",
        )
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            en = root / "docs/llms-full.txt"
            cn = root / "cn/docs/llms-full.txt"
            en.parent.mkdir(parents=True)
            cn.parent.mkdir(parents=True)
            cn.write_text(
                (
                    "Source: https://hugegraph.apache.org/cn/docs/index.md\n\n"
                    "LLMS 索引： [llms.txt](/cn/llms.txt)\n"
                ),
                encoding="utf-8",
            )
            for invalid in invalid_sources:
                with self.subTest(source=invalid):
                    en.write_text(
                        (
                            "Source: https://hugegraph.apache.org/docs/index.md\n"
                            f"Source: {invalid}\n\n"
                            "LLMS index: [llms.txt](/llms.txt)\n"
                        ),
                        encoding="utf-8",
                    )
                    with self.assertRaisesRegex(
                        SystemExit, "English LLMSFULL source"
                    ):
                        versioning.validate_llms_full_outputs(
                            root, latest, ORIGIN
                        )

    def test_llms_full_contract_requires_canonical_source_first(self) -> None:
        latest = versioning.load_manifest(
            versioning.ROOT / "versions.json"
        )["versions"][0]
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            en = root / "docs/llms-full.txt"
            cn = root / "cn/docs/llms-full.txt"
            en.parent.mkdir(parents=True)
            cn.parent.mkdir(parents=True)
            en.write_text(
                (
                    "Source: https://hugegraph.apache.org/docs/config/index.md\n"
                    "Source: https://hugegraph.apache.org/docs/index.md\n\n"
                    "LLMS index: [llms.txt](/llms.txt)\n"
                ),
                encoding="utf-8",
            )
            cn.write_text(
                (
                    "Source: https://hugegraph.apache.org/cn/docs/index.md\n\n"
                    "LLMS 索引： [llms.txt](/cn/llms.txt)\n"
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                SystemExit, "English LLMSFULL canonical source"
            ):
                versioning.validate_llms_full_outputs(root, latest, ORIGIN)

    def test_social_image_metadata_requires_safe_matching_local_images(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            image = root / "img/social/fallback.png"
            image.parent.mkdir(parents=True)
            image.write_bytes(b"png")
            non_image = root / "img/social/not-image.html"
            non_image.write_text("not an image", encoding="utf-8")

            def document(og: str, twitter: str) -> versioning.DocumentParser:
                parser = versioning.DocumentParser()
                parser.feed(
                    f'<meta property="og:image" content="{og}">'
                    f'<meta name="twitter:image" content="{twitter}">'
                )
                return parser

            for value in (
                "https://hugegraph.apache.org/img/social/fallback.png",
                "/img/social/fallback.png",
            ):
                versioning.validate_social_image_metadata(
                    document(value, value),
                    "docs/index.html",
                    root,
                    ORIGIN,
                )

            invalid_pairs = (
                ("mailto:test@example.com", "mailto:test@example.com"),
                ("tel:+123", "tel:+123"),
                ("javascript:alert(1)", "javascript:alert(1)"),
                ("?image=/img/social/fallback.png", "?image=/img/social/fallback.png"),
                ("#fallback.png", "#fallback.png"),
                (
                    "http://hugegraph.apache.org/img/social/fallback.png",
                    "http://hugegraph.apache.org/img/social/fallback.png",
                ),
                (
                    "https://example.com/img/social/fallback.png",
                    "https://example.com/img/social/fallback.png",
                ),
                ("/img/social/missing.png", "/img/social/missing.png"),
                ("/img/social/not-image.html", "/img/social/not-image.html"),
                (
                    "/img/social/fallback.png",
                    "https://hugegraph.apache.org/img/social/fallback.png",
                ),
            )
            for og, twitter in invalid_pairs:
                with self.subTest(og=og, twitter=twitter), self.assertRaises(
                    SystemExit
                ):
                    versioning.validate_social_image_metadata(
                        document(og, twitter),
                        "docs/index.html",
                        root,
                        ORIGIN,
                    )

    def test_social_image_metadata_allows_only_redirects_to_omit_both_tags(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            empty = versioning.DocumentParser()
            empty.feed('<meta http-equiv="refresh" content="0; url=/docs/">')

            versioning.validate_social_image_metadata(
                empty,
                "docs/alias/index.html",
                root,
                ORIGIN,
                allow_missing=True,
            )

            with self.assertRaisesRegex(
                SystemExit, "social image metadata is missing or duplicated"
            ):
                versioning.validate_social_image_metadata(
                    empty,
                    "docs/index.html",
                    root,
                    ORIGIN,
                )

            partial = versioning.DocumentParser()
            partial.feed(
                '<meta http-equiv="refresh" content="0; url=/docs/">'
                '<meta property="og:image" content="/img/social/fallback.png">'
            )
            with self.assertRaisesRegex(
                SystemExit, "social image metadata is missing or duplicated"
            ):
                versioning.validate_social_image_metadata(
                    partial,
                    "docs/alias/index.html",
                    root,
                    ORIGIN,
                    allow_missing=True,
                )

    def test_temporary_manifest_drives_prepare_config_and_route_order(self) -> None:
        manifest_data = {
            "schemaVersion": 1,
            "repository": "https://github.com/apache/hugegraph-doc.git",
            "versions": [
                {
                    "id": "latest",
                    "name": "Next",
                    "ref": "main-docs",
                    "publishPath": "",
                    "archived": False,
                    "githubBranch": "main-docs",
                },
                {
                    "id": "2.0",
                    "name": "2.0",
                    "ref": "release-2-docs",
                    "publishPath": "2.0",
                    "legacyPublishPath": "versions/2.0",
                    "archived": True,
                    "githubBranch": "release-2-docs",
                },
                {
                    "id": "1.9",
                    "name": "1.9",
                    "ref": "release-19-docs",
                    "publishPath": "1.9",
                    "legacyPublishPath": "versions/1.9",
                    "archived": True,
                    "githubBranch": "release-19-docs",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            manifest_path = temp / "versions.json"
            manifest_path.write_text(json.dumps(manifest_data), encoding="utf-8")
            manifest = versioning.load_manifest(manifest_path)
            resolved_path = temp / "resolved.json"
            args = argparse.Namespace(
                manifest=manifest_path,
                local=False,
                latest_sha="a" * 40,
                select=None,
                output=resolved_path,
            )
            remote_shas = {
                "release-2-docs": "b" * 40,
                "release-19-docs": "c" * 40,
            }
            with (
                mock.patch.object(versioning, "run", return_value="a" * 40),
                mock.patch.object(
                    versioning,
                    "resolve_remote",
                    side_effect=lambda _repository, ref: remote_shas[ref],
                ),
                mock.patch("builtins.print"),
            ):
                versioning.prepare(args)
            resolved = json.loads(resolved_path.read_text(encoding="utf-8"))
            self.assertEqual(
                [entry["id"] for entry in resolved["include"]],
                ["latest", "2.0", "1.9"],
            )
            self.assertEqual(
                [entry["ref"] for entry in resolved["versions"]],
                ["main-docs", "release-2-docs", "release-19-docs"],
            )
            self.assertEqual(
                [entry["sha"] for entry in resolved["versions"]],
                ["a" * 40, "b" * 40, "c" * 40],
            )

            # A latest-only selection never contacts the historical repository.
            args.select = "latest"
            with (
                mock.patch.object(versioning, "run", return_value="a" * 40),
                mock.patch.object(
                    versioning,
                    "resolve_remote",
                    side_effect=AssertionError("remote contacted"),
                ),
                mock.patch.object(
                    versioning,
                    "local_branch_sha",
                    side_effect=AssertionError("remote contacted"),
                ),
                mock.patch("builtins.print"),
            ):
                versioning.prepare(args)
            resolved = json.loads(resolved_path.read_text(encoding="utf-8"))
            self.assertEqual([entry["id"] for entry in resolved["include"]], ["latest"])
            self.assertEqual(
                [entry["sha"] for entry in resolved["versions"]],
                ["a" * 40, None, None],
            )

            config_path = temp / "version-config.json"
            with mock.patch("builtins.print"):
                versioning.render_config(
                    argparse.Namespace(
                        manifest=manifest_path,
                        select="latest",
                        stages=None,
                        site_origin=ORIGIN,
                        historical_origin=None,
                        output=config_path,
                    )
                )
            rendered_config = json.loads(config_path.read_text(encoding="utf-8"))
            self.assertEqual(
                [entry["version"] for entry in rendered_config["params"]["versions"]],
                ["latest", "2.0", "1.9"],
            )
            self.assertEqual(
                [entry["url"] for entry in rendered_config["params"]["versions"]],
                [f"{ORIGIN}docs/", f"{ORIGIN}2.0/docs/", f"{ORIGIN}1.9/docs/"],
            )
            self.assertEqual(rendered_config["cascade"], [])
            with self.assertRaisesRegex(SystemExit, "--stages is required"):
                versioning.render_config(
                    argparse.Namespace(
                        manifest=manifest_path,
                        select="latest,2.0",
                        stages=None,
                        site_origin=ORIGIN,
                        historical_origin=None,
                        output=config_path,
                    )
                )

            roots = {}
            for entry in manifest["versions"]:
                root = temp / entry["id"]
                roots[entry["id"]] = root
                for relative in ("docs/guide", "cn/docs/guide"):
                    _write_page(root, f"{relative}/index.html")
            routes = versioning.generate_version_routes(roots, manifest)
            self.assertEqual(routes["versions"], ["latest", "2.0", "1.9"])
            self.assertEqual(
                list(routes["pages"]["en:guide"]),
                ["latest", "2.0", "1.9"],
            )
            versioning.validate_version_routes(routes, manifest)

    def test_write_error_documents_keeps_localized_404_status_targets(self) -> None:
        manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
        with tempfile.TemporaryDirectory() as temp_name:
            output = Path(temp_name)
            for relative in (
                "404.html",
                "cn/404.html",
                "1.7/404.html",
                "1.7/cn/404.html",
            ):
                _write_page(output, relative, "not found")
            self.assertEqual(versioning.write_error_documents(output, manifest), 4)
            root_rules = (output / ".htaccess").read_text(encoding="utf-8")
            self.assertEqual(
                root_rules, (versioning.ROOT / ".htaccess").read_text(encoding="utf-8")
            )
            self.assertEqual(
                "\n".join(
                    line for line in root_rules.splitlines() if not line.startswith("#")
                )
                + "\n",
                versioning.htaccess_contract(manifest),
            )
            self.assertEqual(
                (output / "cn/.htaccess").read_text(encoding="utf-8"),
                "ErrorDocument 404 /cn/404.html\n",
            )
            self.assertEqual(
                (output / "1.7/cn/.htaccess").read_text(encoding="utf-8"),
                "ErrorDocument 404 /1.7/cn/404.html\n",
            )
            with self.assertRaisesRegex(SystemExit, "collision"):
                versioning.write_error_documents(output, manifest)

    def test_write_error_documents_requires_root_404_for_git_deny(self) -> None:
        manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
        with tempfile.TemporaryDirectory() as temp_name:
            output = Path(temp_name)
            _write_page(output, "1.7/404.html", "not found")
            with self.assertRaisesRegex(SystemExit, "root 404.html"):
                versioning.write_error_documents(output, manifest)
            self.assertFalse((output / ".htaccess").exists())

    def test_htaccess_contract_rejects_a_drifted_repository_rule(self) -> None:
        manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
        manifest["versions"] = manifest["versions"][:2]
        with tempfile.TemporaryDirectory() as temp_name:
            output = Path(temp_name)
            _write_page(output, "404.html", "not found")
            with self.assertRaisesRegex(SystemExit, "unexpected root .htaccess"):
                versioning.write_error_documents(output, manifest)

    def test_ensure_frontmatter_preserves_body_and_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            page = Path(temp_name) / "legacy.md"
            page.write_text("## Legacy body\n", encoding="utf-8")
            self.assertEqual(
                versioning.ensure_frontmatter(
                    page,
                    title="Legacy title",
                    link_title="Legacy link",
                    weight=100,
                ),
                1,
            )
            rendered = page.read_text(encoding="utf-8")
            self.assertIn('title: "Legacy title"', rendered)
            self.assertTrue(rendered.endswith("## Legacy body\n"))
            self.assertEqual(
                versioning.ensure_frontmatter(
                    page,
                    title="Changed title",
                    link_title="Changed link",
                    weight=1,
                ),
                0,
            )
            self.assertEqual(page.read_text(encoding="utf-8"), rendered)

    def test_ensure_search_metadata_preserves_frontmatter_and_body(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            page = Path(temp_name) / "config.md"
            page.write_text(
                '---\ntitle: "Config"\nweight: 2\n---\n\n## Body\n',
                encoding="utf-8",
            )
            self.assertEqual(
                versioning.ensure_search_metadata(
                    page,
                    keywords=("gremlin.graph", "hugegraph.properties"),
                    boost=1.5,
                ),
                1,
            )
            rendered = page.read_text(encoding="utf-8")
            self.assertIn("search_keywords:\n  - gremlin.graph\n", rendered)
            self.assertIn("search_boost: 1.5\n---\n\n## Body\n", rendered)
            self.assertEqual(
                versioning.ensure_search_metadata(
                    page,
                    keywords=("changed",),
                    boost=9,
                ),
                0,
            )
            self.assertEqual(page.read_text(encoding="utf-8"), rendered)

    def test_ensure_search_excluded_is_fail_closed_and_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            page = Path(temp_name) / "cla.md"
            page.write_text(
                '---\ntitle: "Contributor Agreement"\n---\n\n## Body\n',
                encoding="utf-8",
            )
            self.assertEqual(versioning.ensure_search_excluded(page), 1)
            rendered = page.read_text(encoding="utf-8")
            self.assertIn("search_exclude: true\n---\n\n## Body\n", rendered)
            self.assertEqual(versioning.ensure_search_excluded(page), 0)
            self.assertEqual(page.read_text(encoding="utf-8"), rendered)

            page.write_text(
                '---\ntitle: "Contributor Agreement"\nsearch_exclude: false\n---\n',
                encoding="utf-8",
            )
            with self.assertRaises(SystemExit):
                versioning.ensure_search_excluded(page)

    def test_materialize_docs_navigation_adapts_historical_routes_and_groups(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            assembly = Path(temp_name)
            (assembly / "data").mkdir()
            shutil.copy2(
                versioning.ROOT / "data/docs_nav.json",
                assembly / "data/docs_nav.json",
            )
            routes = (
                "/docs/_nav/start",
                "/docs/_nav/components",
                "/docs/_nav/develop",
                "/docs/_nav/operate",
                "/docs/_nav/reference",
                "/docs/introduction/readme",
                "/docs/quickstart/toolchain",
                "/docs/quickstart/toolchain/hugegraph-loader",
                "/docs/quickstart/computing",
                "/docs/quickstart/computing/hugegraph-vermeer",
                "/docs/quickstart/computing/hugegraph-computer",
                "/docs/quickstart/computing/hugegraph-computer-config",
                "/docs/clients",
                "/docs/clients/gremlin-console",
                "/docs/config",
                "/docs/config/config-guide",
                "/docs/performance",
                "/docs/performance/api-preformance",
                "/docs/performance/api-preformance/hugegraph-api-0.2",
                "/docs/performance/hugegraph-benchmark-0.4.4",
                "/docs/performance/hugegraph-benchmark-0.5.6",
                "/docs/changelog",
                "/docs/changelog/hugegraph-1.5.0-release-notes",
            )
            for language in ("en", "cn"):
                for route in routes:
                    relative = route.removeprefix("/docs/")
                    path = assembly / f"content/{language}/docs/{relative}.md"
                    path.parent.mkdir(parents=True, exist_ok=True)
                    manual_link = (
                        f"manual_link: /{'cn/' if language == 'cn' else ''}docs/quickstart/\n"
                        if "/_nav/" in route
                        else ""
                    )
                    path.write_text(
                        f"---\ntitle: fixture\n{manual_link}---\n", encoding="utf-8"
                    )

            stats = versioning.materialize_docs_navigation(assembly, "1.7")
            self.assertEqual(stats["groups"], 5)
            # Native versions resolve manual_link inside their own site.
            self.assertEqual(stats["scopedLinks"], 0)
            self.assertGreater(stats["removed"], 0)
            nav = json.loads(
                (assembly / "data/docs_nav.json").read_text(encoding="utf-8")
            )
            self.assertEqual(
                [group["group"] for group in nav["sections"]],
                list(versioning.DOCS_NAV_GROUP_IDS),
            )
            all_pages = list(_walk_docs_nav_pages(nav["sections"]))
            self.assertIn("/docs/introduction/readme", all_pages)
            self.assertIn("/docs/performance/api-preformance", all_pages)
            self.assertIn("/docs/performance/hugegraph-benchmark-0.4.4", all_pages)
            self.assertIn("/docs/performance/hugegraph-benchmark-0.5.6", all_pages)
            self.assertNotIn(
                "/docs/performance/hugegraph-benchmark-0.5.6/hugegraph-benchmark-0.4.4",
                all_pages,
            )
            self.assertIn(
                "/docs/quickstart/computing/hugegraph-computer-config", all_pages
            )
            self.assertEqual(
                nav["children_by_url"]["/docs/quickstart/computing/"],
                [
                    "/docs/quickstart/computing/hugegraph-vermeer",
                    "/docs/quickstart/computing/hugegraph-computer",
                ],
            )
            self.assertEqual(
                nav["children_by_url"][
                    "/docs/quickstart/computing/hugegraph-computer/"
                ],
                ["/docs/quickstart/computing/hugegraph-computer-config"],
            )
            self.assertNotIn("/docs/introduction", all_pages)
            self.assertIn(
                "/docs/introduction/readme/",
                nav["active_path_by_url"],
            )
            original_digest = stats["treeSha256"]
            self.assertRegex(original_digest, r"^[0-9a-f]{64}$")
            moved = json.loads(json.dumps(nav["sections"]))
            moved[0]["children"].append(moved[1]["children"].pop())
            self.assertNotEqual(
                versioning.docs_navigation_tree_sha256(moved),
                original_digest,
            )
            self.assertEqual(
                nav["children_by_url"]["/docs/"],
                [f"/docs/_nav/{group}" for group in versioning.DOCS_NAV_GROUP_IDS],
            )
            self.assertIn(
                "manual_link: /cn/docs/quickstart/",
                (assembly / "content/cn/docs/_nav/start.md").read_text(
                    encoding="utf-8"
                ),
            )

    def test_legacy_wechat_images_ignore_historical_alt_text(self) -> None:
        source = (
            '<img src="https://github.com/apache/hugegraph-doc/blob/master/'
            'assets/images/wechat.png?raw=true" alt="QR png" width="300"/>'
            '\n<img width="200" alt="changed" src="https://raw.githubusercontent.com/'
            'apache/hugegraph-doc/master/assets/images/wechat.png">\n'
        )
        rendered, count = versioning.replace_legacy_wechat_images(source, "en")
        self.assertEqual(count, 2)
        self.assertIn(
            "![Apache HugeGraph WeChat QR Code](/images/docs/community/wechat.png)"
            '{width="300" height="94"}',
            rendered,
        )
        self.assertIn('{width="200" height="63"}', rendered)
        self.assertNotIn("github.com/apache/hugegraph-doc", rendered)
        self.assertNotIn("raw.githubusercontent.com", rendered)

    def test_historical_performance_routes_accept_source_and_migrated_states(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            summary = Path(temp_name) / "SUMMARY.md"
            historical = "\n".join(
                f"[route {index}](performance/api-preformance/{index})"
                for index in range(3)
            )
            summary.write_text(historical, encoding="utf-8")
            self.assertEqual(
                versioning.repair_historical_performance_routes(summary), 0
            )
            migrated = historical.replace(
                "performance/api-preformance", "performance/api-performance", 2
            )
            summary.write_text(migrated, encoding="utf-8")
            self.assertEqual(
                versioning.repair_historical_performance_routes(summary), 2
            )
            self.assertEqual(summary.read_text(encoding="utf-8"), historical)

    def test_historical_performance_routes_reject_unknown_shape(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            summary = Path(temp_name) / "SUMMARY.md"
            summary.write_text(
                "[route](performance/api-preformance/one)", encoding="utf-8"
            )
            with self.assertRaises(SystemExit):
                versioning.repair_historical_performance_routes(summary)

    def test_historical_server_heading_normalization_skips_fenced_code(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            page = Path(temp_name) / "hugegraph-server.md"
            page.write_text(
                '---\ntitle: "HugeGraph Server"\n---\n\n'
                "### 1 Overview\n"
                "#### 1.1 Install\n"
                "````shell\n"
                "# shell comment\n"
                "### rendered as example text\n"
                "```\n"
                "````\n"
                "~~~markdown\n"
                "##### another example\n"
                "~~~\n"
                "### 2 Run\n",
                encoding="utf-8",
            )
            self.assertEqual(versioning.normalize_historical_server_headings(page), 3)
            rendered = page.read_text(encoding="utf-8")
            self.assertIn("## 1 Overview\n### 1.1 Install\n", rendered)
            self.assertIn("# shell comment\n### rendered as example text\n", rendered)
            self.assertIn("~~~markdown\n##### another example\n~~~\n", rendered)
            self.assertTrue(rendered.endswith("## 2 Run\n"))
            self.assertEqual(versioning.normalize_historical_server_headings(page), 0)
            self.assertEqual(page.read_text(encoding="utf-8"), rendered)

    def test_historical_server_heading_normalization_rejects_skips(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            page = Path(temp_name) / "hugegraph-server.md"
            page.write_text("### Overview\n##### Skipped child\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                versioning.normalize_historical_server_headings(page)

    def test_exact_legacy_content_fixes_cover_every_bound_mapping(self) -> None:
        for version, fixes in versioning.LEGACY_EXACT_CONTENT_FIXES.items():
            with (
                self.subTest(version=version),
                tempfile.TemporaryDirectory() as temp_name,
            ):
                assembly = Path(temp_name)
                fixtures: dict[Path, list[str]] = {}
                for language, relative, old, _, expected_count in fixes:
                    path = assembly / "content" / language / relative
                    fixtures.setdefault(path, []).extend([old] * expected_count)
                for path, source in fixtures.items():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text("\n".join(source), encoding="utf-8")

                self.assertEqual(
                    versioning.apply_exact_legacy_content_fixes(assembly, version),
                    sum(fix[4] for fix in fixes),
                )
                for language, relative, old, new, expected_count in fixes:
                    rendered = (assembly / "content" / language / relative).read_text(
                        encoding="utf-8"
                    )
                    self.assertNotIn(old, rendered)
                    self.assertEqual(rendered.count(new), expected_count)

    def test_exact_legacy_content_fixes_fail_closed_on_count_drift(self) -> None:
        language, relative, old, _, _ = versioning.LEGACY_EXACT_CONTENT_FIXES["1.5"][0]
        for source in ("no expected anchor", f"{old}\n{old}"):
            with (
                self.subTest(matches=source.count(old)),
                tempfile.TemporaryDirectory() as temp_name,
            ):
                assembly = Path(temp_name)
                path = assembly / "content" / language / relative
                path.parent.mkdir(parents=True)
                path.write_text(source, encoding="utf-8")
                with self.assertRaises(SystemExit):
                    versioning.apply_exact_legacy_content_fixes(assembly, "1.5")

    def test_exact_legacy_content_fixes_accept_already_normalized_content(self) -> None:
        language, relative, _, new, expected_count = (
            versioning.LEGACY_EXACT_CONTENT_FIXES["1.7"][0]
        )
        with tempfile.TemporaryDirectory() as temp_name:
            assembly = Path(temp_name)
            path = assembly / "content" / language / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            source = "\n".join([new] * expected_count) + "\n"
            path.write_text(source, encoding="utf-8")

            self.assertEqual(
                versioning.apply_exact_legacy_content_fixes(assembly, "1.7"),
                0,
            )
            self.assertEqual(path.read_text(encoding="utf-8"), source)

    def test_17_exact_fixes_exclude_updated_server_page(self) -> None:
        server_path = "docs/quickstart/hugegraph/hugegraph-server.md"
        self.assertNotIn(
            server_path,
            {
                relative
                for _, relative, _, _, _ in versioning.LEGACY_EXACT_CONTENT_FIXES["1.7"]
            },
        )

    def test_legacy_adapter_normalizes_server_headings_for_all_archives(
        self,
    ) -> None:
        for version in ("1.7", "1.5"):
            with (
                self.subTest(version=version),
                tempfile.TemporaryDirectory() as temp_name,
            ):
                assembly = Path(temp_name)
                for language in ("en", "cn"):
                    docs = assembly / f"content/{language}/docs"
                    server = docs / "quickstart/hugegraph/hugegraph-server.md"
                    server.parent.mkdir(parents=True)
                    server.write_text(
                        "### 1 Server\n#### 1.1 Start\n"
                        "```shell\n# keep this comment\n```\n",
                        encoding="utf-8",
                    )
                    summary = docs / "SUMMARY.md"
                    summary.write_text(
                        "\n".join(
                            f"[route {index}](performance/"
                            + ("api-performance" if index < 2 else "api-preformance")
                            + f"/{index})"
                            for index in range(3)
                        ),
                        encoding="utf-8",
                    )

                exact_fixtures: dict[Path, list[str]] = {}
                for (
                    language,
                    relative,
                    old,
                    _,
                    expected_count,
                ) in versioning.LEGACY_EXACT_CONTENT_FIXES[version]:
                    path = assembly / "content" / language / relative
                    exact_fixtures.setdefault(path, []).extend([old] * expected_count)
                for path, source in exact_fixtures.items():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    existing = path.read_text(encoding="utf-8") if path.exists() else ""
                    path.write_text(
                        existing + "\n" + "\n".join(source) + "\n",
                        encoding="utf-8",
                    )

                with (
                    mock.patch.object(versioning, "ensure_frontmatter", return_value=0),
                    mock.patch.object(
                        versioning, "ensure_search_excluded", return_value=0
                    ),
                    mock.patch.object(
                        versioning, "ensure_search_metadata", return_value=0
                    ),
                ):
                    versioning.apply_known_legacy_fixes(assembly, version)

                for language in ("en", "cn"):
                    docs = assembly / f"content/{language}/docs"
                    server = (
                        docs / "quickstart/hugegraph/hugegraph-server.md"
                    ).read_text(encoding="utf-8")
                    self.assertTrue(server.startswith("## 1 Server\n### 1.1 Start\n"))
                    self.assertIn("```shell\n# keep this comment\n```\n", server)
                    summary = (docs / "SUMMARY.md").read_text(encoding="utf-8")
                    self.assertNotIn("performance/api-performance", summary)
                    self.assertEqual(summary.count("performance/api-preformance"), 3)

    def test_historical_catalog_wide_tables_preserve_quotes_fences_and_attributes(self) -> None:
        table = "| config option | default value | description |\n|---|---|---|\n| gremlin.graph | value | detail |\n"
        ordinary = "| Name | Description |\n|---|---|\n| Simple | ordinary table |\n"
        quoted = "".join("> " + line for line in table.splitlines(keepends=True)).replace("> | gremlin", ">| gremlin")
        fenced = "```markdown\n" + table + "```\n\n" + "> ~~~markdown\n" + quoted + "> ~~~\n"
        existing = '{#catalog .existing data-label="preserve } here"}\n'
        source = table + existing + "\n" + quoted + "\n" + ordinary + "\n" + fenced
        with tempfile.TemporaryDirectory() as temporary:
            page = Path(temporary) / "config-option.md"
            page.write_text(source, encoding="utf-8")
            self.assertEqual(versioning.ensure_legacy_config_tables_wide(page), 2)
            rendered = page.read_text(encoding="utf-8")
            self.assertIn('{#catalog .existing data-label="preserve } here" .td-table--wide}\n', rendered)
            self.assertIn(quoted + "> {.td-table--wide}\n", rendered)
            self.assertIn(ordinary, rendered)
            self.assertIn(fenced, rendered)
            self.assertEqual(versioning.ensure_legacy_config_tables_wide(page), 0)
            self.assertEqual(page.read_text(encoding="utf-8"), rendered)

    def test_historical_catalog_preserves_indented_code_examples(self) -> None:
        table = "| config option | default value | description |\n|---|---|---|\n| key | value | detail |\n"
        examples = "".join("    " + line for line in table.splitlines(keepends=True))
        examples += "\n" + "".join(">     " + line for line in table.splitlines(keepends=True))
        # An indented backtick is literal code, not a new fence that hides the
        # next real table. Conversely an over-indented closer stays in its fence.
        examples += "\n    ```literal\n\n"
        fenced = "```markdown\n    ```\n" + table + "```\n\n"
        for prefix in ("", "   ", "> ", ">    "):
            with self.subTest(prefix=prefix), tempfile.TemporaryDirectory() as temporary:
                page = Path(temporary) / "config-option.md"
                real_table = "".join(prefix + line for line in table.splitlines(keepends=True))
                page.write_text(examples + fenced + real_table, encoding="utf-8")
                self.assertEqual(versioning.ensure_legacy_config_tables_wide(page), 1)
                expected = examples + fenced + real_table + prefix + "{.td-table--wide}\n"
                self.assertEqual(page.read_text(encoding="utf-8"), expected)
                self.assertEqual(versioning.ensure_legacy_config_tables_wide(page), 0)
                self.assertEqual(page.read_text(encoding="utf-8"), expected)

    def test_historical_catalog_preserves_already_wide_attributes(self) -> None:
        source = (
            "| config option | default value | description |\n|---|---|---|\n| key | value | detail |\n"
            '{#catalog class="td-table--wide other"}\n'
        )
        with tempfile.TemporaryDirectory() as temporary:
            page = Path(temporary) / "config-option.md"
            page.write_text(source, encoding="utf-8")
            self.assertEqual(versioning.ensure_legacy_config_tables_wide(page), 0)
            self.assertEqual(page.read_text(encoding="utf-8"), source)

    def test_historical_config_option_marks_only_the_rocksdb_key_table(self) -> None:
        key_row = "rocksdb.use_direct_io_for_flush_and_compaction"
        other_table = (
            "| config option | default value | description |\n|---|---|---|\n"
            "| gremlin.graph | graph.yaml | Graph config file. |\n"
            "{#other .td-table--wide data-label=\"keep } here\"}\n"
        )
        key_table = (
            "| config option | default value | description |\n|---|---|---|\n"
            f"| {key_row} | false | RocksDB option. |\n"
            '{#rocksdb class="td-table--wide authored" data-label="preserve } here"}\n'
        )

        with tempfile.TemporaryDirectory() as temporary:
            page = Path(temporary) / "config-option.md"
            source = other_table + "\n" + key_table
            page.write_text(source, encoding="utf-8")

            self.assertEqual(
                versioning.ensure_legacy_config_tables_wide(
                    page, config_key_row=key_row
                ),
                1,
            )
            rendered = page.read_text(encoding="utf-8")
            self.assertIn('{#other .td-table--wide data-label="keep } here"}\n', rendered)
            self.assertIn(
                '{#rocksdb class="td-table--wide authored" '
                'data-label="preserve } here" .hg-config-keys}\n',
                rendered,
            )
            self.assertEqual(
                versioning.ensure_legacy_config_tables_wide(
                    page, config_key_row=key_row
                ),
                0,
            )
            self.assertEqual(page.read_text(encoding="utf-8"), rendered)

    def test_historical_adapter_adds_rocksdb_key_class_only_to_archive(self) -> None:
        key_row = "rocksdb.use_direct_io_for_flush_and_compaction"
        table = (
            "| config option | default value | description |\n|---|---|---|\n"
            "| gremlin.graph | graph.yaml | Graph config file. |\n"
            "\n"
            "| config option | default value | description |\n|---|---|---|\n"
            f"| {key_row} | false | RocksDB option. |\n"
        )
        for version in ("1.3", "latest"):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as temporary:
                assembly = Path(temporary)
                pages = []
                for language in ("en", "cn"):
                    page = assembly / f"content/{language}/docs/config/config-option.md"
                    page.parent.mkdir(parents=True, exist_ok=True)
                    page.write_text(table, encoding="utf-8")
                    pages.append(page)

                with (
                    mock.patch.object(versioning, "apply_exact_legacy_content_fixes", return_value=4),
                    mock.patch.object(versioning, "ensure_search_metadata", return_value=0),
                    mock.patch.object(versioning, "normalize_historical_server_headings", return_value=0),
                    mock.patch.object(versioning, "first_existing_path", return_value=assembly / "server.md"),
                ):
                    versioning.apply_known_legacy_fixes(assembly, version)

                for page in pages:
                    rendered = page.read_text(encoding="utf-8")
                    if version == "latest":
                        self.assertEqual(rendered, table)
                    else:
                        self.assertEqual(rendered.count(".hg-config-keys"), 1)
                        self.assertIn("{.td-table--wide .hg-config-keys}\n", rendered)
                        self.assertIn("{.td-table--wide}\n", rendered)

    def test_known_legacy_catalog_adapter_is_bound_to_versions_languages_and_paths(self) -> None:
        source = (
            "---\ntitle: Config\n---\n"
            "| config option | default value | description |\n|---|---|---|\n| gremlin.graph | value | detail |\n"
            "\n" + "[legacy](/en/docs/)\n" * 4
        )
        for version in ("1.7", "1.5", "1.3", "1.0", "latest", "2.0"):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as temporary:
                assembly = Path(temporary)
                for language in ("en", "cn"):
                    for name in ("config-option.md", "config-computer.md", "unrelated.md"):
                        page = assembly / f"content/{language}/docs/config/{name}"
                        page.parent.mkdir(parents=True, exist_ok=True)
                        page.write_text(source, encoding="utf-8")
                with (
                    mock.patch.object(versioning, "apply_exact_legacy_content_fixes", return_value=0),
                    mock.patch.object(versioning, "repair_historical_performance_routes", return_value=0),
                    mock.patch.object(versioning, "normalize_historical_server_headings", return_value=0),
                    mock.patch.object(versioning, "first_existing_path", return_value=assembly / "server.md"),
                ):
                    versioning.apply_known_legacy_fixes(assembly, version)
                for language in ("en", "cn"):
                    for name in ("config-option.md", "config-computer.md", "unrelated.md"):
                        page = assembly / f"content/{language}/docs/config/{name}"
                        expected = version in {"1.7", "1.5", "1.3", "1.0"} and name != "unrelated.md"
                        self.assertEqual("{.td-table--wide}" in page.read_text(encoding="utf-8"), expected)
                        if version in {"latest", "2.0"}:
                            self.assertEqual(page.read_text(encoding="utf-8"), source)

    def test_frozen_reference_catalog_headers_and_path_guards(self) -> None:
        def table(header, key="long_configuration_name"):
            return ("| " + " | ".join(header) + " |\n|" + "---|" * len(header)
                    + "\n| " + " | ".join([key] + ["value"] * (len(header) - 1)) + " |\n")

        for version in ("1.7", "1.5", "1.3", "1.0", "latest"):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as temporary:
                assembly = Path(temporary)
                fixtures = []
                for language in ("en", "cn"):
                    chinese = language == "cn"
                    fields = (("名称", "是否必填", "类型", "默认值", "取值范围", "说明"),) * 2 if chinese else (
                        ("Name", "Required", "Type", "Default", "Range/Note", "Description"),
                        ("Name", "Required", "Type", "Range/Note", "Description"),
                    )
                    hubble = ("配置项", "默认值", "说明") if chinese else ("Configuration Item", "Default Value", "Description")
                    api = ("用途", "API 地址", "密钥", "模型", "最大 token 默认值") if chinese else (
                        "Purpose", "API base", "Key", "Model", "Default maximum tokens")
                    host = ("用途", "主机", "端口", "模型") if chinese else ("Purpose", "Host", "Port", "Model")
                    environment = ("变量", "必填", "默认值", "描述") if chinese else ("Variable", "Required", "Default", "Description")
                    tools = ("全局变量", "环境变量", "示例") if chinese or version == "1.0" else (
                        "Global Variable", "Environment Variable", "Example")
                    loader = ("参数", "默认值", "是否必传", "描述信息") if chinese else (
                        "Parameter", "Default value", "Required or not", "Description")
                    cases = [
                        ("quickstart/toolchain/hugegraph-tools.md", (tools,), 1, True),
                        ("quickstart/toolchain/hugegraph-loader.md", (loader,), 1, True),
                        ("clients/restful-api/graphspace.md", fields, 2, False),
                        ("quickstart/toolchain/hugegraph-hubble.md", (hubble,), 1, False),
                        ("quickstart/hugegraph-ai/config-reference.md", (api, api, host), 3, False),
                        ("quickstart/hugegraph/hugegraph-pd.md", (environment,), 1, False),
                        ("quickstart/hugegraph/hugegraph-hstore.md", (environment,), 1, False),
                        ("unrelated.md", (tools, loader, *fields, hubble, api, host, environment), 0, False),
                    ]
                    for relative, headers, count, all_archives in cases:
                        source = "---\ntitle: Reference\n---\n\n"
                        source += "\n".join(table(header, "gremlin.vertex_degree_limit") for header in headers)
                        # Same-header Spark table, ordinary/JDBC examples, and fenced
                        # demonstrations must retain their original native layout.
                        if relative.endswith("hugegraph-hubble.md"):
                            source += "\n" + table(hubble, "spark.master")
                        source += "\n" + table(("Node", "Fixed value or common value"))
                        source += "\n```markdown\n" + table(headers[0], "gremlin.vertex_degree_limit") + "```\n"
                        source += "\n" + "[legacy](/en/docs/)\n" * 4
                        page = assembly / f"content/{language}/docs/{relative}"
                        page.parent.mkdir(parents=True, exist_ok=True)
                        page.write_text(source, encoding="utf-8")
                        expected = count if version != "latest" and (all_archives or version == "1.7") else 0
                        fixtures.append((page, source, headers, expected))
                with (
                    mock.patch.object(versioning, "apply_exact_legacy_content_fixes", return_value=0),
                    mock.patch.object(versioning, "repair_historical_performance_routes", return_value=0),
                    mock.patch.object(versioning, "normalize_historical_server_headings", return_value=0),
                    mock.patch.object(versioning, "first_existing_path", return_value=assembly / "server.md"),
                ):
                    versioning.apply_known_legacy_fixes(assembly, version)
                for page, source, headers, expected in fixtures:
                    rendered = page.read_text(encoding="utf-8")
                    self.assertEqual(rendered.count("{.td-table--wide}"), expected, str(page))
                    self.assertIn(table(("Node", "Fixed value or common value")), rendered)
                    self.assertIn("```markdown\n" + table(headers[0], "gremlin.vertex_degree_limit") + "```\n", rendered)
                    if expected:
                        required_row = "gremlin.vertex_degree_limit" if page.name == "hugegraph-hubble.md" else None
                        self.assertEqual(versioning.ensure_legacy_config_tables_wide(page, headers, required_row), 0)
                        self.assertEqual(page.read_text(encoding="utf-8"), rendered)
                    if version == "latest":
                        self.assertEqual(rendered, source)

    def test_maps_known_historical_routes(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            assembly = Path(temp_name)
            for language in ("en", "cn"):
                _write_page(assembly, f"content/{language}/docs/_index.md", "---\ntitle: Docs\n---\n")
            page = _write_page(
                assembly,
                "content/en/docs/guide.md",
                "---\ntitle: Guide\n---\n"
                "[Loader](/docs/quickstart/hugegraph-loader#usage)\n"
                "[Intro](/docs/introduction)\n",
            )
            self.assertEqual(versioning.normalize_historical_links(assembly, "1.5"), 2)
            self.assertEqual(
                page.read_text(encoding="utf-8"),
                "---\ntitle: Guide\n---\n"
                "[Loader](/docs/quickstart/toolchain/hugegraph-loader/#usage)\n"
                "[Intro](/docs/introduction/readme/)\n",
            )
            page.write_text("[Intro](/docs/introduction)\n", encoding="utf-8")
            # The introduction route moved only in 1.5.
            self.assertEqual(versioning.normalize_historical_links(assembly, "1.7"), 0)
            self.assertEqual(
                page.read_text(encoding="utf-8"), "[Intro](/docs/introduction)\n"
            )

    def test_historical_links_resolve_inside_their_release(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            assembly = Path(temp_name)
            front = "---\ntitle: fixture\n---\n"
            for relative in (
                "content/en/docs/_index.md",
                "content/en/docs/config.md",
                "content/en/docs/changelog/_index.md",
                "content/cn/docs/_index.md",
                "content/cn/docs/config.md",
                "content/cn/docs/changelog/_index.md",
                "content/cn/docs/changelog/hugegraph-0.11.2-release-notes.md",
            ):
                _write_page(assembly, relative, front)
            _write_page(
                assembly,
                "content/en/docs/moved.md",
                "---\ntitle: moved\naliases:\n  - /docs/old-config/\n---\n",
            )
            page = _write_page(
                assembly,
                "content/en/docs/download.md",
                front
                + "[a](https://hugegraph.apache.org/docs/config/#backend)\n"
                + "[b](/docs/changelog/hugegraph-0.11.2-release-notes)\n"
                + "[c](/docs/changelog/hugegraph-0.9.0-release-notes)\n"
                + "[d](/docs/missing/)\n"
                + "[e](/docs/old-config/)\n"
                + '<a href="https://hugegraph.apache.org/cn/docs/config/">cn</a>\n'
                + "[f](https://hugegraph.apache.org/blog/)\n",
            )
            self.assertEqual(versioning.normalize_historical_links(assembly, "1.3"), 4)
            self.assertEqual(
                page.read_text(encoding="utf-8"),
                front
                # Production URLs become root-relative so Hugo resolves them
                # inside the same version.
                + "[a](/docs/config/#backend)\n"
                # A missing English page falls back to its Chinese counterpart.
                + "[b](/cn/docs/changelog/hugegraph-0.11.2-release-notes/)\n"
                # Unpublished 0.x release notes fall back to the changelog.
                + "[c](/docs/changelog/)\n"
                # Unresolvable root-relative links stay for Hugo to report.
                + "[d](/docs/missing/)\n"
                # Front-matter aliases count as published routes.
                + "[e](/docs/old-config/)\n"
                + '<a href="/cn/docs/config/">cn</a>\n'
                # Only Docs destinations are rewritten.
                + "[f](https://hugegraph.apache.org/blog/)\n",
            )
            # The repair is idempotent.
            self.assertEqual(versioning.normalize_historical_links(assembly, "1.3"), 0)

    def test_rejects_artifact_from_unexpected_sha(self) -> None:
        expected = {
            "id": "1.7",
            "name": "1.7",
            "ref": "release-1.7.0",
            "publishPath": "1.7",
            "legacyPublishPath": "versions/1.7",
            "archived": True,
            "githubBranch": "release-1.7.0",
            "sha": "a" * 40,
        }
        versioning.require_metadata_matches(expected, dict(expected), Path(".stage.json"))
        for field, value in (("sha", "b" * 40), ("legacyPublishPath", None)):
            with self.subTest(field=field):
                actual = dict(expected)
                actual[field] = value
                with self.assertRaises(SystemExit):
                    versioning.require_metadata_matches(expected, actual, Path(".stage.json"))

    def test_rejects_active_and_ambiguous_url_schemes(self) -> None:
        for value in (
            "javascript:alert(1)",
            "data:text/html,test",
            "file:///etc/passwd",
            "ftp://example.org/file",
            "//example.org/path",
            "https:///docs/introduction/",
            "https:////docs/introduction/",
            "http:docs/introduction/",
            "/docs/introduction/\t",
        ):
            with self.subTest(value=value), self.assertRaises(SystemExit):
                versioning.require_safe_url_scheme(value, "fixture.html")
        self.assertFalse(versioning.require_safe_url_scheme("mailto:dev@x.org", "x"))
        self.assertFalse(versioning.require_safe_url_scheme("tel:+1", "x"))
        self.assertTrue(versioning.require_safe_url_scheme("/docs/", "x"))

    def test_document_parser_captures_active_navigation_urls(self) -> None:
        parser = versioning.DocumentParser()
        parser.feed(
            '<form action="/submit">'
            '<button formaction="/button-submit">go</button>'
            '<input formaction="/input-submit">'
            "</form>"
            '<object data="/payload"></object>'
            '<area href="/map">'
            '<svg><use href="/sprite.svg#icon"></use>'
            '<use xlink:href="/legacy.svg#icon"></use>'
            '<image xlink:href="/legacy-image.svg"></image>'
            '<a xlink:href="/legacy-link">legacy</a></svg>'
            '<img srcset="/one.png 1x, /two.png 2x">'
            '<link imagesrcset="/three.png 400w, /four.png 800w">'
            '<button data-td-action-url="/action">action</button>'
            '<div data-td-body-src="/offline-search-body.en.hash.json"></div>'
        )
        self.assertEqual(
            parser.urls,
            [
                ("action", "/submit"),
                ("formaction", "/button-submit"),
                ("formaction", "/input-submit"),
                ("data", "/payload"),
                ("href", "/map"),
                ("href", "/sprite.svg#icon"),
                ("xlink:href", "/legacy.svg#icon"),
                ("xlink:href", "/legacy-image.svg"),
                ("xlink:href", "/legacy-link"),
                ("srcset", "/one.png"),
                ("srcset", "/two.png"),
                ("imagesrcset", "/three.png"),
                ("imagesrcset", "/four.png"),
                ("data-td-action-url", "/action"),
                ("data-td-body-src", "/offline-search-body.en.hash.json"),
            ],
        )

    def test_rejects_resolved_manifest_drift(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            manifest = json.loads(
                (versioning.ROOT / "versions.json").read_text(encoding="utf-8")
            )
            for entry in manifest["versions"]:
                entry["sha"] = "a" * 40
            manifest["versions"][1]["name"] = "unexpected"
            path = Path(temp_name) / "resolved.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(SystemExit):
                versioning.load_resolved_manifest(path)
            manifest = json.loads(
                (versioning.ROOT / "versions.json").read_text(encoding="utf-8")
            )
            for entry in manifest["versions"]:
                entry["sha"] = "a" * 40
            manifest["versions"].pop()
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "version order"):
                versioning.load_resolved_manifest(path)

    def test_canonical_target_reuses_parsed_page(self) -> None:
        archived = {"publishPath": "1.7"}
        latest = {"publishPath": ""}
        for entry, prefix in ((archived, "1.7/"), (latest, "")):
            for target, expected in (
                ("cn/docs/guide/", "cn/docs/guide/"),
                ("docs/", "docs/"),
                ("about/", None),
            ):
                with self.subTest(prefix=prefix, target=target):
                    text = f'<link rel="canonical" href="{ORIGIN}{prefix}{target}">'
                    document = versioning.DocumentParser()
                    document.feed(text)
                    with mock.patch.object(
                        versioning.DocumentParser,
                        "feed",
                        side_effect=AssertionError("reparsed"),
                    ):
                        self.assertEqual(
                            versioning._canonical_docs_target(document, entry), expected
                        )

    def test_output_cleanup_is_limited_to_temporary_descendants(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            output = temp / "output"
            output.mkdir()
            (output / "stale").write_text("stale", encoding="utf-8")
            self.assertEqual(
                versioning.prepare_output_directory(output, "fixture"),
                output.resolve(),
            )
            self.assertFalse(output.exists())
            symlink = temp / "symlink"
            symlink.symlink_to(temp, target_is_directory=True)
            with self.assertRaises(SystemExit):
                versioning.prepare_output_directory(symlink, "fixture")
        with self.assertRaises(SystemExit):
            versioning.prepare_output_directory(versioning.ROOT, "fixture")
        with self.assertRaises(SystemExit):
            versioning.prepare_output_directory(versioning.ROOT.parent, "fixture")
        checkout_child = versioning.ROOT / ".test-output-must-not-be-deleted"
        checkout_child.mkdir(exist_ok=True)
        try:
            with self.assertRaises(SystemExit):
                versioning.prepare_output_directory(checkout_child, "fixture")
            self.assertTrue(checkout_child.is_dir())
        finally:
            checkout_child.rmdir()

    def test_output_cleanup_rejects_sibling_checkout_marker(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            sibling = Path(temp_name) / "sibling-worktree"
            sibling.mkdir()
            (sibling / ".git").write_text(
                "gitdir: /tmp/fixture.git/worktrees/sibling\n",
                encoding="utf-8",
            )
            with (
                mock.patch.object(versioning.shutil, "rmtree") as remove,
                self.assertRaisesRegex(SystemExit, "Git checkout"),
            ):
                versioning.prepare_output_directory(sibling, "fixture")
            remove.assert_not_called()

    def test_output_cleanup_rejects_existing_parent_symlink_before_resolve(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            target = temp / "target"
            target.mkdir()
            linked_parent = temp / "linked-parent"
            linked_parent.symlink_to(target, target_is_directory=True)
            output = linked_parent / "output"
            output.mkdir()
            sentinel = output / "sentinel"
            sentinel.write_text("keep", encoding="utf-8")

            with self.assertRaisesRegex(SystemExit, "symbolic link"):
                versioning.prepare_output_directory(output, "fixture")

            self.assertEqual(sentinel.read_text(encoding="utf-8"), "keep")
            self.assertTrue(output.is_dir())

    def test_output_cleanup_rejects_symlinked_runner_temp_before_resolve(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            target = temp / "target"
            output = target / "output"
            output.mkdir(parents=True)
            sentinel = output / "sentinel"
            sentinel.write_text("keep", encoding="utf-8")
            runner_temp = temp / "runner-temp"
            runner_temp.symlink_to(target, target_is_directory=True)

            with (
                mock.patch.dict(
                    versioning.os.environ,
                    {"RUNNER_TEMP": str(runner_temp)},
                ),
                self.assertRaisesRegex(SystemExit, "symbolic link"),
            ):
                versioning.prepare_output_directory(
                    runner_temp / "output",
                    "fixture",
                )

            self.assertEqual(sentinel.read_text(encoding="utf-8"), "keep")
            self.assertTrue(output.is_dir())

    def test_output_cleanup_rejects_symlink_above_runner_temp_before_resolve(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            target = temp / "target"
            runner_temp_target = target / "runner-temp"
            output = runner_temp_target / "output"
            output.mkdir(parents=True)
            sentinel = output / "sentinel"
            sentinel.write_text("keep", encoding="utf-8")
            linked_parent = temp / "linked-parent"
            linked_parent.symlink_to(target, target_is_directory=True)
            runner_temp = linked_parent / "runner-temp"

            with (
                mock.patch.dict(
                    versioning.os.environ,
                    {"RUNNER_TEMP": str(runner_temp)},
                ),
                self.assertRaisesRegex(SystemExit, "symbolic link"),
            ):
                versioning.prepare_output_directory(
                    runner_temp / "output",
                    "fixture",
                )

            self.assertEqual(sentinel.read_text(encoding="utf-8"), "keep")
            self.assertTrue(output.is_dir())

    def test_output_cleanup_accepts_real_runner_temp_below_tmp_alias(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory(dir="/tmp") as temp_name:
            runner_temp = Path(temp_name) / "runner-temp"
            output = runner_temp / "output"
            output.mkdir(parents=True)
            (output / "stale").write_text("remove", encoding="utf-8")

            with mock.patch.dict(
                versioning.os.environ,
                {"RUNNER_TEMP": str(runner_temp)},
            ):
                self.assertEqual(
                    versioning.prepare_output_directory(output, "fixture"),
                    output.resolve(),
                )

            self.assertFalse(output.exists())

    def test_output_cleanup_rejects_registered_sibling_worktree(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            sibling = Path(temp_name) / "registered-sibling"
            sibling.mkdir()
            with (
                mock.patch.object(
                    versioning,
                    "registered_worktree_roots",
                    return_value=(versioning.ROOT.resolve(), sibling.resolve()),
                ),
                mock.patch.object(versioning.shutil, "rmtree") as remove,
                self.assertRaisesRegex(SystemExit, "Git checkout"),
            ):
                versioning.prepare_output_directory(sibling, "fixture")
            remove.assert_not_called()

    def test_output_cleanup_fails_closed_when_worktrees_cannot_be_enumerated(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            output = Path(temp_name) / "output"
            output.mkdir()
            with (
                mock.patch.object(
                    versioning,
                    "registered_worktree_roots",
                    side_effect=SystemExit("cannot enumerate protected Git worktrees"),
                ),
                mock.patch.object(versioning.shutil, "rmtree") as remove,
                self.assertRaisesRegex(SystemExit, "cannot enumerate"),
            ):
                versioning.prepare_output_directory(output, "fixture")
            remove.assert_not_called()

    def test_version_routes_generate_canonical_pages_and_known_equivalents(
        self,
    ) -> None:
        def page(root: Path, relative: str, *, redirect: str | None = None) -> None:
            target = root / relative / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            refresh = (
                f'<meta http-equiv="refresh" content="0; url={redirect}">'
                if redirect
                else ""
            )
            target.write_text(f"<html><head>{refresh}</head></html>", encoding="utf-8")

        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            roots = {}
            manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
            version_ids = [entry["id"] for entry in manifest["versions"]]
            for version in version_ids:
                roots[version] = temp / version
                page(roots[version], "docs")
                page(roots[version], "cn/docs")
                spelling = (
                    "api-performance" if version == "latest" else "api-preformance"
                )
                page(roots[version], f"docs/performance/{spelling}")
            page(roots["latest"], "docs/introduction")
            page(roots["latest"], "cn/docs/introduction")
            page(
                roots["latest"],
                "docs/introduction/readme",
                redirect="/docs/introduction/",
            )
            page(
                roots["latest"],
                "cn/docs/introduction/readme",
                redirect="/cn/docs/introduction/",
            )
            for version in ("1.7", "1.5", "1.3", "1.0"):
                page(roots[version], "docs/introduction/readme")
                page(roots[version], "cn/docs/introduction/readme")

            routes = versioning.generate_version_routes(roots, manifest)

            self.assertEqual(routes["versions"], version_ids)
            self.assertEqual(
                routes["equivalents"],
                [
                    ["cn:introduction", "cn:introduction/readme"],
                    ["en:introduction", "en:introduction/readme"],
                ],
            )
            self.assertEqual(
                routes["pages"]["en:performance/api-performance"]["latest"],
                "docs/performance/api-performance/",
            )
            self.assertEqual(
                routes["pages"]["en:performance/api-performance"]["1.7"],
                "docs/performance/api-preformance/",
            )
            self.assertEqual(
                routes["pages"]["en:introduction/readme"]["1.5"],
                "docs/introduction/readme/",
            )
            self.assertIsNone(routes["pages"]["en:introduction"]["1.5"])
            self.assertEqual(
                routes["pages"]["en:introduction/readme"]["1.7"],
                "docs/introduction/readme/",
            )
            self.assertEqual(
                routes["pages"]["en:introduction/readme"]["1.3"],
                "docs/introduction/readme/",
            )
            versioning.validate_version_routes(routes, manifest)

    def test_version_switch_resolves_unique_equivalent_logical_page(self) -> None:
        manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
        entries = manifest["versions"]
        by_id = {entry["id"]: entry for entry in entries}
        routes = json.loads(
            (versioning.ROOT / "data/version_routes.json").read_text(
                encoding="utf-8"
            )
        )
        with tempfile.TemporaryDirectory() as temp_name:
            site = Path(temp_name)
            for language, prefix in (("en", ""), ("cn", "cn/")):
                with self.subTest(language=language, direction="latest-to-history"):
                    options = versioning.native_version_switch_options(
                        entries,
                        routes,
                        by_id["latest"],
                        f"{prefix}docs/introduction/",
                        f"{prefix}docs/introduction/",
                        site,
                    )
                    for version in ("1.5", "1.3", "1.0"):
                        option = next(item for item in options if item["id"] == version)
                        self.assertEqual(
                            option["url"],
                            f"/{version}/{prefix}docs/introduction/readme/",
                        )
                        self.assertTrue(option["equivalent"])
                        self.assertFalse(option["fallback"])

                with self.subTest(language=language, direction="history-to-latest"):
                    options = versioning.native_version_switch_options(
                        entries,
                        routes,
                        by_id["1.7"],
                        f"{prefix}docs/introduction/readme/",
                        f"{prefix}docs/introduction/readme/",
                        site,
                    )
                    latest = next(item for item in options if item["id"] == "latest")
                    self.assertEqual(latest["url"], f"/{prefix}docs/introduction/")
                    self.assertTrue(latest["equivalent"])
                    self.assertFalse(latest["fallback"])
                    active = next(item for item in options if item["active"])
                    self.assertEqual(active["id"], "1.7")

                with self.subTest(language=language, direction="direct-wins"):
                    options = versioning.native_version_switch_options(
                        entries,
                        routes,
                        by_id["1.7"],
                        f"{prefix}docs/introduction/",
                        f"{prefix}docs/introduction/",
                        site,
                    )
                    latest = next(item for item in options if item["id"] == "latest")
                    self.assertEqual(latest["url"], f"/{prefix}docs/introduction/")
                    self.assertTrue(latest["equivalent"])
                    self.assertFalse(latest["fallback"])
            with self.assertRaisesRegex(SystemExit, "absent from route-map"):
                versioning.native_version_switch_options(
                    entries, routes, by_id["latest"], "docs/nowhere/", "docs/nowhere/", site
                )

    def test_native_version_switch_covers_docs_homes_errors_and_pages(self) -> None:
        entries = [
            {"id": "latest", "name": "latest", "publishPath": "", "archived": False},
            {"id": "1.7", "name": "1.7", "publishPath": "1.7", "archived": True},
        ]
        latest, archived = entries
        routes = {
            "pages": {
                "en:guide": {"latest": "docs/guide/", "1.7": "docs/guide/"},
                "en:new": {"latest": "docs/new/", "1.7": None},
                "cn:new": {"latest": "cn/docs/new/", "1.7": None},
            },
            "equivalents": [],
        }

        def summary(options):
            return [
                (item["id"], item["url"], item["equivalent"], item["fallback"], item["active"])
                for item in options
            ]

        with tempfile.TemporaryDirectory() as temp_name:
            site = Path(temp_name)
            _write_page(site, "blog/index.html")
            _write_page(site, "tags/index.html")
            _write_page(site, "1.7/tags/index.html")
            _write_page(
                site,
                "1.7/moved/index.html",
                '<meta http-equiv="refresh" content="0; url=/1.7/docs/">',
            )
            _write_page(site, "moved/index.html")
            cases = {
                "docs equivalent": (
                    latest, "docs/guide/", "docs/guide/",
                    [("latest", "/docs/guide/", True, False, True),
                     ("1.7", "/1.7/docs/guide/", True, False, False)],
                ),
                "docs fallback": (
                    latest, "docs/new/", "docs/new/",
                    [("latest", "/docs/new/", True, False, True),
                     ("1.7", "/1.7/docs/#hg-version-fallback", False, True, False)],
                ),
                "cn docs fallback": (
                    latest, "cn/docs/new/", "cn/docs/new/",
                    [("latest", "/cn/docs/new/", True, False, True),
                     ("1.7", "/1.7/cn/docs/#hg-version-fallback", False, True, False)],
                ),
                "home": (
                    archived, None, "",
                    [("latest", "/", True, False, False),
                     ("1.7", "/1.7/", True, False, True)],
                ),
                "cn home": (
                    latest, None, "cn/",
                    [("latest", "/cn/", True, False, True),
                     ("1.7", "/1.7/cn/", True, False, False)],
                ),
                "error document": (
                    archived, None, "cn/404.html",
                    [("latest", "/cn/", False, False, False),
                     ("1.7", "/1.7/cn/", False, False, True)],
                ),
                "latest-only page": (
                    latest, None, "blog/",
                    [("latest", "/blog/", True, False, True),
                     ("1.7", "/1.7/", False, False, False)],
                ),
                "shared page": (
                    archived, None, "tags/",
                    [("latest", "/tags/", True, False, False),
                     ("1.7", "/1.7/tags/", True, False, True)],
                ),
                "alias is not a peer": (
                    latest, None, "moved/",
                    [("latest", "/moved/", True, False, True),
                     ("1.7", "/1.7/", False, False, False)],
                ),
            }
            for name, (current, target, local_path, expected) in cases.items():
                with self.subTest(name):
                    options = versioning.native_version_switch_options(
                        entries, routes, current, target, local_path, site
                    )
                    self.assertEqual(summary(options), expected)
                    for option in options:
                        self.assertEqual(option["title"], option["id"])
                        self.assertTrue(option["available"])
                        self.assertEqual(option["disabledReason"], "")

    def test_version_route_equivalents_reject_unsafe_or_ambiguous_groups(
        self,
    ) -> None:
        manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
        versions = list(versioning.manifest_version_ids(manifest))
        targets = {version: None for version in versions}
        fixtures = (
            [
                ["en:introduction", "cn:introduction"],
            ],
            [
                ["en:introduction", "en:introduction/readme"],
                ["en:introduction/readme", "en:config"],
            ],
            [
                [
                    "en:introduction",
                    "en:introduction/readme",
                    "en:config",
                ],
            ],
        )
        pages = {
            "en:introduction": dict(targets, latest="docs/introduction/"),
            "en:introduction/readme": dict(
                targets, **{"1.7": "docs/introduction/readme/"}
            ),
            "en:config": dict(targets, **{"1.7": "docs/config/"}),
            "cn:introduction": dict(targets, latest="cn/docs/introduction/"),
        }
        for equivalents in fixtures:
            with self.subTest(equivalents=equivalents), self.assertRaises(SystemExit):
                versioning.validate_version_routes(
                    {
                        "schemaVersion": 1,
                        "versions": versions,
                        "pages": pages,
                        "equivalents": equivalents,
                    },
                    manifest,
                )

    def test_version_routes_reject_alias_target_missing_from_its_artifact(
        self,
    ) -> None:
        def page(root: Path, relative: str, *, redirect: str | None = None) -> None:
            target = root / relative / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            refresh = (
                f'<meta http-equiv="refresh" content="0; url={redirect}">'
                if redirect
                else ""
            )
            target.write_text(
                f"<html><head>{refresh}</head></html>", encoding="utf-8"
            )

        manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            roots = {}
            for entry in manifest["versions"]:
                version = entry["id"]
                roots[version] = temp / version
                page(roots[version], "docs")
                page(roots[version], "cn/docs")
            page(
                roots["latest"],
                "docs/introduction",
                redirect="/docs/renamed/",
            )
            page(roots["1.5"], "docs/introduction")
            page(roots["1.5"], "docs/renamed")

            with self.assertRaisesRegex(
                SystemExit, "alias target is missing"
            ):
                versioning.generate_version_routes(roots, manifest)

    def test_artifact_alias_targets_are_local_scoped_and_present(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            target = root / "docs/current/index.html"
            target.parent.mkdir(parents=True)
            target.write_text("current", encoding="utf-8")
            latest = versioning.load_manifest(
                versioning.ROOT / "versions.json"
            )["versions"][0]

            for value in (
                "/docs/current/",
                f"{ORIGIN}docs/current/",
            ):
                self.assertEqual(
                    versioning.validate_artifact_alias_target(
                        value,
                        root,
                        latest,
                        ORIGIN,
                        "docs/old/index.html",
                    ),
                    "/docs/current/",
                )

            invalid = (
                "https://evil.example/docs/current/",
                "https:///docs/current/",
                "http:///docs/current/",
                "mailto:dev@example.com",
                "tel:+123",
                "docs/current/",
                "/docs/missing/",
                "/docs/current/?next=1",
                "/docs/current/#next",
                "/docs/%63urrent/",
                "/docs/./current/",
                "/docs//current/",
                "/docs/current/\t",
            )
            for value in invalid:
                with self.subTest(value=value), self.assertRaises(SystemExit):
                    versioning.validate_artifact_alias_target(
                        value,
                        root,
                        latest,
                        ORIGIN,
                        "docs/old/index.html",
                    )

            archived = next(
                entry
                for entry in versioning.load_manifest(
                    versioning.ROOT / "versions.json"
                )["versions"]
                if entry["id"] == "1.7"
            )
            archived_base = f"{ORIGIN}1.7/"
            self.assertEqual(
                versioning.validate_artifact_alias_target(
                    f"{archived_base}docs/current/",
                    root,
                    archived,
                    archived_base,
                    "docs/old/index.html",
                ),
                "/1.7/docs/current/",
            )
            with self.assertRaisesRegex(SystemExit, "escapes version"):
                versioning.validate_artifact_alias_target(
                    "/docs/current/",
                    root,
                    archived,
                    archived_base,
                    "docs/old/index.html",
                )

    def test_version_routes_reject_external_and_protocol_aliases(self) -> None:
        def page(root: Path, relative: str, *, redirect: str | None = None) -> None:
            target = root / relative / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            refresh = (
                f'<meta http-equiv="refresh" content="0; url={redirect}">'
                if redirect
                else ""
            )
            target.write_text(
                f"<html><head>{refresh}</head></html>", encoding="utf-8"
            )

        manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
        for redirect in (
            "https://evil.example/docs/current/",
            "mailto:dev@example.com",
            "tel:+123",
        ):
            with self.subTest(redirect=redirect), tempfile.TemporaryDirectory() as name:
                temp = Path(name)
                roots = {}
                for entry in manifest["versions"]:
                    roots[entry["id"]] = temp / entry["id"]
                    page(roots[entry["id"]], "docs")
                    page(roots[entry["id"]], "cn/docs")
                page(roots["latest"], "docs/old", redirect=redirect)
                page(roots["latest"], "docs/current")
                with self.assertRaises(SystemExit):
                    versioning.generate_version_routes(roots, manifest)

    def test_version_routes_accept_alias_chain_to_same_version_canonical(
        self,
    ) -> None:
        def page(root: Path, relative: str, *, redirect: str | None = None) -> None:
            target = root / relative / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            refresh = (
                f'<meta http-equiv="refresh" content="0; url={redirect}">'
                if redirect
                else ""
            )
            target.write_text(
                f"<html><head>{refresh}</head></html>", encoding="utf-8"
            )

        manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            roots = {}
            for entry in manifest["versions"]:
                version = entry["id"]
                roots[version] = temp / version
                page(roots[version], "docs")
                page(roots[version], "cn/docs")
            page(roots["latest"], "docs/old", redirect="/docs/middle/")
            page(roots["latest"], "docs/middle", redirect="/docs/current/")
            page(roots["latest"], "docs/current")
            page(roots["1.7"], "docs/old")

            routes = versioning.generate_version_routes(roots, manifest)

            self.assertEqual(
                routes["equivalents"],
                [["en:current", "en:old"]],
            )

    def test_version_route_equivalents_reject_mixed_types_cleanly(self) -> None:
        manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
        versions = list(versioning.manifest_version_ids(manifest))
        routes = {
            "schemaVersion": 1,
            "versions": versions,
            "pages": {
                "en:": {
                    version: "docs/" for version in versions
                },
            },
            "equivalents": [["en:", 7]],
        }
        with self.assertRaisesRegex(
            SystemExit, "invalid version route-map equivalent group"
        ):
            versioning.validate_version_routes(routes, manifest)

    def test_version_validator_compares_palette_with_every_native_anchor(
        self,
    ) -> None:
        option = {
            "id": "1.7",
            "title": "1.7",
            "url": "/1.7/docs/config/",
            "active": False,
            "available": True,
            "disabledReason": "",
            "equivalent": True,
            "fallback": False,
        }
        parser = versioning.DocumentParser()
        parser.feed(
            '<a data-hg-version-id="1.7" data-hg-version-equivalent="true" '
            'data-hg-version-fallback="false" '
            f'href="{option["url"]}">1.7</a>'
            '<a data-hg-version-id="1.7" data-hg-version-equivalent="true" '
            'data-hg-version-fallback="false" aria-current="page" '
            f'href="{option["url"]}">1.7</a>'
        )

        with self.assertRaisesRegex(SystemExit, "native version link mismatch"):
            versioning.require_version_switch_matches_native(
                parser, [option], "docs/config/index.html"
            )

        active = dict(option, active=True)
        parser.version_links[0]["aria-current"] = "page"
        versioning.require_version_switch_matches_native(
            parser, [active], "docs/config/index.html"
        )

        parser.version_links[1]["href"] = "/docs/"
        with self.assertRaisesRegex(SystemExit, "native version link mismatch"):
            versioning.require_version_switch_matches_native(
                parser, [active], "docs/config/index.html"
            )

    def test_aggregate_version_routes_reject_missing_targets_and_false_nulls(
        self,
    ) -> None:
        manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
        version_ids = versioning.manifest_version_ids(manifest)
        routes = {
            "schemaVersion": 1,
            "versions": list(version_ids),
            "pages": {
                "en:config": {
                    "latest": "docs/config/",
                    "1.7": None,
                    "1.5": None,
                    "1.3": None,
                    "1.0": None,
                }
            },
            "equivalents": [],
        }
        with tempfile.TemporaryDirectory() as temp_name:
            output = Path(temp_name)
            (output / "cn/docs").mkdir(parents=True)
            target = output / "docs/config/index.html"
            target.parent.mkdir(parents=True)
            target.write_text("<html></html>", encoding="utf-8")
            versioning.validate_aggregate_version_routes(
                output, routes, {"latest"}, manifest
            )
            target.unlink()
            with self.assertRaisesRegex(SystemExit, "route-map target is missing"):
                versioning.validate_aggregate_version_routes(
                    output, routes, {"latest"}, manifest
                )

            target.write_text("<html></html>", encoding="utf-8")
            hidden = output / "1.7/docs/config/index.html"
            hidden.parent.mkdir(parents=True)
            hidden.write_text("<html></html>", encoding="utf-8")
            (output / "1.7/cn/docs").mkdir(parents=True)
            with self.assertRaisesRegex(SystemExit, "route-map null target exists"):
                versioning.validate_aggregate_version_routes(
                    output,
                    routes,
                    {"latest", "1.7"},
                    manifest,
                )

    def test_matrix_cascade_targets_only_rendered_archives(self) -> None:
        manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
        latest_only = versioning.matrix_config(manifest, ("latest",), {}, None, ORIGIN)
        # Hugo applies a cascade whose versions are all absent to every page.
        self.assertEqual(latest_only["cascade"], [])
        self.assertEqual(
            [mount["source"] for mount in latest_only["module"]["mounts"]],
            ["content/en", "content/cn", *versioning.COMPONENT_MOUNTS],
        )
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            stages = {"1.7": temp / "1.7", "1.0": temp / "1.0"}
            config = versioning.matrix_config(
                manifest, ("latest", "1.7", "1.0"), stages, temp / "nav", ORIGIN
            )
        self.assertEqual(
            config["cascade"],
            [
                {
                    "target": {"sites": {"matrix": {"versions": [version]}}},
                    "params": {
                        "version_status": "archived",
                        "noindex": True,
                        "repo": {"branch": branch},
                    },
                }
                for version, branch in (("1.7", "release-1.7.0"), ("1.0", "release-1.0.0"))
            ],
        )
        self.assertEqual(
            config["versions"],
            {"latest": {"weight": 1}, "1.7": {"weight": 2}, "1.0": {"weight": 5}},
        )
        self.assertEqual(
            [item["version"] for item in config["params"]["versions"]], ["1.5", "1.3"]
        )
        content = [m for m in config["module"]["mounts"] if m["target"] == "content"]
        self.assertEqual(
            [
                (m["sites"]["matrix"]["versions"], m["sites"]["matrix"]["languages"])
                for m in content
            ],
            [
                (["latest"], ["en"]), (["latest"], ["cn"]),
                (["1.7"], ["en"]), (["1.7"], ["cn"]),
                (["1.0"], ["en"]), (["1.0"], ["cn"]),
            ],
        )
        self.assertEqual(
            content[2]["source"], str((stages["1.7"] / "content/en").resolve())
        )
        self.assertIn(
            {"source": str((temp / "nav").resolve()), "target": versioning.NAV_DATA_TARGET},
            config["module"]["mounts"],
        )
        self.assertNotIn("canonifyURLs", config)
        with self.assertRaisesRegex(SystemExit, "missing stage for 1.0"):
            versioning.matrix_config(
                manifest, ("latest", "1.0"), {}, temp / "nav", ORIGIN
            )
        with self.assertRaisesRegex(SystemExit, "unarchived latest"):
            versioning.matrix_config(manifest, ("1.7",), stages, temp / "nav", ORIGIN)

    def test_legacy_redirect_maps_every_archived_version(self) -> None:
        manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
        rule = versioning.legacy_redirect_rule(manifest)
        match = re.fullmatch(r'RedirectMatch (\d+) "([^"]+)" "([^"]+)"', rule)
        self.assertIsNotNone(match)
        self.assertEqual(int(match[1]), versioning.LEGACY_REDIRECT_STATUS)
        pattern, replacement = re.compile(match[2]), match[3].replace("$", "\\")
        archived = [entry for entry in manifest["versions"] if entry["archived"]]
        self.assertEqual([entry["id"] for entry in archived], ["1.7", "1.5", "1.3", "1.0"])
        for entry in archived:
            for suffix in ("", "/", "/docs/config/", "/cn/docs/"):
                with self.subTest(version=entry["id"], suffix=suffix):
                    legacy = f"/{entry['legacyPublishPath']}{suffix}"
                    found = pattern.match(legacy)
                    self.assertIsNotNone(found)
                    self.assertEqual(
                        found.expand(replacement), f"/{entry['publishPath']}{suffix}"
                    )
        for unrelated in ("/versions/2.0/docs/", "/versions/1.70/", "/docs/versions/1.7/"):
            with self.subTest(unrelated=unrelated):
                self.assertIsNone(pattern.match(unrelated))
        self.assertIn(rule + "\n", versioning.htaccess_contract(manifest))

    def test_manifest_requires_native_publish_paths(self) -> None:
        base = json.loads((versioning.ROOT / "versions.json").read_text(encoding="utf-8"))

        def mutate(change):
            data = json.loads(json.dumps(base))
            change(data["versions"])
            return data

        invalid = {
            "archived publishPath differs from id": (
                lambda versions: versions[1].update(publishPath="versions/1.7"),
                "must publish at /1.7/",
            ),
            "archived legacy path missing": (
                lambda versions: versions[1].pop("legacyPublishPath"),
                "legacyPublishPath versions/1.7",
            ),
            "archived legacy path differs": (
                lambda versions: versions[1].update(legacyPublishPath="old/1.7"),
                "legacyPublishPath versions/1.7",
            ),
            "latest legacy path": (
                lambda versions: versions[0].update(legacyPublishPath="versions/latest"),
                "no legacy publish path",
            ),
            "unknown field": (
                lambda versions: versions[1].update(extra=True),
                "unknown version fields",
            ),
        }
        with tempfile.TemporaryDirectory() as temp_name:
            path = Path(temp_name) / "versions.json"
            path.write_text(json.dumps(base), encoding="utf-8")
            loaded = versioning.load_manifest(path)
            self.assertEqual(
                [entry.get("legacyPublishPath") for entry in loaded["versions"]],
                [None, "versions/1.7", "versions/1.5", "versions/1.3", "versions/1.0"],
            )
            for name, (change, message) in invalid.items():
                with self.subTest(name):
                    path.write_text(json.dumps(mutate(change)), encoding="utf-8")
                    with self.assertRaisesRegex(SystemExit, message):
                        versioning.load_manifest(path)

    def test_resolved_manifest_allows_unresolved_unselected_archives(self) -> None:
        manifest = json.loads((versioning.ROOT / "versions.json").read_text(encoding="utf-8"))
        manifest["versions"][0]["sha"] = "a" * 40
        for entry in manifest["versions"][1:]:
            entry["sha"] = None
        manifest["include"] = [manifest["versions"][0]]
        with tempfile.TemporaryDirectory() as temp_name:
            path = Path(temp_name) / "resolved.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            versioning.load_resolved_manifest(path)
            manifest["include"].append(manifest["versions"][1])
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "invalid SHA"):
                versioning.load_resolved_manifest(path)

    def test_native_search_resources_are_fresh_and_version_scoped(self) -> None:
        entries = [
            {"id": "latest", "name": "latest", "publishPath": "", "archived": False},
            {"id": "1.7", "name": "1.7", "publishPath": "1.7", "archived": True},
        ]

        def write_index(site, key, refs, *, digest=None):
            body = json.dumps([{"ref": ref} for ref in refs]).encode()
            name = f"offline-search-index.{key}.{digest or hashlib.md5(body).hexdigest()}.json"
            (site / name).write_bytes(body)
            return site / name

        def fixture(site):
            for relative in ("docs", "cn/docs", "1.7/docs", "1.7/cn/docs"):
                _write_page(site, f"{relative}/index.html")
            return {
                "en": write_index(site, "en", ["/docs/"]),
                "cn": write_index(site, "cn", ["/cn/docs/#intro"]),
                "1.7.en": write_index(site, "1.7.en", ["/1.7/docs/"]),
                "1.7.cn": write_index(site, "1.7.cn", ["/1.7/cn/docs/"]),
            }

        with tempfile.TemporaryDirectory() as temp_name:
            site = Path(temp_name)
            files = fixture(site)
            self.assertEqual(versioning.validate_native_search(site, entries), 4)

        failures = {
            "stale fingerprint": (
                lambda site, files: files["en"].rename(
                    site / f"offline-search-index.en.{'0' * 32}.json"
                ),
                "stale search resource fingerprint",
            ),
            "archived ref leaves its version": (
                lambda site, files: (
                    files["1.7.en"].unlink(),
                    write_index(site, "1.7.en", ["/docs/"]),
                ),
                "search ref leaves version 1.7",
            ),
            "latest indexes an archive": (
                lambda site, files: (
                    files["en"].unlink(),
                    write_index(site, "en", ["/1.7/docs/"]),
                ),
                "latest search indexes an archived page",
            ),
            "missing target": (
                lambda site, files: (
                    files["cn"].unlink(),
                    write_index(site, "cn", ["/cn/docs/gone/"]),
                ),
                "search ref target is missing",
            ),
            "missing language": (
                lambda site, files: files["1.7.cn"].unlink(),
                "native search indexes are missing",
            ),
            "nested resource": (
                lambda site, files: files["en"].rename(site / "1.7" / files["en"].name),
                "unexpected search resource",
            ),
        }
        for name, (change, message) in failures.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as temp_name:
                site = Path(temp_name)
                change(site, fixture(site))
                with self.assertRaisesRegex(SystemExit, message):
                    versioning.validate_native_search(site, entries)

    def test_generate_routes_reads_native_version_roots(self) -> None:
        manifest = versioning.load_manifest(versioning.ROOT / "versions.json")
        with tempfile.TemporaryDirectory() as temp_name:
            site = Path(temp_name) / "site"
            for entry in manifest["versions"]:
                root = site / entry["publishPath"]
                for relative in ("docs", "cn/docs"):
                    _write_page(root, f"{relative}/index.html")
            _write_page(site, "docs/latest-only/index.html")
            _write_page(site, "1.7/docs/archived-only/index.html")
            output = Path(temp_name) / "routes.json"
            with mock.patch("builtins.print"):
                versioning.generate_routes(
                    argparse.Namespace(
                        manifest=versioning.ROOT / "versions.json",
                        site=site,
                        output=output,
                    )
                )
            routes = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(
            routes["pages"]["en:latest-only"],
            {"latest": "docs/latest-only/", "1.7": None, "1.5": None, "1.3": None, "1.0": None},
        )
        self.assertEqual(
            routes["pages"]["en:archived-only"],
            {"latest": None, "1.7": "docs/archived-only/", "1.5": None, "1.3": None, "1.0": None},
        )


if __name__ == "__main__":
    unittest.main()
