import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const frontendDir = path.resolve(path.dirname(__filename), "..");
const repoRoot = path.resolve(frontendDir, "..");
const sourceDir = path.join(repoRoot, "backend", "data", "eval");
const targetDir = path.join(frontendDir, "public", "data", "eval");

const files = [
  "evaluation_report.json",
  "evaluation_report.md",
  "representative_hands.json",
];

fs.mkdirSync(targetDir, { recursive: true });

for (const file of files) {
  const source = path.join(sourceDir, file);
  const target = path.join(targetDir, file);
  if (!fs.existsSync(source)) {
    console.warn(`Skipping missing evaluation asset: ${source}`);
    continue;
  }
  fs.copyFileSync(source, target);
  console.log(`Synced ${file} -> ${path.relative(repoRoot, target)}`);
}
