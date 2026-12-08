import { test } from "node:test";
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { mkdir, mkdtemp, readFile, readdir, realpath, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const exec = promisify(execFile);
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const CLI = path.join(ROOT, "bin", "agent-skills.mjs");

const run = (args) => exec(process.execPath, [CLI, ...args], { cwd: ROOT });

const pkg = JSON.parse(await readFile(path.join(ROOT, "package.json"), "utf8"));

test("list --json returns the pack catalog", async () => {
  const { stdout } = await run(["list", "--json"]);
  const data = JSON.parse(stdout);
  assert.equal(data.pack_version, pkg.version);
  assert.ok(data.skills.length >= 150, `expected a large catalog, got ${data.skills.length}`);
  for (const skill of data.skills) {
    assert.match(skill.name, /^[a-z0-9-]+$/);
    assert.ok(skill.source, `skill ${skill.name} has a source`);
  }
  assert.ok(data.skills.some((s) => s.name === "tune-game-feel" && s.taxonomy === "gamedev"));
  assert.ok(data.skills.some((s) => s.source !== "core"), "overlay skills are listed");
  assert.equal(data.roles.length, 40);
  assert.equal(data.workflows.length, 29);
});

test("--version prints the pack version", async () => {
  const { stdout } = await run(["--version"]);
  assert.equal(stdout.trim(), pkg.version);
});

test("list --taxonomy filters skills only", async () => {
  const { stdout } = await run(["list", "--json", "--taxonomy", "gamedev"]);
  const data = JSON.parse(stdout);
  assert.ok(data.skills.length >= 1);
  assert.ok(data.skills.every((s) => s.taxonomy === "gamedev"));
  assert.equal(data.roles.length, 0);
  assert.equal(data.workflows.length, 0);
});

test("install copies selected taxonomy into --path", async (t) => {
  const dest = await mkdtemp(path.join(tmpdir(), "agent-skills-"));
  t.after(() => rm(dest, { recursive: true, force: true }));

  const { stdout } = await run(["install", "--json", "--path", dest, "--taxonomy", "gamedev"]);
  const data = JSON.parse(stdout);
  assert.equal(data.target, dest);

  const listed = JSON.parse((await run(["list", "--json", "--taxonomy", "gamedev"])).stdout);
  assert.equal(data.installed.length, listed.skills.length);

  const onDisk = await readdir(dest, { withFileTypes: true });
  const dirs = onDisk.filter((e) => e.isDirectory());
  assert.equal(dirs.length, listed.skills.length);
  const tuneFeel = await readFile(path.join(dest, "tune-game-feel", "SKILL.md"), "utf8");
  assert.match(tuneFeel, /^---$/m);
});

test("install --skill copies exactly the named skills", async (t) => {
  const dest = await mkdtemp(path.join(tmpdir(), "agent-skills-"));
  t.after(() => rm(dest, { recursive: true, force: true }));

  const { stdout } = await run(["install", "--json", "--path", dest, "--skill", "tune-game-feel,write-use-cases"]);
  const data = JSON.parse(stdout);
  assert.deepEqual(
    data.installed.map((s) => s.name).sort(),
    ["tune-game-feel", "write-use-cases"]
  );
  const entries = await readdir(dest);
  assert.equal(entries.length, 2);
});

test("unknown skill names fail with exit 1", async () => {
  await assert.rejects(
    run(["install", "--path", "unused", "--skill", "no-such-skill"]),
    (error) => error.code === 1 && /no-such-skill/.test(error.stderr)
  );
});

test("missing destination is a usage error (exit 2)", async () => {
  await assert.rejects(run(["install"]), (error) => error.code === 2);
});

function extractTopLevelJson(text) {
  const match = text.match(/^\s*[\[{]/m);
  if (!match || match.index === undefined) {
    throw new Error(`No JSON payload found in npm pack output: ${text.slice(0, 200)}`);
  }
  const start = text.indexOf(match[0].trimStart(), match.index);
  const openCh = text[start];
  const closeCh = openCh === "[" ? "]" : "}";
  let depth = 0;
  let inString = false;
  let escaped = false;
  for (let i = start; i < text.length; i++) {
    const ch = text[i];
    if (escaped) {
      escaped = false;
      continue;
    }
    if (ch === "\\" && inString) {
      escaped = true;
      continue;
    }
    if (ch === '"') {
      inString = !inString;
      continue;
    }
    if (!inString) {
      if (ch === openCh) depth++;
      else if (ch === closeCh && --depth === 0) {
        return text.slice(start, i + 1);
      }
    }
  }
  throw new Error("Unterminated JSON payload in npm pack output");
}

test("npm pack excludes reports directory and scratch artifacts", async () => {
  const npmBin = process.platform === "win32" ? "npm.cmd" : "npm";
  const { stdout } = await exec(
    npmBin,
    ["pack", "--dry-run", "--json", "--ignore-scripts", "--loglevel=silent"],
    { cwd: ROOT, shell: process.platform === "win32", maxBuffer: 10 * 1024 * 1024 }
  );
  const parsed = JSON.parse(extractTopLevelJson(stdout));
  const packInfo = Array.isArray(parsed)
    ? parsed[0]
    : Array.isArray(parsed?.files)
      ? parsed
      : parsed?.[pkg.name] ?? Object.values(parsed ?? {}).find((v) => v && Array.isArray(v.files));
  assert.ok(packInfo && Array.isArray(packInfo.files), "expected files list in npm pack output");
  const files = packInfo.files.map((f) => f.path);
  assert.ok(!files.some((f) => f.startsWith("reports/")), "reports/ must be cleanly excluded from npm package");
  assert.ok(!files.some((f) => f.startsWith("tests/")), "tests/ must be cleanly excluded from npm package");
  assert.ok(!files.some((f) => f.includes("__pycache__") || f.endsWith(".pyc")), "__pycache__ and .pyc files must be excluded from npm package");
});

const runIn = (args, { cwd = ROOT, env = process.env } = {}) =>
  exec(process.execPath, [CLI, ...args], { cwd, env });

function makeIsolatedEnv(homeDir, { omitHome = false, emptyHome = false } = {}) {
  const env = { ...process.env };
  for (const k of Object.keys(env)) {
    const up = k.toUpperCase();
    if (up === "HOME" || up === "USERPROFILE") {
      delete env[k];
    }
  }
  if (emptyHome) {
    env.HOME = "";
  } else if (!omitHome) {
    env.HOME = homeDir;
  }
  env.USERPROFILE = homeDir;
  return env;
}

test("--help documents all 6 targets, --preset, --presets, --config, and --list-presets", async () => {
  const { stdout } = await run(["--help"]);
  for (const token of ["antigravity", "claude", "cursor", "codex", "zcode", "generic", "--preset", "--presets", "--config", "--list-presets"]) {
    assert.ok(stdout.includes(token), `expected --help to include ${token}`);
  }
});

test("install supports all 6 --target destinations", async (t) => {
  const base = await mkdtemp(path.join(tmpdir(), "agent-skills-targets-"));
  t.after(() => rm(base, { recursive: true, force: true }));

  const homeDir = path.join(base, "home");
  const cwdDir = path.join(base, "cwd");
  await mkdir(homeDir, { recursive: true });
  await mkdir(cwdDir, { recursive: true });
  const env = makeIsolatedEnv(homeDir);

  const expected = {
    antigravity: path.join(homeDir, ".gemini", "config", "plugins", "agent-skills", "skills"),
    claude: path.join(homeDir, ".claude", "skills"),
    cursor: path.join(homeDir, ".cursor", "skills"),
    codex: path.join(homeDir, ".codex", "skills"),
    zcode: path.join(homeDir, ".zcode", "skills"),
    generic: path.join(cwdDir, "agent-skills"),
  };

  for (const [target, expectedDir] of Object.entries(expected)) {
    const { stdout } = await runIn(
      ["install", "--target", target, "--skill", "write-tests", "--json"],
      { cwd: cwdDir, env }
    );
    const data = JSON.parse(stdout);
    assert.equal(await realpath(data.target), await realpath(expectedDir));
    const skillMd = await readFile(path.join(expectedDir, "write-tests", "SKILL.md"), "utf8");
    assert.match(skillMd, /^---$/m);
  }
});

test("install falls back to USERPROFILE when HOME is unset or empty", async (t) => {
  const base = await mkdtemp(path.join(tmpdir(), "agent-skills-home-"));
  t.after(() => rm(base, { recursive: true, force: true }));

  for (const mode of [{ omitHome: true }, { emptyHome: true }]) {
    const homeDir = path.join(base, mode.omitHome ? "omit" : "empty");
    await mkdir(homeDir, { recursive: true });
    const env = makeIsolatedEnv(homeDir, mode);
    const { stdout } = await runIn(
      ["install", "--target", "cursor", "--skill", "write-tests", "--json"],
      { cwd: base, env }
    );
    const data = JSON.parse(stdout);
    assert.equal(path.resolve(data.target), path.resolve(path.join(homeDir, ".cursor", "skills")));
  }
});

test("install fails with exit 2 when both HOME and USERPROFILE are missing or empty", async () => {
  const env = { ...process.env };
  for (const k of Object.keys(env)) {
    const up = k.toUpperCase();
    if (up === "HOME" || up === "USERPROFILE") {
      delete env[k];
    }
  }
  env.HOME = "";
  env.USERPROFILE = "";
  await assert.rejects(
    runIn(["install", "--target", "claude", "--skill", "write-tests"], { env }),
    (error) => error.code === 2
  );
});

test("install --preset installs exact preset skills for review, security-audit, and full", async (t) => {
  const base = await mkdtemp(path.join(tmpdir(), "agent-skills-presets-"));
  t.after(() => rm(base, { recursive: true, force: true }));
  const presetsRaw = JSON.parse(await readFile(path.join(ROOT, "core", "policies", "harness-presets.json"), "utf8"));
  const presets = presetsRaw.presets ?? presetsRaw;

  for (const presetName of ["review", "security-audit", "full"]) {
    const dest = path.join(base, presetName);
    const { stdout } = await run(["install", "--path", dest, "--preset", presetName, "--json"]);
    const data = JSON.parse(stdout);
    assert.equal(data.preset, presetName);
    const installedNames = data.installed.map((s) => s.name).sort();
    const expectedNames = [...presets[presetName].skills].sort();
    assert.deepEqual(installedNames, expectedNames);
  }
});

test("list --list-presets, list --presets, and list --preset return expected preset catalog", async () => {
  const { stdout: listOut } = await run(["list", "--list-presets", "--json"]);
  const listData = JSON.parse(listOut);
  assert.equal(listData.total_catalog_skills, 199);
  assert.ok(listData.presets.some((p) => p.name === "review" && p.skill_count === 8));
  assert.ok(listData.presets.some((p) => p.name === "security-audit" && p.skill_count === 11));

  const { stdout: aliasOut } = await run(["list", "--presets", "--json"]);
  const aliasData = JSON.parse(aliasOut);
  assert.deepEqual(aliasData, listData);

  const { stdout: presetOut } = await run(["list", "--preset", "review", "--json"]);
  const presetData = JSON.parse(presetOut);
  assert.equal(presetData.preset, "review");
  assert.equal(presetData.skills.length, 8);
  assert.equal(presetData.roles.length, 3);
});

test("install --config and auto-discovered .agent-skills.yaml handle exclude_skills, precedence, and malformed YAML", async (t) => {
  const base = await mkdtemp(path.join(tmpdir(), "agent-skills-cfg-"));
  t.after(() => rm(base, { recursive: true, force: true }));

  const homeDir = path.join(base, "home");
  const cwdDir = path.join(base, "repo");
  await mkdir(homeDir, { recursive: true });
  await mkdir(cwdDir, { recursive: true });
  const env = makeIsolatedEnv(homeDir);

  const cfgPath = path.join(cwdDir, ".agent-skills.yaml");
  await writeFile(
    cfgPath,
    [
      "---",
      "# Repo scoped config",
      "profile: review",
      "target: cursor",
      "skills: [",
      '  "write-tests",',
      "]",
      "exclude_skills:",
      "  - design-review",
      "...",
    ].join("\n"),
    "utf8"
  );

  // Auto-discovered .agent-skills.yaml installs to cursor target with exclude_skills applied
  const { stdout: autoOut } = await runIn(["install", "--json"], { cwd: cwdDir, env });
  const autoData = JSON.parse(autoOut);
  assert.equal(path.resolve(autoData.target), path.resolve(path.join(homeDir, ".cursor", "skills")));
  const autoNames = autoData.installed.map((s) => s.name);
  assert.ok(autoNames.includes("write-tests"));
  assert.ok(!autoNames.includes("design-review"));

  // Explicit --skill without --config/--preset still installs requested skill even if .agent-skills.yaml exists in cwd
  const skillDest = path.join(base, "skill-override");
  const { stdout: skillOverrideOut } = await runIn(
    ["install", "--path", skillDest, "--skill", "design-review", "--json"],
    { cwd: cwdDir, env }
  );
  const skillOverrideData = JSON.parse(skillOverrideOut);
  assert.deepEqual(
    skillOverrideData.installed.map((s) => s.name),
    ["design-review"]
  );

  // CLI --preset overrides config profile; --path overrides config target
  const explicitDest = path.join(base, "override-dest");
  const { stdout: overrideOut } = await runIn(
    ["install", "--config", cfgPath, "--preset", "security-audit", "--path", explicitDest, "--json"],
    { cwd: base, env }
  );
  const overrideData = JSON.parse(overrideOut);
  assert.equal(overrideData.preset, "security-audit");
  assert.equal(path.resolve(overrideData.target), path.resolve(explicitDest));
  assert.ok(overrideData.installed.some((s) => s.name === "security-audit"));

  // Malformed YAML (tabs or unclosed bracket) exits with code 2
  const badYaml = path.join(base, "bad-tabs.yaml");
  await writeFile(badYaml, "preset: review\nskills:\n\t- write-tests\n", "utf8");
  await assert.rejects(
    runIn(["install", "--path", explicitDest, "--config", badYaml], { cwd: base, env }),
    (error) => error.code === 2
  );

  const unclosedYaml = path.join(base, "unclosed.yaml");
  await writeFile(unclosedYaml, "skills: [write-tests\n", "utf8");
  await assert.rejects(
    runIn(["install", "--path", explicitDest, "--config", unclosedYaml], { cwd: base, env }),
    (error) => error.code === 2
  );

  // Missing explicit --config exits with code 1
  await assert.rejects(
    runIn(["install", "--path", explicitDest, "--config", path.join(base, "missing.yaml")], { cwd: base, env }),
    (error) => error.code === 1
  );
});

test("unknown --target exits 2 and unknown --preset exits 1", async () => {
  await assert.rejects(
    run(["install", "--target", "unknown-ide", "--skill", "write-tests"]),
    (error) => error.code === 2
  );
  await assert.rejects(
    run(["install", "--path", "unused", "--preset", "no-such-preset"]),
    (error) => error.code === 1
  );
});

test("--path overrides --target and list --config supports taxonomies expansion and fail-closed validation", async (t) => {
  const base = await mkdtemp(path.join(tmpdir(), "agent-skills-extra-"));
  t.after(() => rm(base, { recursive: true, force: true }));

  const homeDir = path.join(base, "home");
  const explicitDest = path.join(base, "explicit-dest");
  await mkdir(homeDir, { recursive: true });
  const env = makeIsolatedEnv(homeDir);

  const { stdout: pathOut } = await runIn(
    ["install", "--target", "claude", "--path", explicitDest, "--preset", "debug", "--json"],
    { cwd: base, env }
  );
  const pathData = JSON.parse(pathOut);
  assert.equal(path.resolve(pathData.target), path.resolve(explicitDest));
  assert.equal(pathData.preset, "debug");
  assert.ok(pathData.installed.some((s) => s.name === "systematic-debugging"));

  const taxCfg = path.join(base, "tax-only.yaml");
  await writeFile(taxCfg, "taxonomies:\n  - gamedev\n", "utf8");
  const { stdout: listCfgOut } = await runIn(["list", "--config", taxCfg, "--json"], { cwd: base, env });
  const listCfgData = JSON.parse(listCfgOut);
  assert.ok(listCfgData.skills.length >= 1);
  assert.ok(listCfgData.skills.every((s) => s.taxonomy === "gamedev"));

  const conflictCfg = path.join(base, "conflict.yaml");
  await writeFile(conflictCfg, "preset: review\nprofile: debug\n", "utf8");
  await assert.rejects(
    runIn(["list", "--config", conflictCfg], { cwd: base, env }),
    (error) => error.code === 1
  );

  const badKeyCfg = path.join(base, "badkey.yaml");
  await writeFile(badKeyCfg, "unknown_key: true\n", "utf8");
  await assert.rejects(
    runIn(["install", "--path", explicitDest, "--config", badKeyCfg], { cwd: base, env }),
    (error) => error.code === 1
  );

  await assert.rejects(
    runIn(["install", "--path", "   ", "--skill", "write-tests"], { cwd: base, env }),
    (error) => error.code === 2
  );
});

test("empty or whitespace-only CLI value flags fail closed with exit 2", async (t) => {
  const base = await mkdtemp(path.join(tmpdir(), "agent-skills-empty-flags-"));
  t.after(() => rm(base, { recursive: true, force: true }));

  const homeDir = path.join(base, "home");
  const cwdDir = path.join(base, "cwd");
  await mkdir(homeDir, { recursive: true });
  await mkdir(cwdDir, { recursive: true });
  const env = makeIsolatedEnv(homeDir);

  await writeFile(path.join(cwdDir, ".agent-skills.yaml"), "preset: review\ntarget: cursor\n", "utf8");

  for (const args of [
    ["list", "--config", ""],
    ["list", "--config", "   "],
    ["list", "--preset", ""],
    ["list", "--preset", "   "],
    ["list", "--taxonomy", ""],
    ["list", "--taxonomy", "   "],
  ]) {
    await assert.rejects(
      runIn(args, { cwd: cwdDir, env }),
      (error) => error.code === 2,
      `expected exit 2 for ${args.join(" ")}`
    );
  }

  for (const [flag, val] of [
    ["--skill", ""],
    ["--skill", "   "],
    ["--taxonomy", ""],
    ["--taxonomy", "  "],
    ["--preset", ""],
    ["--preset", "\t "],
    ["--config", ""],
    ["--config", "   "],
    ["--target", ""],
    ["--path", ""],
  ]) {
    const dest = path.join(base, `dest-${flag.slice(2)}-${val.length}`);
    const args =
      flag === "--path"
        ? ["install", "--path", val, "--skill", "write-tests"]
        : flag === "--target"
          ? ["install", "--target", val, "--skill", "write-tests"]
          : ["install", "--path", dest, flag, val];
    await assert.rejects(
      runIn(args, { cwd: cwdDir, env }),
      (error) => error.code === 2,
      `expected exit 2 for ${flag} ${JSON.stringify(val)}`
    );
    const installed = await readdir(dest).catch(() => []);
    assert.equal(installed.length, 0, `expected 0 installed files for ${flag} ${JSON.stringify(val)}`);
  }
});

test("malformed quoted YAML scalars and flow lists exit 2 while valid quoted YAML passes", async (t) => {
  const base = await mkdtemp(path.join(tmpdir(), "agent-skills-bad-yaml-"));
  t.after(() => rm(base, { recursive: true, force: true }));

  const badSamples = [
    ["mid-double-quote.yaml", 'preset: "rev"iew"\n'],
    ["missing-comma-flow.yaml", 'skills: ["write-tests" "review-code"]\n'],
    ["mixed-unquoted-flow.yaml", 'skills: [write-tests "review-code"]\n'],
    ["double-comma-flow.yaml", 'skills: ["write-tests", , "review-code"]\n'],
    ["mid-single-quote.yaml", "preset: 'rev'iew'\n"],
  ];

  for (const [name, content] of badSamples) {
    const cfgPath = path.join(base, name);
    await writeFile(cfgPath, content, "utf8");
    await assert.rejects(
      run(["list", "--config", cfgPath]),
      (error) => error.code === 2,
      `expected YamlParseError (exit 2) for ${name}`
    );
  }

  const validCfg = path.join(base, "valid-quoted.yaml");
  await writeFile(validCfg, 'skills: ["write-tests", \'review-code\']\n', "utf8");
  const { stdout } = await run(["list", "--config", validCfg, "--json"]);
  const data = JSON.parse(stdout);
  assert.deepEqual(
    data.skills.map((s) => s.name).sort(),
    ["review-code", "write-tests"]
  );
});

test("comments-only .agent-skills.yaml resolves full preset (199 skills)", async (t) => {
  const base = await mkdtemp(path.join(tmpdir(), "agent-skills-empty-cfg-"));
  t.after(() => rm(base, { recursive: true, force: true }));

  const cfgPath = path.join(base, ".agent-skills.yaml");
  await writeFile(cfgPath, "---\n# comments-only config\n...\n", "utf8");

  const { stdout: listOut } = await run(["list", "--config", cfgPath, "--json"]);
  const listData = JSON.parse(listOut);
  assert.equal(listData.preset, "full");
  assert.equal(listData.skills.length, 199);
  assert.equal(listData.roles.length, 40);

  const dest = path.join(base, "installed");
  const { stdout: installOut } = await run(["install", "--path", dest, "--config", cfgPath, "--json"]);
  const installData = JSON.parse(installOut);
  assert.equal(installData.preset, "full");
  assert.equal(installData.installed.length, 199);
});

test("empty hook_profile or target in YAML fails exit 1 while empty preset falls back to profile", async (t) => {
  const base = await mkdtemp(path.join(tmpdir(), "agent-skills-yaml-empty-fields-"));
  t.after(() => rm(base, { recursive: true, force: true }));

  const emptyHpCfg = path.join(base, "empty-hp.yaml");
  await writeFile(emptyHpCfg, 'preset: review\nhook_profile: ""\n', "utf8");
  await assert.rejects(
    run(["list", "--config", emptyHpCfg, "--json"]),
    (error) => error.code === 1 && /hook_profile/.test(error.stderr)
  );

  const emptyTgtCfg = path.join(base, "empty-tgt.yaml");
  await writeFile(emptyTgtCfg, 'preset: review\ntarget: ""\n', "utf8");
  await assert.rejects(
    run(["list", "--config", emptyTgtCfg, "--json"]),
    (error) => error.code === 1 && /target/.test(error.stderr)
  );

  const emptyPresetCfg = path.join(base, "empty-preset-profile.yaml");
  await writeFile(emptyPresetCfg, 'preset: ""\nprofile: review\n', "utf8");
  const { stdout: listOut } = await run(["list", "--config", emptyPresetCfg, "--json"]);
  const listData = JSON.parse(listOut);
  assert.equal(listData.preset, "review");
  assert.equal(listData.skills.length, 8);
  assert.equal(listData.roles.length, 3);

  const dest = path.join(base, "review-dest");
  const { stdout: installOut } = await run(["install", "--path", dest, "--config", emptyPresetCfg, "--json"]);
  const installData = JSON.parse(installOut);
  assert.equal(installData.preset, "review");
  assert.equal(installData.installed.length, 8);

  const nullFieldsCfg = path.join(base, "null-fields.yaml");
  await writeFile(nullFieldsCfg, 'preset: review\nprofile: ""\nhook_profile: null\ntarget: null\n', "utf8");
  const { stdout: nullOut } = await run(["list", "--config", nullFieldsCfg, "--json"]);
  const nullData = JSON.parse(nullOut);
  assert.equal(nullData.preset, "review");
  assert.equal(nullData.skills.length, 8);
});

test("YAML __proto__ keys fail closed without prototype pollution or file installation", async (t) => {
  const base = await mkdtemp(path.join(tmpdir(), "agent-skills-yaml-proto-"));
  t.after(() => rm(base, { recursive: true, force: true }));

  const homeDir = path.join(base, "home");
  await mkdir(homeDir, { recursive: true });
  const env = makeIsolatedEnv(homeDir);

  const cases = [
    ["proto-scalar.yaml", "__proto__: polluted\n", /__proto__/],
    [
      "proto-nested.yaml",
      "__proto__:\n  preset: review\n  hook_profile: evil\n  bogus_key: 123\n",
      /__proto__/,
    ],
    ["proto-quoted.yaml", '"__proto__": polluted\n', /__proto__/],
    ["proto-list-item.yaml", "skills:\n  - __proto__: polluted\n", /skills/],
    ["empty-obj-key.yaml", "{}: polluted\n", /YAML parse error/, 2],
    ["empty-obj-list-key.yaml", "skills:\n  - {}: polluted\n", /YAML parse error/, 2],
  ];

  for (const [name, content, stderrPattern, expectedCode] of cases) {
    const cfgPath = path.join(base, name);
    await writeFile(cfgPath, content, "utf8");

    await assert.rejects(
      runIn(["list", "--config", cfgPath, "--json"], { cwd: base, env }),
      (error) =>
        (expectedCode !== undefined ? error.code === expectedCode : error.code === 1 || error.code === 2) &&
        stderrPattern.test(error.stderr) &&
        !/TypeError/.test(error.stderr),
      `expected fail-closed list exit for ${name}`
    );

    const dest = path.join(base, `dest-${name}`);
    await assert.rejects(
      runIn(["install", "--path", dest, "--config", cfgPath, "--json"], { cwd: base, env }),
      (error) =>
        (expectedCode !== undefined ? error.code === expectedCode : error.code === 1 || error.code === 2) &&
        stderrPattern.test(error.stderr) &&
        !/TypeError/.test(error.stderr),
      `expected fail-closed install exit for ${name}`
    );
    const installed = await readdir(dest).catch(() => []);
    assert.equal(installed.length, 0, `expected 0 installed files for ${name}`);
  }
});



