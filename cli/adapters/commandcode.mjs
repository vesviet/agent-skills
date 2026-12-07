import { existsSync, mkdirSync, readFileSync, writeFileSync } from "fs";
import { join } from "path";
import { copySkillTree } from "./copy-skill.mjs";

export async function install(skill, configDir) {
  copySkillTree(skill, configDir);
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

  const existingIdx = index.skills.findIndex((s) => s.name === skill.name);
  const entry = {
    name: skill.name,
    description: skill.description,
    category: skill.category,
    path: `.commandcode/skills/${skill.name}/SKILL.md`,
  };

  if (existingIdx >= 0) {
    index.skills[existingIdx] = entry;
  } else {
    index.skills.push(entry);
  }

  index.skills.sort((a, b) => a.name.localeCompare(b.name));
  writeFileSync(indexFile, JSON.stringify(index, null, 2));
}
