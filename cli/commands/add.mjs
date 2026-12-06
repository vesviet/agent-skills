import { loadSkillManifest } from "../utils/skill-manifest.mjs";
import { detectPlatform, getPlatformConfigDir } from "../utils/platform-detect.mjs";
import { copySkillToPlatform } from "../adapters/index.mjs";
import { glob } from "glob";
import { readFileSync, writeFileSync, mkdirSync, existsSync } from "fs";
import { join, dirname } from "path";

export async function addCommand(source, options) {
  const verbose = options.verbose || false;
  const dryRun = options.dryRun || false;
  const globalInstall = options.global || false;

  // Load skill manifest from source
  console.log(`Loading skill manifest from ${source}...`);
  
  let skills = [];
  let packName = "unknown";
  
  if (source.startsWith("@") || source.startsWith("github:")) {
    // NPM or GitHub source - for now use local pack
    console.log("Remote sources not yet implemented, using local pack");
    const manifest = await loadSkillManifest();
    skills = manifest.skills;
    packName = manifest.name;
  } else {
    // Local path
    const manifest = await loadSkillManifest(source);
    skills = manifest.skills;
    packName = manifest.name;
  }

  if (options.list) {
    console.log(`\nAvailable skills in ${packName}:`);
    for (const skill of skills) {
      console.log(`  - ${skill.name}: ${skill.description}`);
    }
    return;
  }

  if (options.skill) {
    // Install single skill
    const skill = skills.find(s => s.name === options.skill);
    if (!skill) {
      console.error(`Skill '${options.skill}' not found in ${packName}`);
      process.exit(1);
    }
    await installSkill(skill, options, globalInstall, dryRun, verbose);
    return;
  }

  // Install all skills
  console.log(`Installing ${skills.length} skills from ${packName}...`);
  
  let success = 0;
  let failed = 0;
  
  for (const skill of skills) {
    try {
      await installSkill(skill, options, globalInstall, dryRun, verbose);
      success++;
      if (verbose) console.log(`  ✓ ${skill.name}`);
    } catch (err) {
      failed++;
      console.error(`  ✗ ${skill.name}: ${err.message}`);
    }
  }
  
  console.log(`\nDone: ${success} installed, ${failed} failed`);
  if (failed > 0) process.exit(1);
}

async function installSkill(skill, options, globalInstall, dryRun, verbose) {
  const targetPlatform = options.target || "auto";
  const platforms = targetPlatform === "auto" ? await detectPlatform() : [targetPlatform];
  
  for (const platform of platforms) {
    const configDir = getPlatformConfigDir(platform, globalInstall);
    const skillPath = join(configDir, "skills", skill.name);
    
    if (verbose) {
      console.log(`  Installing ${skill.name} to ${platform} (${configDir})`);
    }
    
    if (!dryRun) {
      await copySkillToPlatform(skill, platform, configDir);
    }
  }
}