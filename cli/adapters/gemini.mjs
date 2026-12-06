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
  
  // Generate .gemini/commands/ wrapper
  await generateGeminiCommand(skill, configDir);
}

async function generateGeminiCommand(skill, configDir) {
  const commandsDir = join(configDir, "commands");
  mkdirSync(commandsDir, { recursive: true });
  
  const commandFile = join(commandsDir, `${skill.name}.toml`);
  
  const content = `[command]
name = "${skill.name}"
description = "${skill.description.replace(/"/g, '\\"')}"
skill_path = ".gemini/skills/${skill.name}/SKILL.md"
`;

  if (!existsSync(commandFile)) {
    writeFileSync(commandFile, content);
  }
}