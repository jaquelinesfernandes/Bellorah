"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button, ErrorBox, Field, useAction } from "@/components/ui";
import { api } from "@/lib/api";

export default function Login() {
  const router = useRouter();
  const { busy, error, run } = useAction();

  async function submit(form: FormData) {
    const data = Object.fromEntries(form);
    if (await run(() => api("/auth/login", "POST", data))) router.replace("/");
  }

  return (
    <main className="page narrow">
      <h1>Entrar no Bellorah</h1>
      <form
        method="post"
        className="stack"
        onSubmit={(event) => {
          event.preventDefault();
          void submit(new FormData(event.currentTarget));
        }}
      >
        <Field label="E-mail">
          <input name="email" type="email" autoComplete="email" required />
        </Field>
        <Field label="Senha">
          <input name="password" type="password" autoComplete="current-password" required />
        </Field>
        <ErrorBox message={error} />
        <Button type="submit" variant="primary" disabled={busy}>
          {busy ? "Entrando…" : "Entrar"}
        </Button>
      </form>
      <p>
        <Link href="/esqueci-senha">Esqueci minha senha</Link>
      </p>
      <p>
        Ainda não tem conta? <Link href="/cadastrar">Cadastre seu salão</Link>
      </p>
    </main>
  );
}
