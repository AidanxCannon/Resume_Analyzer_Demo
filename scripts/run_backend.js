import { spawn, spawnSync } from "child_process";
import fs from "fs";
import path from "path";
import os from "os";

const PROJECT_ROOT = process.cwd();

const isWsl = (() => {
  if (os.platform() !== "linux") {
    return false;
  }
  try {
    const version = fs.readFileSync("/proc/version", "utf8");
    return version.toLowerCase().includes("microsoft");
  } catch {
    return false;
  }
})();

const inWinMount = PROJECT_ROOT.startsWith("/mnt/c/");
if (isWsl && inWinMount) {
  console.warn(
    "\u26A0\uFE0F Project detected under /mnt/c/. For best compatibility, move it into your WSL home directory (e.g., ~/projects)."
  );
}

function resolvePythonPath() {
  const venvPath = isWsl
    ? path.join(PROJECT_ROOT, ".venv", "bin", "python")
    : path.join(PROJECT_ROOT, ".venv", "Scripts", "python.exe");
  if (fs.existsSync(venvPath)) {
    return venvPath;
  }
  const fallback = isWsl ? "python3" : "python";
  if (process.env.PYTHONPATH && fs.existsSync(process.env.PYTHONPATH)) {
    return process.env.PYTHONPATH;
  }
  console.warn(
    `Resolved virtualenv python not found (${venvPath}). Falling back to ${fallback}.`
  );
  return fallback;
}

const pythonPath = resolvePythonPath();
console.log(`Using Python interpreter: ${pythonPath}`);

const requirementsPath = path.join(PROJECT_ROOT, "requirements.txt");
if (!fs.existsSync(requirementsPath)) {
  console.error("requirements.txt not found in project root.");
  process.exit(1);
}

const cacheDir = path.join(os.homedir(), ".cache", "pip");
fs.mkdirSync(cacheDir, { recursive: true });

const pipEnv = {
  ...process.env,
  PIP_CACHE_DIR: cacheDir,
};

const pipResult = spawnSync(pythonPath, ["-m", "pip", "install", "-r", requirementsPath], {
  stdio: "inherit",
  env: pipEnv,
});

if (pipResult.error && pipResult.error.code === "ENOENT") {
  console.error("Python interpreter not found. Ensure the virtual environment exists.");
  process.exit(1);
}

if (pipResult.status !== 0) {
  process.exit(pipResult.status || 1);
}

const pythonProcess = spawn(pythonPath, ["app.py"], {
  stdio: "inherit",
  cwd: PROJECT_ROOT,
});

const handleExit = (code) => {
  pythonProcess.kill();
  process.exit(typeof code === "number" ? code : 0);
};

["SIGINT", "SIGTERM", "SIGQUIT"].forEach((signal) => {
  process.on(signal, () => handleExit(0));
});

pythonProcess.on("exit", handleExit);
