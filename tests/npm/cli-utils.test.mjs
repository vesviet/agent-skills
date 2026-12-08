import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { loadSkillManifest } from "../../cli/utils/skill-manifest.mjs";
import { detectPlatform, getPlatformConfigDir, listPlatforms } from "../../cli/utils/platform-detect.mjs";
import { copySkillToPlatform } from "../../cli/adapters/index.mjs";

test("loadSkillManifest discovers all 199 skills including overlays and parses owners/allowed-tools", async () => {
  const expectedVersion = (await readFile(new URL("../../VERSION", import.meta.url), "utf-8")).trim();
  const manifest = await loadSkillManifest();
  assert.equal(manifest.version, expectedVersion);
  assert.equal(manifest.skills.length, 199);

  const coreSkills = manifest.skills.filter((s) => s.source === "core");
  const overlaySkills = manifest.skills.filter((s) => s.source.startsWith("overlay:"));
  assert.equal(coreSkills.length, 185);
  assert.equal(overlaySkills.length, 14);

  const doubt = manifest.skills.find((s) => s.name === "doubt-driven-development");
  assert.ok(doubt, "doubt-driven-development should be loaded");
  assert.ok(doubt.allowedTools.includes("read_file"));
  assert.deepEqual(doubt.owners.primary, ["security-engineer", "reviewer"]);
});

test("platform-detect honors global flag, avoids double-segment markers, and rejects unknown platform", async (t) => {
  const fakeHome = await mkdtemp(path.join(tmpdir(), "agent-skills-pdetect-"));
  t.after(() => rm(fakeHome, { recursive: true, force: true }));

  const prevHome = process.env.HOME;
  const prevProfile = process.env.USERPROFILE;
  process.env.HOME = fakeHome;
  process.env.USERPROFILE = fakeHome;
  t.after(() => {
    if (prevHome === undefined) delete process.env.HOME;
    else process.env.HOME = prevHome;
    if (prevProfile === undefined) delete process.env.USERPROFILE;
    else process.env.USERPROFILE = prevProfile;
  });

  assert.deepEqual(await detectPlatform(), []);
  await mkdir(path.join(fakeHome, ".claude"), { recursive: true });
  await writeFile(path.join(fakeHome, ".claude", "settings.json"), "{}", "utf8");
  assert.deepEqual(await detectPlatform(), ["claude-code"]);

  const localDir = getPlatformConfigDir("cursor", false);
  const globalDir = getPlatformConfigDir("cursor", true);
  assert.notEqual(localDir, globalDir);
  assert.throws(() => getPlatformConfigDir("auto"), /Unknown platform/);
  assert.equal(listPlatforms().length, 10);
});

test("cli adapters install subdirectories recursively and write valid kiro/antigravity outputs", async (t) => {
  const base = await mkdtemp(path.join(tmpdir(), "agent-skills-cli-adapters-"));
  t.after(() => rm(base, { recursive: true, force: true }));

  const manifest = await loadSkillManifest();
  const skill = manifest.skills.find((s) => s.name === "doubt-driven-development");
  assert.ok(skill);

  const kiroDir = path.join(base, "kiro");
  await copySkillToPlatform(skill, "kiro", kiroDir);
  assert.ok(existsSync(path.join(kiroDir, "skills", skill.name, "SKILL.md")));
  assert.ok(existsSync(path.join(kiroDir, "skills", skill.name, "references", "testing-patterns.md")));
  const steering = await readFile(path.join(kiroDir, "steering", "agent-skills.md"), "utf8");
  assert.ok(steering.includes(`- **${skill.name}**:`));

  const agDir = path.join(base, "antigravity");
  await mkdir(agDir, { recursive: true });
  await writeFile(path.join(agDir, "INDEX_TIER1.json"), JSON.stringify({ skills: [] }), "utf8");
  await copySkillToPlatform(skill, "antigravity", agDir);
  const tier1 = JSON.parse(await readFile(path.join(agDir, "INDEX_TIER1.json"), "utf8"));
  assert.equal(tier1.skills.length, 1);
  assert.match(tier1.skills[0].digest, /^sha256:[a-f0-9]{64}$/);
  assert.equal(tier1.skills[0].url, "core/skills/foundation/doubt-driven-development/SKILL.md");
});
