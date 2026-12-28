import { defineConfig, devices } from "@playwright/test";

// Usa o banco de testes do docker-compose e o Edge já instalado no computador.
const api = "http://127.0.0.1:8766";
const mercadoPago = "http://127.0.0.1:8767";
// Chave só dos testes, no formato que a cifragem exige.
const testKey = `${Buffer.alloc(32, 7).toString("base64url")}=`;
// Python do ambiente criado por `uv sync` no backend.
const python = process.platform === "win32" ? ".venv\\Scripts\\python.exe" : ".venv/bin/python";

export default defineConfig({
  testDir: "e2e",
  timeout: 90_000,
  workers: 1,
  use: {
    ...devices["Pixel 7"],
    channel: process.env.E2E_BROWSER ?? "msedge",
    baseURL: "http://localhost:3100",
    screenshot: "only-on-failure",
    // Guarda o passo a passo quando um teste falha.
    trace: "retain-on-failure",
  },
  webServer: [
    { command: "node e2e/fake-mercadopago.mjs", port: 8767 },
    {
      command: `${python} -m alembic upgrade head && ${python} -m uvicorn --factory bellorah.main:create_app --port 8766`,
      cwd: "../backend",
      url: `${api}/health`,
      env: {
        DATABASE_URL:
          "postgresql+psycopg://bellorah_app:bellorah_app_dev@127.0.0.1:55432/bellorah_test",
        MIGRATION_DATABASE_URL:
          "postgresql+psycopg://bellorah_owner:bellorah_dev@127.0.0.1:55432/bellorah_test",
        COOKIE_SECURE: "false",
        ENCRYPTION_KEY: testKey,
        MERCADOPAGO_API_URL: mercadoPago,
        PUBLIC_URL: "http://localhost:3100",
        // O e-mail cai no Mailpit do docker-compose.
        SMTP_HOST: "127.0.0.1",
        SMTP_PORT: "51025",
        SMTP_TLS: "false",
        // Vazias de propósito: o backend/.env do computador não pode mudar o teste.
        REDIS_URL: "",
        ANTHROPIC_API_KEY: "",
        GROQ_API_KEY: "",
        WHATSAPP_APP_SECRET: "",
      },
    },
    {
      command: "npm run build && npm run start -- -p 3100",
      url: "http://localhost:3100/entrar",
      env: { API_URL: api },
      timeout: 300_000,
    },
  ],
});
