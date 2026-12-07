import { copyFileSync, existsSync, mkdirSync, writeFileSync } from "fs";
import { join } from "path";
import { copySkillTree } from "./copy-skill.mjs";

export async function install(skill, configDir) {
  copySkillTree(skill, configDir);
  await generateCodexPlugin(skill, configDir);
}

async function generateCodexPlugin(skill, configDir) {
  const pluginDir = join(configDir, ".codex-plugin", "skills", skill.name);
  mkdirSync(pluginDir, { recursive: true });

  const manifestFile = join(pluginDir, "manifest.json");
  const manifest = {
    name: skill.name,
    version: skill.version || "1.0.0",
    description: skill.description,
    category: skill.category,
    entryPoint: "SKILL.md",
    capabilities: skill.allowedTools || [],
  };

  if (!existsSync(manifestFile)) {
    writeFileSync(manifestFile, JSON.stringify(manifest, null, 2));
  }

  copyFileSync(skill.skillFile, join(pluginDir, "SKILL.md"));
}
