#!/usr/bin/env node
/**
 * agent-skills — list and install skills from the @vesviet/agent-skills pack.
 * Exit codes follow the pack convention: 0 = pass, 1 = fail, 2 = usage/syntax error.
 */
import { access, cp, mkdir, readdir, readFile } from "node:fs/promises";
import { constants } from "node:fs";
import { homedir } from "node:os";
import path from "node:path";
import process from "node:process";
import { fileURLToPath } from "node:url";

const PKG_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const CORE_SKILLS = path.join(PKG_ROOT, "core", "skills");
const ROLES_DIR = path.join(PKG_ROOT, "core", "roles");
const WORKFLOWS_DIR = path.join(PKG_ROOT, "core", "workflows");
const OVERLAYS_DIR = path.join(PKG_ROOT, "overlays");
const PRESETS_FILE = path.join(PKG_ROOT, "core", "policies", "harness-presets.json");

const INSTALL_TARGETS = {
  antigravity: (home) => path.join(home, ".gemini", "config", "plugins", "agent-skills", "skills"),
  claude: (home) => path.join(home, ".claude", "skills"),
  cursor: (home) => path.join(home, ".cursor", "skills"),
  codex: (home) => path.join(home, ".codex", "skills"),
  zcode: (home) => path.join(home, ".zcode", "skills"),
  generic: () => path.join(process.cwd(), "agent-skills"),
};

const VALID_HOOK_PROFILES = new Set(["minimal", "standard", "strict"]);
const VALID_CONFIG_KEYS = new Set([
  "preset",
  "profile",
  "roles",
  "skills",
  "taxonomies",
  "exclude_skills",
  "hook_profile",
  "target",
]);

const USAGE = `Usage: agent-skills <command> [options]

Commands:
  list      List skills, roles, workflows, or presets in the pack
  install   Copy selected skills into an agent platform skills directory

Options:
  --preset <name>    Select a task-first preset (e.g. review, security-audit, debug, backend-api, frontend-ui, architect, full, core-10, frontier-minimal)
  --presets          List available task-first presets (alias: --list-presets)
  --list-presets     List available task-first presets
  --config <path>    Path to .agent-skills.yaml (auto-discovers ./.agent-skills.yaml if present)
  --taxonomy <a,b>   Filter by core taxonomy or overlay name
  --skill <a,b>      Select specific skills by slug
  --target <name>    Install destination: antigravity | claude | cursor | codex | zcode | generic
  --path <dir>       Install destination: explicit directory (overrides --target)
  --json             Machine-readable output
  --version          Print the pack version
  --help             Show this help

Examples:
  agent-skills list --presets
  agent-skills list --taxonomy gamedev
  agent-skills install --target cursor --preset review
  agent-skills install --target claude --taxonomy frontend,gamedev
  agent-skills install --path ./my-skills --skill tune-game-feel
`;

class UsageError extends Error {}
class YamlParseError extends Error {}
class CliDomainError extends Error {}

async function fileExists(target) {
  try {
    await access(target, constants.F_OK);
    return true;
  } catch {
    return false;
  }
}

async function packVersion() {
  const pkg = JSON.parse(await readFile(path.join(PKG_ROOT, "package.json"), "utf8"));
  return pkg.version;
}

async function loadPresets() {
  if (!(await fileExists(PRESETS_FILE))) {
    throw new CliDomainError(`Presets file not found: ${PRESETS_FILE}`);
  }
  const raw = JSON.parse(await readFile(PRESETS_FILE, "utf8"));
  const presets = raw?.presets ?? raw;
  if (!presets || typeof presets !== "object" || Array.isArray(presets)) {
    throw new CliDomainError(`Invalid presets file: ${PRESETS_FILE}`);
  }
  return presets;
}

async function listSkills() {
  const skills = [];
  for (const entry of await readdir(CORE_SKILLS, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue;
    const taxonomyDir = path.join(CORE_SKILLS, entry.name);
    for (const skill of await readdir(taxonomyDir, { withFileTypes: true })) {
      if (!skill.isDirectory()) continue;
      const dir = path.join(taxonomyDir, skill.name);
      if (!(await fileExists(path.join(dir, "SKILL.md")))) continue;
      skills.push({ name: skill.name, taxonomy: entry.name, source: "core", dir });
    }
  }
  for (const overlay of await readdir(OVERLAYS_DIR, { withFileTypes: true })) {
    if (!overlay.isDirectory()) continue;
    const skillsDir = path.join(OVERLAYS_DIR, overlay.name, "skills");
    if (!(await fileExists(skillsDir))) continue;
    for (const skill of await readdir(skillsDir, { withFileTypes: true })) {
      if (!skill.isDirectory()) continue;
      const dir = path.join(skillsDir, skill.name);
      if (!(await fileExists(path.join(dir, "SKILL.md")))) continue;
      skills.push({ name: skill.name, taxonomy: null, source: overlay.name, dir });
    }
  }
  return skills.sort((a, b) => a.name.localeCompare(b.name));
}

async function listMarkdown(dir, exclude) {
  if (!(await fileExists(dir))) return [];
  const entries = await readdir(dir, { withFileTypes: true });
  return entries
    .filter((e) => e.isFile() && e.name.endsWith(".md"))
    .map((e) => e.name.replace(/\.md$/, ""))
    .filter((name) => !exclude.includes(name))
    .sort();
}

function stripInlineComment(line) {
  let inSingle = false;
  let inDouble = false;
  let escape = false;
  for (let i = 0; i < line.length; i += 1) {
    const ch = line[i];
    if (escape) {
      escape = false;
      continue;
    }
    if (ch === "\\" && inDouble) {
      escape = true;
      continue;
    }
    if (ch === "'" && !inDouble) {
      inSingle = !inSingle;
    } else if (ch === '"' && !inSingle) {
      inDouble = !inDouble;
    } else if (ch === "#" && !inSingle && !inDouble) {
      if (i === 0 || /\s/.test(line[i - 1])) {
        return line.slice(0, i).trimEnd();
      }
    }
  }
  return line.trimEnd();
}

function parseScalar(raw) {
  const val = raw.trim();
  if (!val) return "";
  if (val[0] === '"') {
    if (val.length < 2 || val[val.length - 1] !== '"') {
      throw new YamlParseError(`Unterminated quote in scalar: ${raw}`);
    }
    try {
      const parsed = JSON.parse(val);
      if (typeof parsed !== "string") {
        throw new YamlParseError(`Invalid double-quoted scalar: ${raw}`);
      }
      return parsed;
    } catch (err) {
      if (err instanceof YamlParseError) throw err;
      throw new YamlParseError(`Invalid double-quoted scalar: ${raw}`);
    }
  }
  if (val[0] === "'") {
    if (val.length < 2 || val[val.length - 1] !== "'") {
      throw new YamlParseError(`Unterminated quote in scalar: ${raw}`);
    }
    const inner = val.slice(1, -1);
    if (inner.replace(/''/g, "").includes("'")) {
      throw new YamlParseError(`Invalid single-quoted scalar: ${raw}`);
    }
    return inner.replace(/''/g, "'");
  }
  const low = val.toLowerCase();
  if (low === "null" || low === "~") return null;
  if (low === "true") return true;
  if (low === "false") return false;
  if (val === "{}") return Object.create(null);
  return val;
}

function splitFlowList(raw) {
  const inner = raw.slice(1, -1).trim();
  if (!inner) return [];
  const items = [];
  let buf = "";
  let inSingle = false;
  let inDouble = false;
  let escape = false;
  for (let i = 0; i < inner.length; i += 1) {
    const ch = inner[i];
    if (escape) {
      buf += ch;
      escape = false;
      continue;
    }
    if (ch === "\\" && inDouble) {
      buf += ch;
      escape = true;
      continue;
    }
    if (ch === "'" && !inDouble) {
      if (inSingle && inner[i + 1] === "'") {
        buf += "''";
        i += 1;
        continue;
      }
      if (!inSingle && buf.trim().length > 0) {
        throw new YamlParseError(`Unexpected quote in flow list: ${raw}`);
      }
      inSingle = !inSingle;
      buf += ch;
    } else if (ch === '"' && !inSingle) {
      if (!inDouble && buf.trim().length > 0) {
        throw new YamlParseError(`Unexpected quote in flow list: ${raw}`);
      }
      inDouble = !inDouble;
      buf += ch;
    } else if (ch === "," && !inSingle && !inDouble) {
      const token = buf.trim();
      if (!token) {
        throw new YamlParseError(`Empty item in flow list: ${raw}`);
      }
      items.push(parseScalar(token));
      buf = "";
    } else {
      buf += ch;
    }
  }
  if (inSingle || inDouble) {
    throw new YamlParseError(`Unterminated quote in flow list: ${raw}`);
  }
  const tail = buf.trim();
  if (tail) {
    items.push(parseScalar(tail));
  }
  return items;
}

function parseYamlValue(raw) {
  const val = raw.trim();
  if (val.startsWith("[")) {
    if (!val.endsWith("]")) {
      throw new YamlParseError(`Unterminated flow list: ${raw}`);
    }
    return splitFlowList(val);
  }
  return parseScalar(val);
}

function bracketDelta(text) {
  let delta = 0;
  let inSingle = false;
  let inDouble = false;
  let escape = false;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (escape) {
      escape = false;
      continue;
    }
    if (ch === "\\" && inDouble) {
      escape = true;
      continue;
    }
    if (ch === "'" && !inDouble) {
      inSingle = !inSingle;
    } else if (ch === '"' && !inSingle) {
      inDouble = !inDouble;
    } else if (!inSingle && !inDouble) {
      if (ch === "[") delta += 1;
      else if (ch === "]") delta -= 1;
    }
  }
  return delta;
}

function parseMappingKey(rawKey) {
  const parsed = parseScalar(rawKey);
  if (typeof parsed !== "string") {
    throw new YamlParseError(`YAML mapping key must be a string, got '${rawKey}'`);
  }
  return parsed;
}

function setOwnProp(target, key, value) {
  Object.defineProperty(target, key, {
    value,
    enumerable: true,
    writable: true,
    configurable: true,
  });
}

function parseYamlSubset(text) {
  const tokens = [];
  let flowIndent = 0;
  let flowParts = [];
  let flowDepth = 0;
  const lines = text.split(/\r?\n/);

  for (let idx = 0; idx < lines.length; idx += 1) {
    const lineno = idx + 1;
    const rawLine = lines[idx];
    const leadingMatch = rawLine.match(/^[ \t]*/);
    if (leadingMatch && leadingMatch[0].includes("\t")) {
      throw new YamlParseError(`Line ${lineno}: tabs are not allowed in YAML indentation`);
    }
    const cleaned = stripInlineComment(rawLine);
    const stripped = cleaned.trim();
    if (!stripped) continue;

    const indent = cleaned.length - cleaned.trimStart().length;
    if (flowDepth === 0 && indent === 0 && (stripped === "---" || stripped === "...")) {
      continue;
    }
    if (flowDepth > 0) {
      flowParts.push(stripped);
      flowDepth += bracketDelta(stripped);
      if (flowDepth < 0) {
        throw new YamlParseError(`Line ${lineno}: unexpected ']' in flow list`);
      }
      if (flowDepth === 0) {
        tokens.push([flowIndent, flowParts.join(" ")]);
        flowParts = [];
      }
      continue;
    }
    const delta = bracketDelta(stripped);
    if (delta > 0 && stripped.includes("[")) {
      flowIndent = indent;
      flowParts = [stripped];
      flowDepth = delta;
      continue;
    }
    if (delta < 0) {
      throw new YamlParseError(`Line ${lineno}: unexpected ']'`);
    }
    tokens.push([indent, stripped]);
  }

  if (flowDepth > 0) {
    throw new YamlParseError(`Unterminated flow list: ${flowParts.join(" ")}`);
  }
  if (tokens.length === 0) return Object.create(null);

  function parseNode(index, expectedIndent) {
    if (index >= tokens.length) return [Object.create(null), index];
    const [, firstContent] = tokens[index];
    const isList = firstContent === "-" || firstContent.startsWith("- ");
    if (isList) {
      const arr = [];
      while (index < tokens.length) {
        const [ind, content] = tokens[index];
        if (ind < expectedIndent) break;
        if (ind !== expectedIndent || !(content === "-" || content.startsWith("- "))) break;
        const itemRaw = content === "-" ? "" : content.slice(2).trim();
        index += 1;
        if (!itemRaw) {
          if (index < tokens.length && tokens[index][0] > ind) {
            const [child, nextIdx] = parseNode(index, tokens[index][0]);
            index = nextIdx;
            arr.push(child);
          } else {
            arr.push(null);
          }
        } else if (
          itemRaw.includes(":") &&
          !itemRaw.startsWith('"') &&
          !itemRaw.startsWith("'") &&
          !itemRaw.startsWith("[")
        ) {
          const colonIdx = itemRaw.indexOf(":");
          const k = parseMappingKey(itemRaw.slice(0, colonIdx).trim());
          const v = itemRaw.slice(colonIdx + 1).trim();
          const entry = Object.create(null);
          if (v) {
            setOwnProp(entry, k, parseYamlValue(v));
          } else if (index < tokens.length && tokens[index][0] > ind) {
            const [child, nextIdx] = parseNode(index, tokens[index][0]);
            index = nextIdx;
            setOwnProp(entry, k, child);
          } else {
            setOwnProp(entry, k, null);
          }
          if (index < tokens.length && tokens[index][0] > ind) {
            const [extra, nextIdx] = parseNode(index, tokens[index][0]);
            index = nextIdx;
            if (extra && typeof extra === "object" && !Array.isArray(extra)) {
              for (const [ek, ev] of Object.entries(extra)) {
                setOwnProp(entry, ek, ev);
              }
            }
          }
          arr.push(entry);
        } else {
          arr.push(parseYamlValue(itemRaw));
        }
      }
      return [arr, index];
    }

    const mapping = Object.create(null);
    while (index < tokens.length) {
      const [ind, content] = tokens[index];
      if (ind < expectedIndent) break;
      if (ind > expectedIndent) {
        throw new YamlParseError(`Unexpected indentation at '${content}'`);
      }
      if (content === "-" || content.startsWith("- ")) break;
      const colonIdx = content.indexOf(":");
      if (colonIdx === -1) {
        throw new YamlParseError(`Invalid YAML mapping line: '${content}'`);
      }
      const rawKey = content.slice(0, colonIdx).trim();
      const rawVal = content.slice(colonIdx + 1).trim();
      const key = parseMappingKey(rawKey);
      index += 1;
      if (rawVal) {
        setOwnProp(mapping, key, parseYamlValue(rawVal));
      } else if (index < tokens.length && tokens[index][0] > ind) {
        const [child, nextIdx] = parseNode(index, tokens[index][0]);
        index = nextIdx;
        setOwnProp(mapping, key, child);
      } else {
        setOwnProp(mapping, key, null);
      }
    }
    return [mapping, index];
  }

  const [parsed, nextIdx] = parseNode(0, tokens[0][0]);
  if (nextIdx !== tokens.length) {
    throw new YamlParseError(`Unexpected trailing YAML content near '${tokens[nextIdx][1]}'`);
  }
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    throw new YamlParseError("Top-level YAML config must be a mapping");
  }
  return parsed;
}

function asStrList(val, fieldName) {
  if (val === undefined || val === null) return [];
  if (!Array.isArray(val) || !val.every((x) => typeof x === "string")) {
    throw new CliDomainError(`Config field '${fieldName}' must be a list of strings`);
  }
  return val.map((x) => x.trim()).filter(Boolean);
}

async function loadConfig(explicitPath) {
  const hasExplicit = explicitPath !== undefined;
  if (hasExplicit && (typeof explicitPath !== "string" || !explicitPath.trim())) {
    throw new UsageError("invalid empty value for --config");
  }
  const resolved = hasExplicit
    ? path.resolve(explicitPath)
    : path.join(process.cwd(), ".agent-skills.yaml");
  const exists = await fileExists(resolved);
  if (!exists) {
    if (hasExplicit) {
      throw new CliDomainError(`Config file not found: ${resolved}`);
    }
    return { path: null, data: null };
  }

  let text;
  try {
    const rawBuf = await readFile(resolved);
    text = new TextDecoder("utf-8", { fatal: true }).decode(rawBuf);
  } catch (err) {
    throw new YamlParseError(`Failed to read YAML config ${resolved}: ${err.message}`);
  }
  const data = parseYamlSubset(text);
  const unknownKeys = Object.keys(data).filter((k) => !VALID_CONFIG_KEYS.has(k)).sort();
  if (unknownKeys.length > 0) {
    throw new CliDomainError(
      `Unknown config key(s) in ${resolved}: ${unknownKeys.join(", ")}. Allowed: ${[...VALID_CONFIG_KEYS].sort().join(", ")}`
    );
  }

  for (const field of ["preset", "profile", "hook_profile", "target"]) {
    if (data[field] !== undefined && data[field] !== null && typeof data[field] !== "string") {
      throw new CliDomainError(`Config field '${field}' must be a string`);
    }
  }
  if (data.preset && data.profile && data.preset !== data.profile) {
    throw new CliDomainError(
      `Conflicting 'preset' (${data.preset}) and 'profile' (${data.profile}) in ${resolved}`
    );
  }
  if (Object.hasOwn(data, "hook_profile") && data.hook_profile !== null && !VALID_HOOK_PROFILES.has(data.hook_profile)) {
    throw new CliDomainError(
      `Invalid hook_profile '${data.hook_profile}'; expected one of: ${[...VALID_HOOK_PROFILES].sort().join(", ")}`
    );
  }
  if (Object.hasOwn(data, "target") && data.target !== null && !Object.hasOwn(INSTALL_TARGETS, data.target)) {
    throw new CliDomainError(
      `Invalid target '${data.target}' in config; expected one of: ${Object.keys(INSTALL_TARGETS).join(", ")}`
    );
  }
  return { path: resolved, data };
}

function validateCatalogReferences({ roles, skills, excludeSkills, taxonomies }, allSkills, allRoles, context) {
  const validRoles = new Set(allRoles);
  const validSkills = new Set(allSkills.map((s) => s.name));
  const validTaxes = new Set(allSkills.map((s) => s.taxonomy).filter(Boolean));

  const badRoles = roles.filter((r) => !validRoles.has(r));
  if (badRoles.length > 0) {
    throw new CliDomainError(`${context}: unknown role(s): ${badRoles.sort().join(", ")}`);
  }
  const badSkills = skills.filter((s) => !validSkills.has(s));
  if (badSkills.length > 0) {
    throw new CliDomainError(`${context}: unknown skill(s): ${badSkills.sort().join(", ")}`);
  }
  const badExcludes = excludeSkills.filter((s) => !validSkills.has(s));
  if (badExcludes.length > 0) {
    throw new CliDomainError(`${context}: unknown skill(s) in exclude_skills: ${badExcludes.sort().join(", ")}`);
  }
  const badTaxes = taxonomies.filter((t) => !validTaxes.has(t));
  if (badTaxes.length > 0) {
    throw new CliDomainError(`${context}: unknown taxonomy/taxonomies: ${badTaxes.sort().join(", ")}`);
  }
}

function parseArgs(argv) {
  let command;
  const flags = {};
  const valueFlags = new Set(["--taxonomy", "--skill", "--target", "--path", "--preset", "--config"]);
  const boolFlags = new Set(["--json", "--help", "--version", "--list-presets", "--presets"]);
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (valueFlags.has(arg)) {
      const value = argv[i + 1];
      if (value === undefined || value.startsWith("--")) {
        throw new UsageError(`missing value for ${arg}`);
      }
      if (!value || !value.trim()) {
        throw new UsageError(`invalid empty value for ${arg}`);
      }
      flags[arg] = value;
      i += 1;
    } else if (boolFlags.has(arg)) {
      flags[arg] = true;
    } else if (command === undefined && !arg.startsWith("--")) {
      command = arg;
    } else {
      throw new UsageError(`unknown argument: ${arg}`);
    }
  }
  return { command, flags };
}

function selectTaxonomies(flags) {
  if (!flags["--taxonomy"]) return null;
  return flags["--taxonomy"].split(",").map((t) => t.trim()).filter(Boolean);
}

async function cmdListPresets(flags) {
  const presets = await loadPresets();
  const allSkills = await listSkills();
  const totalSkills = allSkills.length;
  const items = Object.entries(presets).map(([name, pdata]) => {
    const skills = asStrList(pdata?.skills, `${name}.skills`);
    const roles = asStrList(pdata?.roles, `${name}.roles`);
    const taxonomies = asStrList(pdata?.taxonomies, `${name}.taxonomies`);
    const reductionPct = totalSkills ? Number(((1 - skills.length / totalSkills) * 100).toFixed(1)) : 0;
    return {
      name,
      description: pdata?.description ?? "",
      hook_profile: pdata?.hook_profile ?? "standard",
      role_count: roles.length,
      skill_count: skills.length,
      taxonomy_count: taxonomies.length,
      reduction_pct: reductionPct,
    };
  });

  if (flags["--json"]) {
    process.stdout.write(
      JSON.stringify(
        {
          pack_version: await packVersion(),
          total_catalog_skills: totalSkills,
          presets: items,
        },
        null,
        2
      ) + "\n"
    );
    return 0;
  }
  process.stdout.write(`Harness Presets (catalog: ${totalSkills} skills):\n`);
  for (const item of items) {
    process.stdout.write(
      `  ${item.name.padEnd(16)} skills=${String(item.skill_count).padStart(3)} roles=${String(item.role_count).padStart(2)} hook=${item.hook_profile.padEnd(8)} (-${item.reduction_pct.toFixed(1)}%)  ${item.description}\n`
    );
  }
  return 0;
}

async function resolveScopedSelection(flags, allSkills, allRoles) {
  const cfg = await loadConfig(flags["--config"]);
  const cfgData = cfg.data;

  if (cfgData) {
    validateCatalogReferences(
      {
        roles: asStrList(cfgData.roles, "roles"),
        skills: asStrList(cfgData.skills, "skills"),
        excludeSkills: asStrList(cfgData.exclude_skills, "exclude_skills"),
        taxonomies: asStrList(cfgData.taxonomies, "taxonomies"),
      },
      allSkills,
      allRoles,
      `config (${cfg.path})`
    );
  }

  let effectivePreset = flags["--preset"] || cfgData?.preset || cfgData?.profile || null;
  if (!effectivePreset && cfgData && Object.keys(cfgData).length === 0) {
    effectivePreset = "full";
  }
  let presetSkills = null;
  let presetRoles = [];
  if (effectivePreset) {
    const presets = await loadPresets();
    if (!Object.hasOwn(presets, effectivePreset)) {
      throw new CliDomainError(
        `Unknown preset '${effectivePreset}'. Available: ${Object.keys(presets).sort().join(", ")}`
      );
    }
    const pdata = presets[effectivePreset];
    presetSkills = asStrList(pdata?.skills, `presets.${effectivePreset}.skills`);
    presetRoles = asStrList(pdata?.roles, `presets.${effectivePreset}.roles`);
  }

  let scopedSkillNames = null;
  let scopedRoles = null;
  if (effectivePreset || cfgData) {
    const skillSet = new Set(presetSkills ?? []);
    const cfgSkills = asStrList(cfgData?.skills, "skills");
    for (const s of cfgSkills) skillSet.add(s);

    const cfgTaxes = asStrList(cfgData?.taxonomies, "taxonomies");
    if (cfgTaxes.length > 0 && cfgSkills.length === 0 && !effectivePreset) {
      for (const s of allSkills) {
        if (s.taxonomy && cfgTaxes.includes(s.taxonomy)) {
          skillSet.add(s.name);
        }
      }
    }

    for (const ex of asStrList(cfgData?.exclude_skills, "exclude_skills")) {
      skillSet.delete(ex);
    }

    scopedSkillNames = skillSet;
    const cfgRoles = asStrList(cfgData?.roles, "roles");
    scopedRoles = [...new Set([...presetRoles, ...cfgRoles])].sort();
  }

  return { cfgData, effectivePreset, scopedSkillNames, scopedRoles };
}

function resolveHomeDir() {
  const envHome = process.env.HOME?.trim() || process.env.USERPROFILE?.trim();
  if (envHome) return envHome;
  if (Object.hasOwn(process.env, "HOME") || Object.hasOwn(process.env, "USERPROFILE")) {
    throw new UsageError("HOME or USERPROFILE environment variable is required for this --target");
  }
  const osHome = homedir()?.trim();
  if (!osHome) {
    throw new UsageError("unable to resolve home directory; pass --path <dir>");
  }
  return osHome;
}

async function cmdList(flags) {
  if (flags["--list-presets"] || flags["--presets"]) {
    return cmdListPresets(flags);
  }
  const taxonomies = selectTaxonomies(flags);
  const allSkills = await listSkills();
  const allRoles = await listMarkdown(ROLES_DIR, ["README", "role-standard", "INDEX"]);
  const allWorkflows = await listMarkdown(WORKFLOWS_DIR, ["README", "INDEX"]);
  const { effectivePreset, scopedSkillNames, scopedRoles } = await resolveScopedSelection(flags, allSkills, allRoles);

  let skills = allSkills;
  let roles = allRoles;
  let workflows = allWorkflows;

  if (scopedSkillNames !== null) {
    skills = allSkills.filter((s) => scopedSkillNames.has(s.name));
    roles = allRoles.filter((r) => scopedRoles.includes(r));
    workflows = [];
  }

  if (taxonomies) {
    skills = skills.filter((s) => taxonomies.includes(s.taxonomy) || taxonomies.includes(s.source));
    roles = [];
    workflows = [];
  }

  if (flags["--json"]) {
    process.stdout.write(
      JSON.stringify(
        {
          pack_version: await packVersion(),
          ...(effectivePreset ? { preset: effectivePreset } : {}),
          skills,
          roles,
          workflows,
        },
        null,
        2
      ) + "\n"
    );
    return 0;
  }
  for (const s of skills) {
    process.stdout.write(`${s.name.padEnd(36)} ${s.taxonomy ?? `overlay/${s.source}`}\n`);
  }
  process.stdout.write(`\n${skills.length} skills, ${roles.length} roles, ${workflows.length} workflows\n`);
  return 0;
}

async function cmdInstall(flags) {
  if (flags["--path"] !== undefined && !flags["--path"].trim()) {
    throw new UsageError("invalid empty value for --path");
  }
  if (flags["--target"] !== undefined && !Object.hasOwn(INSTALL_TARGETS, flags["--target"])) {
    throw new UsageError(
      `unknown --target '${flags["--target"]}' (valid: ${Object.keys(INSTALL_TARGETS).join(", ")})`
    );
  }

  const allSkills = await listSkills();
  const allRoles = await listMarkdown(ROLES_DIR, ["README", "role-standard", "INDEX"]);
  const { cfgData, effectivePreset, scopedSkillNames } = await resolveScopedSelection(flags, allSkills, allRoles);

  const effectiveTarget = flags["--target"] ?? cfgData?.target ?? null;
  if (!flags["--path"] && !effectiveTarget) {
    throw new UsageError(
      `install requires --target (${Object.keys(INSTALL_TARGETS).join(" | ")}) or --path <dir>`
    );
  }

  let targetDir;
  if (flags["--path"] !== undefined) {
    targetDir = path.resolve(flags["--path"]);
  } else {
    const resolver = INSTALL_TARGETS[effectiveTarget];
    if (!resolver) {
      throw new UsageError(
        `unknown --target '${effectiveTarget}' (valid: ${Object.keys(INSTALL_TARGETS).join(", ")})`
      );
    }
    const resolved = effectiveTarget === "generic" ? resolver() : resolver(resolveHomeDir());
    if (!resolved || typeof resolved !== "string" || !resolved.trim()) {
      throw new UsageError(`resolved target directory for '${effectiveTarget}' is unusable`);
    }
    targetDir = path.resolve(resolved);
  }

  const taxonomies = selectTaxonomies(flags);
  const wantedNames = flags["--skill"]
    ? flags["--skill"].split(",").map((s) => s.trim()).filter(Boolean)
    : null;

  if (wantedNames) {
    const catalogNames = new Set(allSkills.map((s) => s.name));
    const unknownWanted = wantedNames.filter((n) => !catalogNames.has(n));
    if (unknownWanted.length > 0) {
      throw new CliDomainError(`Unknown skills: ${unknownWanted.join(", ")}`);
    }
  }

  let selected;
  const applyConfigScope = Boolean(
    flags["--preset"] || flags["--config"] || (cfgData && !wantedNames && !taxonomies)
  );
  if (scopedSkillNames !== null && applyConfigScope) {
    selected = allSkills.filter((s) => scopedSkillNames.has(s.name));
    if (wantedNames) {
      selected = selected.filter((s) => wantedNames.includes(s.name));
    }
    if (taxonomies) {
      selected = selected.filter(
        (s) => taxonomies.includes(s.taxonomy) || taxonomies.includes(s.source)
      );
    }
  } else {
    selected = allSkills.filter((s) => {
      if (s.source !== "core") return Boolean(wantedNames?.includes(s.name) || taxonomies?.includes(s.source));
      if (wantedNames && taxonomies) return wantedNames.includes(s.name) && taxonomies.includes(s.taxonomy);
      if (wantedNames) return wantedNames.includes(s.name);
      if (taxonomies) return taxonomies.includes(s.taxonomy);
      return true;
    });
  }

  if (selected.length === 0) {
    process.stderr.write("No skills matched the selection.\n");
    return 1;
  }

  await mkdir(targetDir, { recursive: true });
  for (const skill of selected) {
    await cp(skill.dir, path.join(targetDir, skill.name), { recursive: true, force: true });
  }

  if (flags["--json"]) {
    process.stdout.write(
      JSON.stringify(
        {
          pack_version: await packVersion(),
          target: targetDir,
          ...(effectivePreset ? { preset: effectivePreset } : {}),
          installed: selected.map((s) => ({
            name: s.name,
            source: s.source === "core" ? s.taxonomy : `overlay/${s.source}`,
          })),
        },
        null,
        2
      ) + "\n"
    );
  } else {
    process.stdout.write(`Installed ${selected.length} skills to ${targetDir}\n`);
    for (const s of selected) {
      process.stdout.write(`  ${s.name} (${s.source === "core" ? s.taxonomy : `overlay/${s.source}`})\n`);
    }
  }
  return 0;
}

async function main() {
  const { command, flags } = parseArgs(process.argv.slice(2));
  if (flags["--version"] || command === "version") {
    process.stdout.write(`${await packVersion()}\n`);
    return 0;
  }
  if ((flags["--list-presets"] || flags["--presets"]) && command === undefined) {
    return cmdListPresets(flags);
  }
  if (flags["--help"] || command === "help" || command === undefined) {
    process.stdout.write(USAGE);
    return command === undefined && !flags["--help"] ? 2 : 0;
  }
  if (command === "list") return cmdList(flags);
  if (command === "install") return cmdInstall(flags);
  throw new UsageError(`unknown command: ${command}`);
}

main()
  .then((code) => {
    process.exitCode = code;
  })
  .catch((error) => {
    if (error instanceof UsageError) {
      process.stderr.write(`${error.message}\n\n${USAGE}`);
      process.exitCode = 2;
    } else if (error instanceof YamlParseError) {
      process.stderr.write(`YAML parse error: ${error.message}\n`);
      process.exitCode = 2;
    } else if (error instanceof CliDomainError) {
      process.stderr.write(`${error.message}\n`);
      process.exitCode = 1;
    } else {
      process.stderr.write(`${error.stack ?? error}\n`);
      process.exitCode = 1;
    }
  });
