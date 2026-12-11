const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");

const workflow = fs.readFileSync(
  path.resolve(__dirname, "../../.github/workflows/hugo.yml"),
  "utf8"
);

test("only publish receives write permission", () => {
  const jobsStart = workflow.indexOf("\njobs:\n");
  const jobsSource = jobsStart < 0 ? "" : workflow.slice(jobsStart + 7);
  const jobs = [
    ...jobsSource.matchAll(
      /^  ([A-Za-z0-9_-]+):\s*\n((?:(?!^  [A-Za-z0-9_-]+:)[\s\S])*)/gm
    )
  ];
  const permissions = jobs.flatMap(([, job, body]) => {
    const inline = body.match(/^    permissions:\s*\{([^}]*)\}/m);
    const block = body.match(
      /^    permissions:\s*\n((?:^      [^\n]+\n?)+)/m
    );
    return [...(inline?.[1] ?? block?.[1] ?? "").matchAll(
      /\b([A-Za-z0-9_-]+):\s*(read|write)\b/g
    )].map(([, scope, level]) => ({ job, scope, level }));
  });
  assert.ok(jobs.length > 0);
  assert.ok(permissions.length > 0);
  assert.equal(
    permissions.filter((permission) => permission.level === "write").length,
    1
  );
  assert.deepEqual(
    permissions.filter((permission) => permission.level === "write"),
    [{ job: "publish", scope: "contents", level: "write" }]
  );
  assert.doesNotMatch(workflow, /write-all/);
});

test("build consumers check out the immutable prepared source SHA", () => {
  assert.match(workflow, /echo "source_sha=\$latest_sha"/);
  const refs = [...workflow.matchAll(/^\s+ref: \$\{\{([^}]+)\}\}/gm)].map((match) => match[1]);
  assert.equal(refs.length, 3);
  assert.doesNotMatch(refs[0], /candidate_branch/);
  assert.equal(refs.slice(1).filter((ref) => ref.includes("needs.prepare.outputs.source_sha")).length, 2);
  assert.doesNotMatch(workflow, /test \"\$GITHUB_REF\" = \"refs\/heads\/\$candidate\"/);
  assert.match(workflow, /test \"\$GITHUB_REF\" = \"refs\/heads\/master\"/);
});

test("trusted workflow bounds the candidate module graph without pinning its version", () => {
  const step = stepBody("Verify pinned OINK module");
  assert.match(step, /go list -m -f '\{\{ \.Path \}\}'.*github\.com\/apache\/hugegraph-doc/);
  assert.match(step, /go list -m all \| wc -l.*-eq 2/);
  assert.match(step, /test -z .*\.Replace.*github\.com\/pgsty\/oink/);
  assert.doesNotMatch(step, /github\.com\/pgsty\/oink@v/);
  // The reviewed baseline runs once per workflow: in prepare for trusted
  // events, on the unprivileged build runner for manual candidates.
  assert.match(stepBody("Validate source and version tooling"), /python3 scripts\/update_oink\.py --check-baseline/);
  assert.match(stepBody("Validate source and version tooling"), /if: github\.event_name != 'workflow_dispatch'/);
  assert.match(stepBody("Validate manual candidate source and version tooling"), /python3 scripts\/update_oink\.py --check-baseline/);
  assert.match(stepBody("Validate manual candidate source and version tooling"), /if: github\.event_name == 'workflow_dispatch'/);
  assert.equal((workflow.match(/update_oink\.py --check-baseline/g) ?? []).length, 2);
});

test("dependency artifacts keep stable names across selective reruns", () => {
  assert.match(workflow, /name: resolved-versions-\$\{\{ github\.run_id \}\}/);
  assert.match(workflow, /name: hugegraph-site-\$\{\{ needs\.prepare\.outputs\.artifact_prefix \}\}-\$\{\{ github\.run_id \}\}/);
  assert.doesNotMatch(workflow, /-versions-\$\{\{ matrix\.group\.id \}\}/);
  assert.doesNotMatch(workflow, /name: (?:resolved-versions|hugegraph-site-[^\n]+)-\$\{\{ github\.run_id \}\}-\$\{\{ github\.run_attempt \}\}/);
  assert.equal((workflow.match(/\n\s+overwrite: true/g) ?? []).length, 2);
});

function jobBody(name) {
  const body = workflow.match(new RegExp(`^  ${name}:\\n([\\s\\S]*?)(?=^  [a-z_]+:|$(?![\\s\\S]))`, "m"));
  assert.ok(body, `missing job ${name}`);
  return body[1];
}

test("paired upgrade evidence is conditional, advisory and isolated from publication", () => {
  const visual = jobBody("visual");
  assert.match(visual, /continue-on-error: true/);
  assert.match(visual, /permissions: \{ contents: read \}/);
  assert.match(visual, /fetch-depth: 0/);
  assert.match(visual, /if: github\.event_name == 'pull_request'/);
  assert.match(visual, /--pr-base "\$PR_BASE_SHA" --plan/);
  assert.equal((visual.match(/if: steps\.upgrade-evidence\.outputs\.changed == 'true'/g) ?? []).length, 3);
  const paired = visual.split("      - name: Capture paired OINK evidence\n")[1].split("      - name:")[0];
  assert.match(paired, /if: \$\{\{ !cancelled\(\) && steps\.upgrade-evidence\.outputs\.changed == 'true' \}\}/);
  assert.match(visual, /capture_oink_evidence\.py.*--output "\$RUNNER_TEMP\/oink-evidence"/);
  assert.match(visual, /oink-evidence\/before-browser/);
  assert.match(visual, /oink-evidence\/after-browser/);
  assert.doesNotMatch(visual, /test:ci|--accept-reviewed|before-source/);
  assert.doesNotMatch(jobBody("publish"), /needs\.visual/);
});

test("all Hugo jobs share the pinned native Hugo compiler setup", () => {
  const action = fs.readFileSync(path.resolve(__dirname, "../../.github/actions/setup-site-tools/action.yml"), "utf8");
  assert.doesNotMatch(workflow, /HUGO_VERSION:|go-version-file:/);
  assert.match(workflow, /scripts\/site_toolchain\.py --ref "\$SOURCE_SHA" --github-output/);
  for (const job of ["prepare", "build"]) {
    const body = jobBody(job);
    const setupPath = job === "prepare" ? "./.github/actions/setup-site-tools" : "./resolved/setup-site-tools";
    assert.equal(body.split(`uses: ${setupPath}\n`).length - 1, 1);
    const source = job === "prepare" ? "steps.toolchain.outputs" : "needs.prepare.outputs";
    assert.ok(body.includes("hugo-version: ${{ " + source + ".hugo_version }}"));
    assert.ok(body.includes("go-version: ${{ " + source + ".go_version }}"));
    if (job === "prepare") assert.doesNotMatch(body, /actions\/setup-node/);
  }
  assert.match(action, /uses: peaceiris\/actions-hugo@[a-f0-9]{40}/);
  assert.match(action, /extended: false/);
  assert.doesNotMatch(action, /dart-sass|npm|setup-node/);
  assert.doesNotMatch(workflow, /DART_SASS_VERSION|dart-sass-version|sass --version/);
});

test("manual candidate sources receive the trusted tool action via prepared artifacts", () => {
  const { spawnSync } = require("node:child_process");
  const os = require("node:os");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "trusted-site-tools-"));
  try {
    const source = path.join(directory, ".github/actions/setup-site-tools");
    fs.mkdirSync(source, {recursive: true});
    const action = fs.readFileSync(path.resolve(__dirname, "../../.github/actions/setup-site-tools/action.yml"));
    fs.writeFileSync(path.join(source, "action.yml"), action);
    const helper = fs.readFileSync(path.resolve(__dirname, "../../scripts/hugo_build.py"));
    fs.mkdirSync(path.join(directory, "scripts"));
    fs.writeFileSync(path.join(directory, "scripts/hugo_build.py"), helper);
    const result = spawnSync("bash", ["-e", "-c", stepScript("Package trusted compiler setup for candidate builds")], {
      cwd: directory, env: {...process.env, BASH_ENV: ""}
    });
    assert.equal(result.status, 0, result.stderr.toString());
    assert.deepEqual(fs.readFileSync(path.join(directory, "setup-site-tools/action.yml")), action);
    assert.deepEqual(fs.readFileSync(path.join(directory, "setup-site-tools/hugo_build.py")), helper);
    assert.match(stepBody("Upload resolved version manifest"), /path: \|[\s\S]*^            setup-site-tools\//m);
    // Consumers download the trusted bundle after checking out the candidate;
    // setup therefore works even when its source has no local action directory.
    for (const job of ["build"]) {
      const body = jobBody(job);
      assert.ok(body.indexOf("path: resolved") < body.indexOf("uses: ./resolved/setup-site-tools"));
      assert.doesNotMatch(body, /uses: \.\/\.github\/actions\/setup-site-tools/);
    }
  } finally {
    fs.rmSync(directory, {recursive: true, force: true});
  }
});

test("AI fixtures retain strict warning checks from the trusted artifact", () => {
  for (const name of ["Build manifest-derived AI fixture", "Build AI-disabled rollback fixture"]) {
    const body = stepBody(name);
    assert.match(body, /python3 resolved\/setup-site-tools\/hugo_build\.py hugo/);
    assert.match(body, /--printPathWarnings --printI18nWarnings --logLevel info/);
  }
});

test("stage keys and the Hugo resource cache follow their own inputs", () => {
  for (const job of ["prepare", "build"]) {
    const body = jobBody(job);
    assert.match(body, /scripts\/version_cache\.py plan/);
    assert.match(body, /--webp-version "\$\(cwebp -version\)"/);
    // Staging never runs Hugo or Go, so their versions are not stage inputs.
    assert.doesNotMatch(body, /--hugo-version|--go-version|--site-origin "\$SITE_ORIGIN" --historical-origin "\$HISTORICAL_ORIGIN" \\\n\s+--hugo/);
    assert.doesNotMatch(body, /--sass-version/);
  }
  const resourceCache = stepBody("Cache Hugo resources");
  assert.equal((resourceCache.match(/needs\.prepare\.outputs\.hugo_version/g) ?? []).length, 2);
  assert.equal((resourceCache.match(/hashFiles\('resolved\/setup-site-tools\/action\.yml'\)/g) ?? []).length, 2);
  assert.doesNotMatch(resourceCache, /group/);
});

test("stage cache restores by prefix, saves only new complete keys and never serves manual candidates", () => {
  const prepare = jobBody("prepare");
  assert.doesNotMatch(prepare, /actions\/cache/);
  assert.match(prepare, /echo "prefix=\$\(jq -r \.cachePrefix cache-plan\.json\)"/);
  assert.match(prepare, /cache_key: \$\{\{ steps\.stage-plan\.outputs\.key \}\}/);
  const restore = stepBody("Restore archived stage cache");
  assert.match(restore, /restore-keys: \$\{\{ runner\.os \}\}-\$\{\{ needs\.prepare\.outputs\.cache_prefix \}\}/);
  assert.match(restore, /if: github\.event_name != 'workflow_dispatch'/);
  const save = stepBody("Save validated stage cache");
  assert.match(save, /if: github\.event_name != 'workflow_dispatch' && steps\.stage-cache\.outputs\.cache-hit != 'true'/);
  assert.match(save, /key: \$\{\{ runner\.os \}\}-\$\{\{ needs\.prepare\.outputs\.cache_key \}\}/);
  const build = jobBody("build");
  assert.ok(build.indexOf("- name: Build and validate all selected versions") < build.indexOf("- name: Save validated stage cache"));
  assert.match(stepBody("Build and validate all selected versions"), /--expected-plan resolved\/cache-plan\.json/);
  assert.doesNotMatch(workflow, /history_hit|history-lookup|lookup-only|group_pattern/);
});

test("superseded runs can cancel reporting and the required gate", () => {
  assert.match(workflow, /group:.*format\('pr-\{0\}', github.event.pull_request.number\)/);
  assert.match(workflow, /cancel-in-progress: true/);
  assert.doesNotMatch(workflow, /if: always\(\)/);
  assert.match(jobBody("build"), /if: \$\{\{ !cancelled\(\) \}\}/);
});

test("the build job runs blocking browser tests on its local site", () => {
  const build = jobBody("build");
  assert.doesNotMatch(workflow, /^  e2e:/m);
  assert.doesNotMatch(workflow, /^  aggregate:/m);
  assert.match(build, /SITE_ROOT: \$\{\{ runner.temp \}\}\/public-site/);
  assert.match(build, /id: e2e/);
  assert.match(build, /run: \|\n\s+npm run test:browsers\n\s+npm run test:ci/);
  assert.match(build, /playwright install --with-deps chromium firefox webkit/);
  assert.ok(build.indexOf("- name: Upload publishable site") < build.indexOf("id: e2e"));
  assert.match(build, /^    name: deploy$/m);
  assert.match(build, /^    needs: prepare$/m);
  assert.doesNotMatch(workflow, /^  deploy:/m);
  assert.match(jobBody("publish"), /needs: \[prepare, build\]/);
  assert.match(jobBody("visual"), /needs: \[prepare, build\]/);
});

test("browser gate fails early on compatibility errors and requires both suites", () => {
  const { spawnSync } = require("node:child_process");
  const script = 'npm() { printf "%s\\n" "$*"; test "$2" != "$FAIL_SUITE"; }\n'
    + stepScript("Run blocking browser contracts");
  for (const failure of ["", "test:browsers", "test:ci"]) {
    const result = spawnSync("bash", ["--noprofile", "--norc", "-p", "-e", "-c", script], {
      encoding: "utf8", env: {...process.env, BASH_ENV: "", FAIL_SUITE: failure}
    });
    assert.equal(result.status === 0, failure === "", result.stderr);
    assert.deepEqual(result.stdout.trim().split("\n"), failure === "test:browsers"
      ? ["run test:browsers"] : ["run test:browsers", "run test:ci"]);
  }
});

test("required gate rejects failed, skipped and cancelled prerequisites", () => {
  const { spawnSync } = require("node:child_process");
  const build = jobBody("build");
  assert.match(build, /if: \$\{\{ !cancelled\(\) \}\}/);
  assert.match(build, /steps:\n      - name: Require all blocking predecessors to succeed/);
  assert.ok(build.indexOf('test "$PREPARE_RESULT" = success') < build.indexOf("- uses: actions/checkout@"));
  assert.match(build, /PREPARE_RESULT: \$\{\{ needs.prepare.result \}\}/);
  const gate = stepScript("Require all blocking predecessors to succeed");
  const run = env => spawnSync("bash", ["--noprofile", "--norc", "-p", "-e", "-c", gate], {env: {...process.env, BASH_ENV: "", ...env}}).status;
  assert.equal(run({PREPARE_RESULT: "success"}), 0);
  for (const result of ["failure", "skipped", "cancelled", ""]) {
    assert.notEqual(run({PREPARE_RESULT: result}), 0, `PREPARE_RESULT=${result}`);
  }
});

test("all versions render in one native build and keep full validation", () => {
  const build = jobBody("build");
  assert.doesNotMatch(workflow, /strategy:|matrix\.|fromJSON\(needs\.prepare\.outputs\.groups\)/);
  assert.equal((workflow.match(/scripts\/build_versions\.py/g) ?? []).length, 1);
  assert.match(build, /--workers 2/);
  assert.match(build, /--stages "\$RUNNER_TEMP\/stages"/);
  assert.doesNotMatch(workflow, /versioning\.py (?:aggregate|build|validate)\b/);
  assert.doesNotMatch(workflow, /--version (?:latest|"\$version")/);
  assert.match(jobBody("publish"), /keep_files: false/);
});

test("cache outages cannot block an already validated site", () => {
  assert.match(stepBody("Save validated stage cache"), /continue-on-error: true/);
  assert.match(jobBody("build"), /id: stage-cache\n        continue-on-error: true/);
  assert.equal((jobBody("build").match(/continue-on-error:/g) ?? []).length, 2);
  assert.doesNotMatch(jobBody("prepare"), /continue-on-error:/);
  assert.doesNotMatch(stepBody("Run blocking browser contracts"), /continue-on-error:/);
});

test("fingerprints use the same resolved Python patch on all version runners", () => {
  assert.match(jobBody("prepare"), /python_version: \$\{\{ steps.python.outputs.python-version \}\}/);
  assert.match(jobBody("build"), /python-version: \$\{\{ needs.prepare.outputs.python_version \}\}/);
});

function stepBody(name) {
  return workflow.split(`      - name: ${name}\n`)[1].split(/\n      - (?:name:|uses:)/)[0];
}

function stepScript(name) {
  return stepBody(name).split("        run: |\n")[1].split("\n")
    .filter(line => line.startsWith("          ")).map(line => line.slice(10)).join("\n");
}

test("every event builds through one command and only staging adds ASF flags", () => {
  const { spawnSync } = require("node:child_process");
  const os = require("node:os");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "single-build-"));
  const name = "Build and validate all selected versions";
  assert.doesNotMatch(stepBody(name), /\n        if:/);
  try {
    fs.writeFileSync(path.join(directory, "python3"), '#!/bin/sh\nprintf "%s\\n" "$@" >> "$RUNNER_TEMP/python.log"\nprintf -- "--\\n" >> "$RUNNER_TEMP/python.log"\n', {mode: 0o755});
    fs.writeFileSync(path.join(directory, "cwebp"), '#!/bin/sh\necho 1.5.0\n', {mode: 0o755});
    for (const prefix of ["staging", "production"]) {
      fs.rmSync(path.join(directory, "python.log"), {force: true});
      const result = spawnSync("bash", ["--noprofile", "--norc", "-p", "-e", "-c", stepScript(name)], {cwd: directory,
        env: {...process.env, BASH_ENV: "", PATH: `${directory}:${process.env.PATH}`, PREFIX: prefix,
          RUNNER_TEMP: directory, SITE_ORIGIN: "https://staging.example/", HISTORICAL_ORIGIN: "https://history.example/"}});
      assert.equal(result.status, 0, result.stderr.toString());
      const calls = fs.readFileSync(path.join(directory, "python.log"), "utf8").trim().split("\n--\n")
        .map(call => call.replace(/\n--$/, "").split("\n"));
      assert.equal(calls.length, 2);
      assert.deepEqual(calls[0].slice(0, 2), ["scripts/version_cache.py", "plan"]);
      assert.ok(calls[0].includes("1.5.0"));
      const build = calls[1];
      assert.equal(build[0], "scripts/build_versions.py");
      assert.deepEqual(build.slice(build.indexOf("--output"), build.indexOf("--output") + 2), ["--output", `${directory}/public-site`]);
      assert.equal(build.includes("--asf-profile"), prefix === "staging");
      if (prefix === "staging") {
        assert.deepEqual(build.slice(-4), ["--asf-profile", "oink", "--asf-whoami", "asf-staging-oink"]);
      }
    }
  } finally {
    fs.rmSync(directory, {recursive: true, force: true});
  }
});

test("manual candidate tools come from immutable data, never its executable helper", () => {
  const { spawnSync } = require("node:child_process");
  const os = require("node:os");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "candidate-toolchain-plan-"));
  const env = {...process.env, BASH_ENV: "", GOTOOLCHAIN: "local",
    GIT_AUTHOR_NAME: "Workflow contract", GIT_AUTHOR_EMAIL: "workflow@localhost",
    GIT_COMMITTER_NAME: "Workflow contract", GIT_COMMITTER_EMAIL: "workflow@localhost"};
  const git = (...args) => {
    const result = spawnSync("git", args, {cwd: directory, env, encoding: "utf8"});
    assert.equal(result.status, 0, result.stderr);
    return result.stdout.trim();
  };
  const execute = (name, extra) => spawnSync("bash", ["--noprofile", "--norc", "-p", "-e", "-c", stepScript(name)], {
    cwd: directory, encoding: "utf8", env: {...env, ...extra}
  });
  try {
    git("init", "--quiet", "--initial-branch=master");
    git("remote", "add", "origin", directory);
    fs.mkdirSync(path.join(directory, "scripts"));
    const helper = fs.readFileSync(path.resolve(__dirname, "../../scripts/site_toolchain.py"));
    fs.writeFileSync(path.join(directory, "scripts/site_toolchain.py"), helper);
    fs.writeFileSync(path.join(directory, "versions.json"), JSON.stringify({
      versions: [{id: "latest", archived: false, ref: "master"}]
    }));
    fs.writeFileSync(path.join(directory, "toolchain.json"), JSON.stringify({hugo: "0.170.1", go: "1.27.4"}));
    fs.writeFileSync(path.join(directory, "go.mod"), "module github.com/apache/hugegraph-doc\n\ngo 1.27.4\n");
    git("add", ".");
    git("-c", "core.hooksPath=/dev/null", "commit", "--quiet", "-m", "trusted workflow");
    git("switch", "--quiet", "-c", "candidate");
    fs.writeFileSync(path.join(directory, "toolchain.json"), JSON.stringify({hugo: "0.171.0", go: "1.28.0"}));
    fs.writeFileSync(path.join(directory, "go.mod"), "module github.com/apache/hugegraph-doc\n\ngo 1.28.0\n");
    fs.writeFileSync(path.join(directory, "scripts/site_toolchain.py"), "raise RuntimeError('candidate code executed')\n");
    git("add", ".");
    git("-c", "core.hooksPath=/dev/null", "commit", "--quiet", "-m", "future candidate");
    const sha = git("rev-parse", "HEAD");
    git("switch", "--quiet", "master");
    const output = path.join(directory, "plan-output");
    const plan = execute("Resolve trusted event plan", {
      EVENT_NAME: "workflow_dispatch", EVENT_SHA: git("rev-parse", "HEAD"),
      OPERATION: "staging-next", SCOPE: "latest", CANDIDATE_BRANCH: "candidate",
      CONFIRMATION: "publish asf-staging-oink", GITHUB_REF: "refs/heads/master",
      PRODUCTION_ORIGIN: "https://production.example/", STAGING_ORIGIN: "https://staging.example/",
      GITHUB_OUTPUT: output, RUNNER_TEMP: directory
    });
    assert.equal(plan.status, 0, plan.stderr);
    assert.ok(fs.readFileSync(output, "utf8").includes(`source_sha=${sha}\n`));
    const toolOutput = path.join(directory, "tool-output");
    const tools = execute("Resolve candidate toolchain as data", {SOURCE_SHA: sha, GITHUB_OUTPUT: toolOutput});
    assert.equal(tools.status, 0, tools.stderr);
    assert.equal(fs.readFileSync(toolOutput, "utf8"), "hugo_version=0.171.0\ngo_version=1.28.0\n");
    assert.deepEqual(fs.readFileSync(path.join(directory, "scripts/site_toolchain.py")), helper);
  } finally {
    fs.rmSync(directory, {recursive: true, force: true});
  }
});

test("publication explicitly requires the blocking browser result", () => {
  const { spawnSync } = require("node:child_process");
  const os = require("node:os");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "publication-browser-gate-"));
  assert.match(jobBody("build"), /e2e_result: \$\{\{ steps\.e2e\.outcome \}\}/);
  assert.match(jobBody("publish"), /needs\.build\.outputs\.e2e_result == 'success'/);
  try {
    fs.mkdirSync(path.join(directory, "public-site/build-metadata"), {recursive: true});
    fs.writeFileSync(path.join(directory, "public-site/build-metadata/versions.json"), "{}");
    for (const result of ["success", "failure", "skipped", "cancelled", ""]) {
      const child = spawnSync("bash", ["--noprofile", "--norc", "-p", "-e", "-c", stepScript("Verify fixed publication target")], {
        cwd: directory, env: {...process.env, BASH_ENV: "", E2E_RESULT: result, TARGET: "asf-staging-oink", PREFIX: "staging"}
      });
      assert.equal(child.status === 0, result === "success", result);
    }
  } finally {
    fs.rmSync(directory, {recursive: true, force: true});
  }
});

