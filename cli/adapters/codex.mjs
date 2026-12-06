import { copyFileSync, mkdirSync, existsSync, writeFileSync, readdirSync, statSync } from "fs";
import { join, resolve, dirname } from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const PACK_ROOT = resolve(__dirname, "../../..");

export async function install(skill, configDir) {
  const skillsDir = join(configDir, "skills");
  const targetDir = join(skillsDir, skill.name);
  
  mkdirSync(targetDir, { recursive: true });
  
  copyFileSync(skill.skillFile, join(targetDir, "SKILL.md"));
  
  const skillDir = dirname(skill.skillFile);
  const files = readdirSync(skillDir);
  for (const file of files) {
    if (file === "SKILL.md") continue;
    const src = join(skillDir, file);
    const dest = join(targetDir, file);
    if (statSync(src).isFile()) {
      copyFileSync(src, dest);
    }
  }
  
  // Generate .codex-plugin/ skill manifest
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
    capabilities: skill.allowedTools || []
  };
  
  if (!existsSync(manifestFile)) {
    writeFileSync(manifestFile, JSON.stringify(manifest, null, 2));
  }
  
  // Copy SKILL.md to plugin dir
  copyFileSync(skill.skillFile, join(pluginDir, "SKILL.md"));
}