import { copyFileSync, mkdirSync, existsSync, writeFileSync, readdirSync, statSync } from "fs";
import { join, resolve, dirname } from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const PACK_ROOT = resolve(__dirname, "../../..");

export async function install(skill, configDir) {
  const skillsDir = join(configDir, "skills");
  const targetDir = join(skillsDir, skill.name);
  
  mkdirSync(targetDir, { recursive: true });
  
  // Copy SKILL.md
  copyFileSync(skill.skillFile, join(targetDir, "SKILL.md"));
  
  // Copy any additional files in the skill directory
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
  
  // Generate .claude/commands/ wrapper if needed
  await generateClaudeWrapper(skill, configDir);
}

async function generateClaudeWrapper(skill, configDir) {
  const commandsDir = join(configDir, "commands");
  mkdirSync(commandsDir, { recursive: true });
  
  const commandName = skill.name.replace(/-/g, "-");
  const commandFile = join(commandsDir, `${commandName}.md`);
  
  const content = `---
name: ${skill.name}
description: ${skill.description}
---

# ${skill.name}

${skill.description}

## Usage

Use the \`skill\` tool to load this skill:

\`\`\`
skill ${skill.name}
\`\`\`

Or reference it in your AGENTS.md:

\`\`\`
- \`${skill.name}\`: ${skill.description}
\`\`\`
`;

  if (!existsSync(commandFile)) {
    writeFileSync(commandFile, content);
  }
}