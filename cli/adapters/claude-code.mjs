import { existsSync, mkdirSync, writeFileSync } from "fs";
import { join } from "path";
import { copySkillTree } from "./copy-skill.mjs";

export async function install(skill, configDir) {
  copySkillTree(skill, configDir);
  await generateClaudeWrapper(skill, configDir);
}

async function generateClaudeWrapper(skill, configDir) {
  const commandsDir = join(configDir, "commands");
  mkdirSync(commandsDir, { recursive: true });

  const commandFile = join(commandsDir, `${skill.name}.md`);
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
