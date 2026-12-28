"use client";

import Link from "next/link";
import { useState } from "react";
import { Button, ErrorBox, Field, useAction } from "@/components/ui";
import { api } from "@/lib/api";

export default function Forgot() {
  const { busy, error, run } = useAction();
  const [sent, setSent] = useState(false);

  async function submit(form: FormData) {
    if (await run(() => api("/auth/forgot", "POST", Object.fromEntries(form)))) setSent(true);
  }

  return (
    <main className="page narrow">
      <h1>Recuperar a senha</h1>
      {sent ? (
        <p className="success" role="status">
          Se houver uma conta com esse e-mail, o link chega em instantes. Confira também o spam.
        </p>
      ) : (
        <form
          className="stack"
          onSubmit={(event) => {
            event.preventDefault();
            void submit(new FormData(event.currentTarget));
          }}
        >
          <Field label="E-mail">
            <input name="email" type="email" autoComplete="email" required />
          </Field>
          <ErrorBox message={error} />
          <Button type="submit" variant="primary" disabled={busy}>
            {busy ? "Enviando…" : "Enviar o link"}
          </Button>
        </form>
      )}
      <p>
        <Link href="/entrar">Voltar para a entrada</Link>
      </p>
    </main>
  );
}
