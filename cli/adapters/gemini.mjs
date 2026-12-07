import { existsSync, mkdirSync, writeFileSync } from "fs";
import { join } from "path";
import { copySkillTree } from "./copy-skill.mjs";

export async function install(skill, configDir) {
  copySkillTree(skill, configDir);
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
