import { loadSkillManifest } from "../utils/skill-manifest.mjs";
import { detectPlatform, getPlatformConfigDir } from "../utils/platform-detect.mjs";
import { copySkillToPlatform } from "../adapters/index.mjs";

export async function installCommand(skillName, options) {
  const globalInstall = options.global || false;
  const dryRun = options.dryRun || false;
  
  const manifest = await loadSkillManifest();
  const skill = manifest.skills.find(s => s.name === skillName);
  
  if (!skill) {
    console.error(`Skill '${skillName}' not found`);
    process.exit(1);
  }
  
  let platforms = [];
  if (options.auto) {
    platforms = await detectPlatform();
    if (platforms.length === 0) {
      console.error("No target platform detected. Pass --target <platform>.");
      process.exit(1);
    }
    console.log(`Auto-detected platforms: ${platforms.join(", ")}`);
  } else if (options.target) {
    platforms = [options.target];
  } else {
    console.error("Either --target <platform> or --auto is required");
    process.exit(1);
  }
  
  for (const platform of platforms) {
    const configDir = getPlatformConfigDir(platform, globalInstall);
    
    console.log(`Installing ${skill.name} to ${platform} (${configDir})...`);
    
    if (!dryRun) {
      await copySkillToPlatform(skill, platform, configDir);
      console.log(`  ✓ Done`);
    } else {
      console.log(`  [DRY RUN] Would install to ${configDir}/skills/${skill.name}`);
    }
  }
}