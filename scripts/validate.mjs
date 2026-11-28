#!/usr/bin/env node
// Consistency checks for the JPro Shared Skills marketplace.
// Usage: node scripts/validate.mjs
import { readFileSync, readdirSync, existsSync, statSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const errors = [];
const warn = [];

function json(path) {
  try {
    return JSON.parse(readFileSync(path, "utf8"));
  } catch (e) {
    errors.push(`${path}: ${e.message}`);
    return null;
  }
}

function frontmatter(path) {
  const text = readFileSync(path, "utf8");
  const m = text.match(/^---\n([\s\S]*?)\n---/);
  if (!m) return null;
  const fm = {};
  let key = null;
  for (const line of m[1].split("\n")) {
    const kv = line.match(/^(\w[\w-]*):\s*(.*)$/);
    if (kv) {
      key = kv[1];
      fm[key] = kv[2].replace(/^[>|][-+]?\s*$/, "").trim();
    } else if (key && /^\s+\S/.test(line)) {
      fm[key] = (fm[key] + " " + line.trim()).trim();
    }
  }
  return fm;
}

// --- Load marketplaces ---
const claudeMp = json(join(root, ".claude-plugin", "marketplace.json"));
const codexMp = json(join(root, ".agents", "plugins", "marketplace.json"));

const claudeNames = new Set((claudeMp?.plugins ?? []).map((p) => p.name));
const codexNames = new Set((codexMp?.plugins ?? []).map((p) => p.name));

if (claudeMp && codexMp && claudeMp.name !== codexMp.name)
  errors.push(`Marketplace names differ: ${claudeMp.name} vs ${codexMp.name}`);

// --- Check each plugin directory ---
const pluginsDir = join(root, "plugins");
const pluginDirs = existsSync(pluginsDir)
  ? readdirSync(pluginsDir).filter((d) => statSync(join(pluginsDir, d)).isDirectory())
  : [];

for (const name of pluginDirs) {
  const dir = join(pluginsDir, name);
  const claude = json(join(dir, ".claude-plugin", "plugin.json"));
  const codex = json(join(dir, ".codex-plugin", "plugin.json"));

  if (!claude) errors.push(`${name}: missing/invalid .claude-plugin/plugin.json`);
  if (!codex) errors.push(`${name}: missing/invalid .codex-plugin/plugin.json`);

  if (claude && codex) {
    for (const field of ["name", "version", "description"]) {
      if (claude[field] !== codex[field])
        errors.push(`${name}: manifests disagree on "${field}"`);
    }
    if (claude.name !== name)
      errors.push(`${name}: manifest name "${claude.name}" != directory name`);
  }

  // A version in the Claude marketplace entry is optional, but a stale one misleads users.
  const mpVersion = claudeMp?.plugins?.find((p) => p.name === name)?.version;
  if (claude && mpVersion !== undefined && mpVersion !== claude.version)
    errors.push(`${name}: .claude-plugin/marketplace.json says version ${mpVersion}, plugin.json says ${claude.version}`);

  // A bundled server must be buildable from a pinned lockfile and carry the plugin's version.
  const serverPkg = join(dir, "server", "package.json");
  if (existsSync(serverPkg)) {
    if (!existsSync(join(dir, "server", "package-lock.json")))
      errors.push(`${name}: server/package.json has no package-lock.json`);
    const pkg = json(serverPkg);
    if (claude && pkg && pkg.version !== claude.version)
      errors.push(`${name}: server/package.json says version ${pkg.version}, plugin.json says ${claude.version}`);
  }

  if (!claudeNames.has(name)) errors.push(`${name}: not listed in .claude-plugin/marketplace.json`);
  if (!codexNames.has(name)) errors.push(`${name}: not listed in .agents/plugins/marketplace.json`);

  // Skills: SKILL.md with name + description frontmatter
  const skillsDir = join(dir, "skills");
  if (existsSync(skillsDir)) {
    for (const s of readdirSync(skillsDir)) {
      const skillMd = join(skillsDir, s, "SKILL.md");
      if (!existsSync(skillMd)) {
        errors.push(`${name}: skills/${s}/ has no SKILL.md`);
        continue;
      }
      const fm = frontmatter(skillMd);
      if (!fm) errors.push(`${name}: skills/${s}/SKILL.md has no YAML frontmatter`);
      else {
        if (!fm.name) errors.push(`${name}: skills/${s}/SKILL.md frontmatter missing "name"`);
        if (!fm.description) errors.push(`${name}: skills/${s}/SKILL.md frontmatter missing "description"`);
        const extra = Object.keys(fm).filter((k) => !["name", "description", "compatibility", "license", "disable-model-invocation"].includes(k));
        if (extra.length) warn.push(`${name}: skills/${s}/SKILL.md has extra frontmatter (${extra.join(", ")}) — Codex may ignore these`);
      }
    }
  } else if (!existsSync(join(dir, "hooks")) && !existsSync(join(dir, ".mcp.json"))) {
    warn.push(`${name}: plugin has no skills/, hooks/, or .mcp.json`);
  }

  if (!existsSync(join(root, "evals", name))) warn.push(`${name}: no evals/ directory`);
}

// --- Marketplace entries must point at existing local plugins (or git sources) ---
for (const p of claudeMp?.plugins ?? []) {
  if (typeof p.source === "string" && !existsSync(join(root, p.source)))
    errors.push(`Claude marketplace: source ${p.source} does not exist`);
}
for (const p of codexMp?.plugins ?? []) {
  const src = p.source;
  if (src?.source === "local" && !existsSync(join(root, src.path)))
    errors.push(`Codex marketplace: path ${src.path} does not exist`);
  if (!p.policy?.installation) errors.push(`Codex marketplace: ${p.name} missing policy.installation`);
}

for (const w of warn) console.log(`WARN  ${w}`);
for (const e of errors) console.log(`ERROR ${e}`);
console.log(errors.length ? `\n${errors.length} error(s)` : `\nOK — ${pluginDirs.length} plugin(s) validated`);
process.exit(errors.length ? 1 : 0);
