import { expect, test, type Page } from "@playwright/test";

test.use({ viewport: { width: 360, height: 780 } });
test.describe.configure({ mode: "serial" });

const run = Date.now();
const email = `salao${run}@example.com`;
const slug = `teste-${run}`;
const password = "senha-de-teste-123";
const mailpit = "http://127.0.0.1:58025/api/v1";

async function login(page: Page, secret = password) {
  await page.goto("/entrar");
  await page.getByLabel("E-mail").fill(email);
  await page.getByLabel("Senha").fill(secret);
  await page.getByRole("button", { name: "Entrar" }).click();
  await expect(page.getByRole("link", { name: "Dados do salão" })).toBeVisible();
}

// A segunda-feira da semana seguinte, dia em que a equipe trabalha.
function monday(): string {
  const day = new Date(Date.now() + 7 * 86_400_000);
  day.setUTCDate(day.getUTCDate() + ((8 - day.getUTCDay()) % 7));
  return day.toISOString().slice(0, 10);
}

async function book(page: Page, phone: string) {
  await page.goto(`/agendar/${slug}`);
  await page.getByLabel("Serviço").selectOption({ index: 1 });
  await page.getByLabel("Dia").fill(monday());
  await page.getByRole("group", { name: "Horários" }).getByRole("button").first().click();
  await page.getByLabel("Seu nome").fill("Cliente Teste");
  await page.getByLabel("Telefone com DDD").fill(phone);
  await page.getByRole("button", { name: "Marcar horário" }).click();
}

async function noOverflow(page: Page) {
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(360);
}

test("dono prepara o salão, edita os dados e liga o link", async ({ page }) => {
  // O cadastro e a equipe entram pela API: as telas deles são testadas em painel.spec.ts.
  const api = page.request;
  const created = await api.post("/api/auth/register", {
    data: {
      company_name: "Studio E2E",
      phone: "+5511900000000",
      address: "Rua Teste, 1",
      email,
      password,
    },
  });
  expect(created.status()).toBe(201);
  const id = async (path: string, data: object) =>
    ((await (await api.post(`/api${path}`, { data })).json()) as { id: string }).id;
  const service = await id("/services", {
    name: "Corte",
    duration_minutes: 60,
    price_cents: 8000,
  });
  const professional = await id("/professionals", { name: "Ana" });
  await api.put(`/api/professionals/${professional}/services`, { data: [service] });
  await api.put(`/api/professionals/${professional}/working-hours`, {
    data: [0, 1, 2, 3, 4].map((weekday) => ({ weekday, start_time: "09:00", end_time: "18:00" })),
  });

  await page.goto("/salao");
  await page.getByLabel("Nome do salão").fill("Studio Renomeado");
  await page.getByRole("button", { name: "Salvar", exact: true }).click();
  await expect(page.getByText("Studio Renomeado")).toBeVisible();
  await page.getByLabel(/Endereço \(ex/).fill(slug);
  await page.getByRole("button", { name: "Salvar link" }).click();
  await expect(page.getByRole("link", { name: new RegExp(`/agendar/${slug}`) })).toBeVisible();
  await expect(page.getByText("falta a chave da IA")).toBeVisible();
  await noOverflow(page);
});

test("cliente marca pelo link sem login", async ({ page }) => {
  await book(page, "11 90000-0001");
  await expect(page.getByText("Horário marcado")).toBeVisible();
  await noOverflow(page);
});

test("com sinal ligado, o link mostra o Pix e a agenda mostra pendente", async ({ page }) => {
  await login(page);
  await page.goto("/salao");
  await page.getByLabel("Sinal em % do serviço").fill("30");
  await page.getByLabel("Token de acesso").fill("TEST-token-ficticio");
  await page.getByRole("button", { name: "Salvar sinal" }).click();
  await expect(page.getByLabel("Token (em branco mantém o atual)")).toBeVisible();

  await book(page, "11 90000-0002");
  await expect(page.getByText("Horário reservado")).toBeVisible();
  await expect(page.getByText("R$ 24,00")).toBeVisible();
  await expect(page.getByLabel("Pix copia e cola")).toHaveValue("000201-PIX-DE-TESTE");
  await noOverflow(page);
});

test("resumo do mês abre com os números", async ({ page }) => {
  await login(page);
  await page.getByRole("link", { name: "Resumo" }).click();
  await page.getByLabel("Mês").fill(monday().slice(0, 7));
  await expect(page.getByText("2 horários marcados")).toBeVisible();
  await noOverflow(page);
});

test("profissional recebe o convite e vê só a própria agenda", async ({ page, browser }) => {
  const staff = `ana${run}@example.com`;
  await login(page);
  await page.getByRole("link", { name: "Equipe" }).click();
  await page.getByRole("link", { name: "Serviços e horários" }).click();
  await page.getByLabel("E-mail da pessoa").fill(staff);
  await page.getByRole("button", { name: "Enviar convite" }).click();
  await expect(page.getByText("Convite enviado.")).toBeVisible();
  await noOverflow(page);

  let link = "";
  await expect(async () => {
    const found = await page.request.get(`${mailpit}/search?query=to:${staff}`);
    const { messages } = (await found.json()) as { messages: { ID: string }[] };
    const message = await page.request.get(`${mailpit}/message/${messages[0].ID}`);
    link = ((await message.json()) as { Text: string }).Text.match(/http\S+#\S+/)![0];
  }).toPass({ timeout: 10_000 });

  // Outro navegador, para não misturar com a sessão do dono.
  const context = await browser.newContext({ viewport: { width: 360, height: 780 } });
  const own = await context.newPage();
  await own.goto(link);
  await own.getByLabel(/Senha nova/).fill(password);
  await own.getByRole("button", { name: "Salvar" }).click();
  await expect(own.getByText("Senha trocada.")).toBeVisible();
  await own.goto("/entrar");
  await own.getByLabel("E-mail").fill(staff);
  await own.getByLabel("Senha").fill(password);
  await own.getByRole("button", { name: "Entrar" }).click();

  await expect(own.getByRole("heading", { name: "Minha agenda" })).toBeVisible();
  await expect(own.getByRole("button", { name: "Novo horário" })).toHaveCount(0);
  await expect(own.getByRole("link", { name: "Dados do salão" })).toHaveCount(0);
  await expect(own.getByRole("navigation", { name: "Principal" })).toHaveCount(0);
  await own.goto("/resumo");
  await expect(own.getByRole("heading", { name: "Minha agenda" })).toBeVisible();
  await noOverflow(own);
  await context.close();
});

test("dono exclui os dados de uma cliente", async ({ page }) => {
  await login(page);
  await page.goto("/salao");
  await page.getByLabel("Telefone da cliente, com DDD").fill("11 90000-0001");
  await page.getByRole("button", { name: "Excluir dados" }).click();
  await page.getByRole("button", { name: "Sim, excluir sem volta" }).click();
  await expect(page.getByText("Dados excluídos. Horários cancelados: 1.")).toBeVisible();
  await noOverflow(page);
});

test("dono recupera a senha pelo e-mail", async ({ page }) => {
  await page.goto("/entrar");
  await page.getByRole("link", { name: "Esqueci minha senha" }).click();
  await page.getByLabel("E-mail").fill(email);
  await page.getByRole("button", { name: "Enviar o link" }).click();
  await expect(page.getByText("Se houver uma conta")).toBeVisible();

  let link = "";
  await expect(async () => {
    const found = await page.request.get(`${mailpit}/search?query=to:${email}`);
    const { messages } = (await found.json()) as { messages: { ID: string }[] };
    const message = await page.request.get(`${mailpit}/message/${messages[0].ID}`);
    link = ((await message.json()) as { Text: string }).Text.match(/http\S+#\S+/)![0];
  }).toPass({ timeout: 10_000 });

  await page.goto(link);
  await page.getByLabel(/Senha nova/).fill("outra-senha-456");
  await page.getByRole("button", { name: "Salvar" }).click();
  await expect(page.getByText("Senha trocada.")).toBeVisible();
  await login(page, "outra-senha-456");
});
