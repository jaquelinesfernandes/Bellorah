import { expect, test } from "@playwright/test";
import { toInstant } from "../src/lib/time";

const shots = process.env.E2E_SHOTS;

// Celular estreito: é onde o layout estoura primeiro.
test.use({ viewport: { width: 360, height: 780 } });

test("converte o horário local da empresa para UTC", () => {
  expect(toInstant("2027-01-04", "10:00", "America/Sao_Paulo")).toBe("2027-01-04T13:00:00.000Z");
  expect(toInstant("2027-03-15", "10:00", "America/New_York")).toBe("2027-03-15T14:00:00.000Z");
});

test("dono cadastra o salão, monta a equipe, agenda e cancela", async ({ page }) => {
  const email = `dono${Date.now()}@example.com`;
  const shot = async (name: string) => {
    if (shots) await page.screenshot({ path: `${shots}/${name}.png`, fullPage: true });
  };

  await page.goto("/");
  await expect(page).toHaveURL(/entrar/);
  await page.getByRole("link", { name: "Cadastre seu salão" }).click();
  await page.getByLabel("Nome do salão").fill("Studio Teste");
  await page.getByLabel("Telefone com DDD").fill("(11) 99999-0000");
  await page.getByLabel("Endereço").fill("Rua Teste, 1");
  await page.getByLabel("Seu e-mail").fill(email);
  await page.getByLabel("Senha (10 caracteres ou mais)").fill("senha-de-teste-123");
  await page.getByRole("button", { name: "Criar conta" }).click();
  await expect(page.getByText("Falta pouco para começar")).toBeVisible();
  await shot("1-inicio");

  await page.getByRole("link", { name: "Serviços", exact: true }).first().click();
  await page.getByRole("button", { name: "Novo serviço" }).click();
  await page.getByLabel("Nome").fill("Corte");
  await page.getByLabel("Preço em reais").fill("50");
  await page.getByRole("button", { name: "Salvar" }).click();
  await expect(page.getByText("30 min · R$ 50,00")).toBeVisible();

  await page.getByRole("link", { name: "Equipe" }).click();
  await page.getByLabel("Nome de quem atende").fill("Ana");
  await page.getByRole("button", { name: "Adicionar" }).click();
  await page.getByLabel("Corte").check();
  await page.getByRole("button", { name: "Salvar serviços" }).click();
  await expect(page.getByText("Serviços salvos.")).toBeVisible();
  await page.getByRole("button", { name: "Salvar horários" }).click();
  await expect(page.getByText("Horários salvos.")).toBeVisible();
  // Nada pode passar da largura da tela, senão o conteúdo cobre o menu.
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(360);

  await page.getByRole("link", { name: "Agenda" }).click();
  await page.getByRole("button", { name: "Novo horário" }).click();
  const dialog = page.getByRole("dialog");
  // O campo de horário aparece desde a abertura, dizendo o que falta.
  await expect(dialog.getByText("Escolha o serviço e com quem")).toBeVisible();
  await dialog.getByLabel("Serviço").selectOption({ index: 1 });
  await dialog.getByLabel("Com quem").selectOption({ label: "Ana" });
  // Uma segunda-feira no futuro, dia em que a equipe trabalha.
  const day = new Date(Date.now() + 14 * 86_400_000);
  day.setUTCDate(day.getUTCDate() + ((8 - day.getUTCDay()) % 7));
  await dialog.getByLabel("Dia").fill(day.toISOString().slice(0, 10));
  await dialog.getByRole("button", { name: "10:00" }).click();
  await dialog.getByLabel("Nome do cliente").fill("Bia");
  await dialog.getByLabel("WhatsApp com DDD").fill("11 98888-7777");
  await shot("2-novo-horario");
  await dialog.getByRole("button", { name: "Agendar" }).click();
  await expect(dialog).toBeHidden();

  // A agenda vai sozinha para o dia marcado.
  const card = page.getByRole("button", { name: /10:00 · Bia/ });
  await expect(card).toContainText("Marcado");
  await shot("3-agenda");

  await card.click();
  await page.getByRole("button", { name: "Cancelar horário" }).click();
  await page.getByRole("button", { name: "Sim, cancelar" }).click();
  await expect(card).toContainText("Cancelado");

  await page.getByRole("link", { name: "Fila" }).click();
  await expect(page.getByText("Ninguém na fila")).toBeVisible();
  await page.getByRole("link", { name: "WhatsApp" }).click();
  await expect(page.getByText("Nenhum número vinculado")).toBeVisible();
  await shot("4-whatsapp");
});
