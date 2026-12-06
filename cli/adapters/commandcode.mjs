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
  
  // Update .commandcode/skills/ index
  await updateCommandCodeIndex(skill, configDir);
}

async function updateCommandCodeIndex(skill, configDir) {
  const indexDir = join(configDir, "skills");
  mkdirSync(indexDir, { recursive: true });
  
  const indexFile = join(indexDir, "index.json");
  let index = { skills: [] };
  
  if (existsSync(indexFile)) {
    index = JSON.parse(readFileSync(indexFile, "utf-8"));
  }
  
  const existingIdx = index.skills.findIndex(s => s.name === skill.name);
  const entry = {
    name: skill.name,
    description: skill.description,
    category: skill.category,
    path: `.commandcode/skills/${skill.name}/SKILL.md`
  };
  
  if (existingIdx >= 0) {
    index.skills[existingIdx] = entry;
  } else {
    index.skills.push(entry);
  }
  
  index.skills.sort((a, b) => a.name.localeCompare(b.name));
  writeFileSync(indexFile, JSON.stringify(index, null, 2));
}