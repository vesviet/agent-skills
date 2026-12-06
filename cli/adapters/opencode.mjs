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
  
  // Update .opencode/AGENTS.md with skill reference
  await updateOpencodeAgents(skill, configDir);
}

async function updateOpencodeAgents(skill, configDir) {
  const agentsPath = join(configDir, "AGENTS.md");
  let content = "";
  
  if (existsSync(agentsPath)) {
    content = readFileSync(agentsPath, "utf-8");
  } else {
    content = `# OpenCode Agent Skills\n\nThis file lists available skills for the OpenCode agent.\n\n`;
  }
  
  const skillEntry = `- \`${skill.name}\`: ${skill.description}\n`;
  
  if (!content.includes(skill.name)) {
    content += skillEntry;
    writeFileSync(agentsPath, content);
  }
  
  // Also ensure .opencode/skills/ directory exists
  const skillsIndexDir = join(configDir, "skills");
  mkdirSync(skillsIndexDir, { recursive: true });
}