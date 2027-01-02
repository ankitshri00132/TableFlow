import { spawnSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "node:url";

const frontend = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const root = path.resolve(frontend, "..");
const python = path.join(root, "backend", ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
const fixtureScript = path.join(root, "scripts", "e2e_fixture.py");
const setup = spawnSync(python, [fixtureScript, "create"], { cwd: root, encoding: "utf8" });
if (setup.status !== 0) {
  console.error("Browser fixture setup failed. Check the local test database configuration.");
  // Avoid printing a database exception containing connection credentials.
  process.exit(1);
}
const fixture = JSON.parse(setup.stdout);
let code;
try {
  const result = spawnSync(process.execPath, [path.join(frontend, "node_modules", "@playwright", "test", "cli.js"), "test", ...process.argv.slice(2)], {
    cwd: frontend,
    stdio: "inherit",
    env: {
      ...process.env,
      APP_ENV: "test",
      DATABASE_URL: fixture.database_url,
      APP_ORIGIN: "http://localhost:3001",
      COOKIE_SECURE: "false",
      LOGIN_LIMIT: "100",
      RESERVATION_DEMO_ENABLED: "true",
      RESERVATION_DEMO_SECRET: randomBytes(32).toString("hex"),
      BACKEND_URL: "http://127.0.0.1:8001",
      E2E_PASSWORD: fixture.password,
    },
  });
  code = result.status ?? 1;
} finally {
  const cleanup = spawnSync(python, [fixtureScript, "drop", fixture.schema], { cwd: root, stdio: "pipe" });
  if (cleanup.status !== 0) {
    console.error("Browser fixture cleanup failed; only the generated e2e_ schema may need cleanup.");
    code = 1;
  }
}
process.exit(code);
