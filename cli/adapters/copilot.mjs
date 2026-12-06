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
  
  // Update .github/copilot-instructions.md
  await updateCopilotInstructions(skill, configDir);
}

async function updateCopilotInstructions(skill, configDir) {
  const instructionsPath = join(configDir, "copilot-instructions.md");
  let content = "";
  
  if (existsSync(instructionsPath)) {
    content = readFileSync(instructionsPath, "utf-8");
  } else {
    content = `# GitHub Copilot Instructions\n\nThis file defines custom instructions for GitHub Copilot.\n\n## Available Skills\n\n`;
  }
  
  const skillEntry = `- **${skill.name}**: ${skill.description}\n`;
  
  if (!content.includes(skill.name)) {
    // Find the "## Available Skills" section or append
    if (content.includes("## Available Skills")) {
      content = content.replace(
        "## Available Skills",
        `## Available Skills\n\n${skillEntry}`
      );
    } else {
      content += `\n${skillEntry}`;
    }
    writeFileSync(instructionsPath, content);
  }
  
  // Also create agents/ directory for persona-based skills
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