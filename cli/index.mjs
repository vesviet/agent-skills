#!/usr/bin/env node
/** @vesviet/agent-skills CLI - Cross-platform skill installer

Usage:
  npx @vesviet/agent-skills add @vesviet/agent-skills              # Install all skills
  npx @vesviet/agent-skills add @vesviet/agent-skills --skill conduct-research  # Single skill
  npx @vesviet/agent-skills add @vesviet/agent-skills --list       # Browse before install
  npx @vesviet/agent-skills list                                   # List available skills
  npx @vesviet/agent-skills search <query>                         # Search skills
  npx @vesviet/agent-skills install <skill> --target <platform>    # Install to specific platform
*/

import { Command } from "commander";
import { fileURLToPath } from "url";
import { dirname, join } from "path";
import { existsSync, readFileSync } from "fs";

import { addCommand } from "./commands/add.mjs";
import { listCommand } from "./commands/list.mjs";
import { searchCommand } from "./commands/search.mjs";
import { installCommand } from "./commands/install.mjs";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const PACKAGE_ROOT = join(__dirname, "..");

const PKG_VERSION = JSON.parse(readFileSync(join(PACKAGE_ROOT, "package.json"), "utf8")).version;

const program = new Command();

program
  .name("@vesviet/agent-skills")
  .description("Cross-platform agent skills installer for AI coding assistants")
  .version(PKG_VERSION)
  .helpOption("-h, --help", "Display help")
  .option("--global", "Install to user-level config (~/.config)")
  .option("--dry-run", "Show what would be done without making changes")
  .option("--verbose", "Enable verbose output");

program
  .command("add <source>")
  .description("Add skills from a source pack")
  .option("-s, --skill <name>", "Install a single skill by name")
  .option("-l, --list", "List available skills in the pack before installing")
  .option("-t, --target <platform>", "Target platform (claude-code, cursor, gemini, antigravity, opencode, windsurf, copilot, codex, kiro, commandcode, auto)")
  .option("--global", "Install to user-level config")
  .option("--dry-run", "Show what would be done without making changes")
  .action(addCommand);

program
  .command("list [source]")
  .description("List available skills from a source pack")
  .option("-c, --category <name>", "Filter by category")
  .option("--format <type>", "Output format: table, json, yaml", "table")
  .action(listCommand);

program
  .command("search <query>")
  .description("Search skills by keyword")
  .option("-c, --category <name>", "Filter by category")
  .option("--format <type>", "Output format: table, json", "table")
  .action(searchCommand);

program
  .command("install <skill>")
  .description("Install a single skill to target platform")
  .option("-t, --target <platform>", "Target platform (required unless --auto)")
  .option("--auto", "Auto-detect platform")
  .option("--global", "Install to user-level config")
  .option("--dry-run", "Show what would be done without making changes")
  .action(installCommand);

// Hidden command for internal use
program
  .command("detect-platform", { hidden: true })
  .description("Detect current AI platform")
  .action(async () => {
    const { detectPlatform } = await import("./utils/platform-detect.mjs");
    console.log(await detectPlatform());
  });

program.parseAsync(process.argv).catch((err) => {
  console.error("Error:", err.message);
  process.exit(1);
});