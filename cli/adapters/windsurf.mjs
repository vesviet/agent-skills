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
  
  // Generate .windsurf/rules/ skill rule
  await generateWindsurfRule(skill, configDir);
}

async function generateWindsurfRule(skill, configDir) {
  const rulesDir = join(configDir, "rules");
  mkdirSync(rulesDir, { recursive: true });
  
  const ruleFile = join(rulesDir, `${skill.name}.md`);
  
  const content = `# ${skill.name}

${skill.description}

---

*This rule was generated from the agent-skills pack.*
`;

  if (!existsSync(ruleFile)) {
    writeFileSync(ruleFile, content);
  }
}