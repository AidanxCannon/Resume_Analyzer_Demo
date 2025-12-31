const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");

const ROOT = path.resolve(__dirname, "..");
const SRC_DIR = path.join(ROOT, "src");
const exts = new Set([".js", ".jsx", ".ts", ".tsx"]);
const modifiedFiles = [];
const skipLint = process.env.SKIP_LINT === "true";

function sanitizeFile(filePath) {
  const original = fs.readFileSync(filePath, "utf8");
  const sanitized = original.replace(/\\\"/g, '"');
  if (sanitized !== original) {
    fs.writeFileSync(filePath, sanitized, "utf8");
    modifiedFiles.push(path.relative(ROOT, filePath));
  }
}

function walk(dir) {
  const entries = fs.readdirSync(dir, { withFileTypes: true });
  for (const entry of entries) {
    const entryPath = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      walk(entryPath);
    } else {
      const ext = path.extname(entry.name);
      if (exts.has(ext)) {
        sanitizeFile(entryPath);
      }
    }
  }
}

try {
  if (!fs.existsSync(SRC_DIR)) {
    console.log(`[fix_quotes_and_lint] src directory not found at ${SRC_DIR}`);
    process.exit(0);
  }

  walk(SRC_DIR);

  if (modifiedFiles.length) {
    console.log("[fix_quotes_and_lint] Updated files:");
    for (const file of modifiedFiles) {
      console.log(`  - ${file}`);
    }
  } else {
    console.log("[fix_quotes_and_lint] No escaped quotes found.");
  }

  if (skipLint) {
    console.log("[fix_quotes_and_lint] SKIP_LINT=true detected. Skipping ESLint step.");
    process.exit(0);
  }

  console.log("[fix_quotes_and_lint] Running ESLint --fix...");
  execSync("npx eslint src --ext .js,.jsx,.ts,.tsx --fix", {
    stdio: "inherit",
    cwd: ROOT,
    shell: true,
  });

  console.log("[fix_quotes_and_lint] Completed successfully.");
} catch (error) {
  console.error("[fix_quotes_and_lint] Failed:", error.message || error);
  process.exit(1);
}
