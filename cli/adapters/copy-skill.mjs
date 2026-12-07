import { cpSync, mkdirSync } from "fs";
import { dirname, join } from "path";

export function copySkillTree(skill, configDir) {
  const skillsDir = join(configDir, "skills");
  const targetDir = join(skillsDir, skill.name);
  mkdirSync(targetDir, { recursive: true });
  cpSync(dirname(skill.skillFile), targetDir, { recursive: true });
  return targetDir;
}
