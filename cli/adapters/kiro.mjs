import { copyFileSync, mkdirSync, existsSync, writeFileSync, readFileSync, readdirSync, statSync } from "fs";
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
  
  // Update .kiro/steering/agent-skills.md
  await updateKiroSteering(skill, configDir);
}

async function updateKiroSteering(skill, configDir) {
  const steeringPath = join(configDir, "steering", "agent-skills.md");
  let content = "";
  
  if (existsSync(steeringPath)) {
    content = readFileSync(steeringPath, "utf-8");
  } else {
    content = `# Kiro Agent Skills Steering

This file defines the skills available to the Kiro agent.

## Skills

`;
  }
  
  const skillEntry = `- **${skill.name}**: ${skill.description}\n`;
  
  if (!content.includes(skill.name)) {
    content += skillEntry;
    writeFileSync(steeringPath, content);
  }
  
  // Also create .kiro/skills/ directory
  const skillsIndexDir = join(configDir, "skills");
  mkdirSync(skillsIndexDir, { recursive: true });
}