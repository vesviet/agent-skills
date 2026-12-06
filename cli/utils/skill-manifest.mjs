import { readFileSync, readdirSync, statSync, existsSync } from "fs";
import { join, resolve, dirname } from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const PACK_ROOT = resolve(__dirname, "../../");

function parseFrontmatter(content) {
  const lines = content.split("\n");
  if (lines[0]?.trim() !== "---") return { meta: {}, body: content };
  
  let i = 1;
  const meta = {};
  while (i < lines.length && lines[i]?.trim() !== "---") {
    const line = lines[i];
    const match = line.match(/^(\w+):\s*(.*)$/);
    if (match) {
      let value = match[2].trim();
      if (value.startsWith("[") && value.endsWith("]")) {
        try {
          value = JSON.parse(value);
        } catch {
          value = value.slice(1, -1).split(",").map(s => s.trim().replace(/['"]/g, ""));
        }
      } else if (value.startsWith('"') && value.endsWith('"')) {
        value = value.slice(1, -1);
      }
      meta[match[1]] = value;
    }
    i++;
  }
  
  return {
    meta,
    body: lines.slice(i + 1).join("\n")
  };
}

function getSkillCategory(skillPath) {
  const parts = skillPath.split("/");
  const skillsIdx = parts.indexOf("skills");
  if (skillsIdx !== -1 && skillsIdx + 1 < parts.length) {
    return parts[skillsIdx + 1];
  }
  return "foundation";
}

export async function loadSkillManifest(packPath = PACK_ROOT) {
  const skills = [];
  
  // Core skills
  const coreSkillsDir = join(packPath, "core", "skills");
  if (await dirExists(coreSkillsDir)) {
    const coreSkills = await scanSkillsDir(coreSkillsDir, "core");
    skills.push(...coreSkills);
  }
  
  // Overlay skills
  const overlaysDir = join(packPath, "overlays");
  if (await dirExists(overlaysDir)) {
    const overlayDirs = readdirSync(overlaysDir);
    for (const overlay of overlayDirs) {
      const overlaySkillsDir = join(overlaysDir, overlay, "skills");
      if (await dirExists(overlaySkillsDir)) {
        const overlaySkills = await scanSkillsDir(overlaySkillsDir, `overlay:${overlay}`);
        skills.push(...overlaySkills);
      }
    }
  }
  
  return {
    name: "agent-skills",
    version: "6.0.0",
    skills,
    generatedAt: new Date().toISOString()
  };
}

async function dirExists(path) {
  try {
    const stat = statSync(path);
    return stat.isDirectory();
  } catch {
    return false;
  }
}

async function scanSkillsDir(skillsDir, source) {
  const skills = [];
  const categories = readdirSync(skillsDir);
  
  for (const category of categories) {
    const categoryPath = join(skillsDir, category);
    if (!statSync(categoryPath).isDirectory()) continue;
    
    const skillDirs = readdirSync(categoryPath);
    for (const skillDir of skillDirs) {
      const skillPath = join(categoryPath, skillDir);
      const skillFile = join(skillPath, "SKILL.md");
      
      if (!statSync(skillPath).isDirectory() || !existsSync(skillFile)) continue;
      
      try {
        const content = readFileSync(skillFile, "utf-8");
        const { meta } = parseFrontmatter(content);
        
        skills.push({
          name: meta.name || skillDir,
          description: meta.description || "",
          version: meta.version || "1.0.0",
          category,
          tags: meta.tags || [],
          allowedTools: meta["allowed-tools"] || [],
          owners: meta.owners || {},
          source,
          path: skillPath,
          skillFile
        });
      } catch (err) {
        console.warn(`Failed to parse ${skillFile}: ${err.message}`);
      }
    }
  }
  
  return skills;
}