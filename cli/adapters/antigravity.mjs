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
  
  // Update antigravity INDEX_TIER1.json and role-skill-index.json
  await updateAntigravityIndex(skill, configDir);
}

async function updateAntigravityIndex(skill, configDir) {
  const indexPath = join(configDir, "INDEX_TIER1.json");
  const roleIndexPath = join(configDir, "role-skill-index.json");
  
  // Update INDEX_TIER1.json
  if (existsSync(indexPath)) {
    const index = JSON.parse(readFileSync(indexPath, "utf-8"));
    const existingIdx = index.skills.findIndex(s => s.name === skill.name);
    const entry = {
      name: skill.name,
      type: "skill-md",
      description: skill.description.length > 100 ? skill.description.slice(0, 97) + "..." : skill.description,
      url: `core/skills/${skill.category}/${skill.name}/SKILL.md`,
      digest: "sha256:placeholder"
    };
    
    if (existingIdx >= 0) {
      index.skills[existingIdx] = entry;
    } else {
      index.skills.push(entry);
    }
    
    index.skills.sort((a, b) => a.name.localeCompare(b.name));
    writeFileSync(indexPath, JSON.stringify(index, null, 2));
  }
  
  // Update role-skill-index.json
  if (existsSync(roleIndexPath)) {
    const roleIndex = JSON.parse(readFileSync(roleIndexPath, "utf-8"));
    if (!roleIndex.skills[skill.name]) {
      roleIndex.skills[skill.name] = {
        name: skill.name,
        category: skill.category,
        description: skill.description,
        roles: skill.owners?.primary || [],
        supporting: skill.owners?.supporting || []
      };
      writeFileSync(roleIndexPath, JSON.stringify(roleIndex, null, 2));
    }
  }
}