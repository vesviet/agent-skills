import { existsSync, mkdirSync, readFileSync, writeFileSync } from "fs";
import { join } from "path";
import { copySkillTree } from "./copy-skill.mjs";

export async function install(skill, configDir) {
  copySkillTree(skill, configDir);
  await updateOpencodeAgents(skill, configDir);
}

async function updateOpencodeAgents(skill, configDir) {
  mkdirSync(configDir, { recursive: true });
  const agentsPath = join(configDir, "AGENTS.md");
  let content = "";

  if (existsSync(agentsPath)) {
    content = readFileSync(agentsPath, "utf-8");
  } else {
    content = `# OpenCode Agent Skills\n\nThis file lists available skills for the OpenCode agent.\n\n`;
  }

  const skillEntry = `- \`${skill.name}\`: ${skill.description}\n`;
  if (!content.includes(`- \`${skill.name}\`:`)) {
    content += skillEntry;
    writeFileSync(agentsPath, content);
  }
}
