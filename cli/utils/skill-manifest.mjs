import { readFileSync, readdirSync, statSync, existsSync } from "fs";
import { join, resolve, dirname } from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const PACK_ROOT = resolve(__dirname, "../../");

function stripWrappingQuotes(value) {
  if (
    (value.startsWith('"') && value.endsWith('"')) ||
    (value.startsWith("'") && value.endsWith("'"))
  ) {
    return value.slice(1, -1);
  }
  return value;
}

function parseListValue(raw) {
  const value = raw.trim();
  if (value.startsWith("[") && value.endsWith("]")) {
    try {
      return JSON.parse(value);
    } catch {
      return value
        .slice(1, -1)
        .split(",")
        .map((s) => stripWrappingQuotes(s.trim()))
        .filter(Boolean);
    }
  }
  return stripWrappingQuotes(value);
}

function parseFrontmatter(content) {
  const lines = content.split(/\r?\n/);
  if (lines[0]?.trim() !== "---") return { meta: {}, body: content };

  let i = 1;
  const meta = {};
  let currentBlock = null;
  while (i < lines.length && lines[i]?.trim() !== "---") {
    const line = lines[i];
    const nestedMatch = line.match(/^\s{2,}([a-zA-Z0-9_-]+):\s*(.*)$/);
    if (nestedMatch && currentBlock) {
      if (typeof meta[currentBlock] !== "object" || meta[currentBlock] === null || Array.isArray(meta[currentBlock])) {
        meta[currentBlock] = {};
      }
      meta[currentBlock][nestedMatch[1]] = parseListValue(nestedMatch[2]);
      i++;
      continue;
    }

    const match = line.match(/^([a-zA-Z0-9_-]+):\s*(.*)$/);
    if (match) {
      const key = match[1];
      const rawVal = match[2].trim();
      if (!rawVal) {
        meta[key] = {};
        currentBlock = key;
      } else {
        meta[key] = parseListValue(rawVal);
        currentBlock = null;
      }
    } else {
      currentBlock = null;
    }
    i++;
  }

  return {
    meta,
    body: lines.slice(i + 1).join("\n"),
  };
}

function readPackVersion(packPath) {
  const versionFile = join(packPath, "VERSION");
  if (existsSync(versionFile)) {
    return readFileSync(versionFile, "utf-8").trim();
  }
  return "6.3.0";
}

function readSkillEntry(skillPath, category, source) {
  const skillFile = join(skillPath, "SKILL.md");
  if (!statSync(skillPath).isDirectory() || !existsSync(skillFile)) return null;
  const content = readFileSync(skillFile, "utf-8");
  const { meta } = parseFrontmatter(content);
  return {
    name: meta.name || skillPath.split(/[\\/]/).pop(),
    description: meta.description || "",
    version: meta.version || "1.0.0",
    category,
    tags: Array.isArray(meta.tags) ? meta.tags : [],
    allowedTools: Array.isArray(meta["allowed-tools"]) ? meta["allowed-tools"] : [],
    owners: typeof meta.owners === "object" && meta.owners !== null ? meta.owners : {},
    source,
    path: skillPath,
    skillFile,
  };
}

export async function loadSkillManifest(packPath = PACK_ROOT) {
  const skills = [];

  const coreSkillsDir = join(packPath, "core", "skills");
  if (await dirExists(coreSkillsDir)) {
    const coreSkills = await scanSkillsDir(coreSkillsDir, "core");
    skills.push(...coreSkills);
  }

  const overlaysDir = join(packPath, "overlays");
  if (await dirExists(overlaysDir)) {
    const overlayDirs = readdirSync(overlaysDir).sort();
    for (const overlay of overlayDirs) {
      const overlaySkillsDir = join(overlaysDir, overlay, "skills");
      if (await dirExists(overlaySkillsDir)) {
        const overlaySkills = await scanOverlaySkillsDir(overlaySkillsDir, `overlay:${overlay}`);
        skills.push(...overlaySkills);
      }
    }
  }

  return {
    name: "agent-skills",
    version: readPackVersion(packPath),
    skills,
    generatedAt: new Date().toISOString(),
  };
}

async function dirExists(targetPath) {
  try {
    return statSync(targetPath).isDirectory();
  } catch {
    return false;
  }
}

async function scanSkillsDir(skillsDir, source) {
  const skills = [];
  for (const category of readdirSync(skillsDir).sort()) {
    const categoryPath = join(skillsDir, category);
    if (!statSync(categoryPath).isDirectory()) continue;

    for (const skillDir of readdirSync(categoryPath).sort()) {
      const skillPath = join(categoryPath, skillDir);
      try {
        const entry = readSkillEntry(skillPath, category, source);
        if (entry) skills.push(entry);
      } catch (err) {
        console.warn(`Failed to parse ${skillPath}: ${err.message}`);
      }
    }
  }
  return skills;
}

async function scanOverlaySkillsDir(overlaySkillsDir, source) {
  const skills = [];
  const overlayName = source.replace(/^overlay:/, "");
  for (const skillDir of readdirSync(overlaySkillsDir).sort()) {
    const skillPath = join(overlaySkillsDir, skillDir);
    try {
      const entry = readSkillEntry(skillPath, overlayName, source);
      if (entry) skills.push(entry);
    } catch (err) {
      console.warn(`Failed to parse ${skillPath}: ${err.message}`);
    }
  }
  return skills;
}
