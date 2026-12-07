import { existsSync, mkdirSync, readFileSync, writeFileSync } from "fs";
import { join } from "path";
import { copySkillTree } from "./copy-skill.mjs";

export async function install(skill, configDir) {
  copySkillTree(skill, configDir);
  await updateKiroSteering(skill, configDir);
}

async function updateKiroSteering(skill, configDir) {
  const steeringDir = join(configDir, "steering");
  mkdirSync(steeringDir, { recursive: true });

  const steeringPath = join(steeringDir, "agent-skills.md");
  let content = "";

  if (existsSync(steeringPath)) {
    content = readFileSync(steeringPath, "utf-8");
  } else {
    content = `# Kiro Agent Skills Steering\n\nThis file defines the skills available to the Kiro agent.\n\n## Skills\n\n`;
  }

  const skillEntry = `- **${skill.name}**: ${skill.description}\n`;
  if (!content.includes(`- **${skill.name}**:`)) {
    content += skillEntry;
    writeFileSync(steeringPath, content);
  }
}
