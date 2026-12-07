import { createHash } from "crypto";
import { existsSync, readFileSync, writeFileSync } from "fs";
import { join } from "path";
import { copySkillTree } from "./copy-skill.mjs";

export async function install(skill, configDir) {
  copySkillTree(skill, configDir);
  await updateAntigravityIndex(skill, configDir);
}

function computeSkillDigest(skillFile) {
  const normalized = readFileSync(skillFile).toString("utf8").replace(/\r\n/g, "\n");
  return `sha256:${createHash("sha256").update(normalized, "utf8").digest("hex")}`;
}

function skillRelativeUrl(skill) {
  if (skill.source?.startsWith("overlay:")) {
    const overlayName = skill.source.slice("overlay:".length);
    return `overlays/${overlayName}/skills/${skill.name}/SKILL.md`;
  }
  return `core/skills/${skill.category}/${skill.name}/SKILL.md`;
}

async function updateAntigravityIndex(skill, configDir) {
  const indexPath = join(configDir, "INDEX_TIER1.json");
  const roleIndexPath = join(configDir, "role-skill-index.json");

  if (existsSync(indexPath)) {
    const index = JSON.parse(readFileSync(indexPath, "utf-8"));
    const existingIdx = index.skills.findIndex((s) => s.name === skill.name);
    const entry = {
      name: skill.name,
      type: "skill-md",
      description:
        skill.description.length > 100
          ? skill.description.slice(0, 97) + "..."
          : skill.description,
      url: skillRelativeUrl(skill),
      digest: computeSkillDigest(skill.skillFile),
    };

    if (existingIdx >= 0) {
      index.skills[existingIdx] = entry;
    } else {
      index.skills.push(entry);
    }

    index.skills.sort((a, b) => a.name.localeCompare(b.name));
    writeFileSync(indexPath, JSON.stringify(index, null, 2));
  }

  if (existsSync(roleIndexPath)) {
    const roleIndex = JSON.parse(readFileSync(roleIndexPath, "utf-8"));
    if (!Object.hasOwn(roleIndex.skills, skill.name)) {
      roleIndex.skills[skill.name] = {
        name: skill.name,
        category: skill.category,
        description: skill.description,
        roles: skill.owners?.primary || [],
        supporting: skill.owners?.supporting || [],
      };
      writeFileSync(roleIndexPath, JSON.stringify(roleIndex, null, 2));
    }
  }
}
