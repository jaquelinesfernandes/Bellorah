"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button, ErrorBox, Field, useAction } from "@/components/ui";
import { api } from "@/lib/api";

const TIMEZONES = [
  ["America/Sao_Paulo", "Brasília"],
  ["America/Manaus", "Manaus"],
  ["America/Cuiaba", "Cuiabá"],
  ["America/Rio_Branco", "Rio Branco"],
  ["America/Noronha", "Fernando de Noronha"],
];

export default function Register() {
  const router = useRouter();
  const { busy, error, run } = useAction();

  async function submit(form: FormData) {
    const data = Object.fromEntries(form) as Record<string, string>;
    data.phone = data.phone.replace(/[^\d+]/g, "");
    if (await run(() => api("/auth/register", "POST", data))) router.replace("/");
  }

  return (
    <main className="page narrow">
      <h1>Cadastre seu salão</h1>
      <form
        method="post"
        className="stack"
        onSubmit={(event) => {
          event.preventDefault();
          void submit(new FormData(event.currentTarget));
        }}
      >
        <Field label="Nome do salão">
          <input name="company_name" maxLength={120} required />
        </Field>
        <Field label="Telefone com DDD">
          <input name="phone" type="tel" autoComplete="tel" minLength={10} required />
        </Field>
        <Field label="Endereço">
          <input name="address" maxLength={120} required />
        </Field>
        <Field label="Horário">
          <select name="timezone">
            {TIMEZONES.map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Seu e-mail">
          <input name="email" type="email" autoComplete="email" required />
        </Field>
        <Field label="Senha (10 caracteres ou mais)">
          <input
            name="password"
            type="password"
            autoComplete="new-password"
            minLength={10}
            required
          />
        </Field>
        <ErrorBox message={error} />
        <Button type="submit" variant="primary" disabled={busy}>
          {busy ? "Criando…" : "Criar conta"}
        </Button>
      </form>
      <p>
        Já tem conta? <Link href="/entrar">Entrar</Link>
      </p>
    </main>
  );
}
