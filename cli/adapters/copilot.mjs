import { existsSync, mkdirSync, readFileSync, writeFileSync } from "fs";
import { join } from "path";
import { copySkillTree } from "./copy-skill.mjs";

export async function install(skill, configDir) {
  copySkillTree(skill, configDir);
  await updateCopilotInstructions(skill, configDir);
}

async function updateCopilotInstructions(skill, configDir) {
  mkdirSync(configDir, { recursive: true });
  const instructionsPath = join(configDir, "copilot-instructions.md");
  let content = "";

  if (existsSync(instructionsPath)) {
    content = readFileSync(instructionsPath, "utf-8");
  } else {
    content = `# GitHub Copilot Instructions\n\nThis file defines custom instructions for GitHub Copilot.\n\n## Available Skills\n\n`;
  }

  const skillEntry = `- **${skill.name}**: ${skill.description}\n`;
  const hasEntry = content.includes(`- **${skill.name}**:`);

  if (!hasEntry) {
    if (content.includes("## Available Skills")) {
      content = content.replace("## Available Skills", `## Available Skills\n\n${skillEntry}`);
    } else {
      content += `\n${skillEntry}`;
    }
    writeFileSync(instructionsPath, content);
  }

  const agentsDir = join(configDir, "agents");
  mkdirSync(agentsDir, { recursive: true });

  const agentFile = join(agentsDir, `${skill.name}.md`);
  if (!existsSync(agentFile)) {
    const agentContent = `# ${skill.name} Agent

${skill.description}

## Role

This agent specializes in ${skill.name.toLowerCase().replace(/-/g, " ")}.

## Skills

- \`${skill.name}\`: ${skill.description}
`;
    writeFileSync(agentFile, agentContent);
  }
}
