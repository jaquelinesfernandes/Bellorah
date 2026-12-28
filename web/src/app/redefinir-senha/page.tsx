"use client";

import Link from "next/link";
import { useState } from "react";
import { Button, ErrorBox, Field, useAction } from "@/components/ui";
import { api } from "@/lib/api";

export default function Reset() {
  const { busy, error, run } = useAction();
  const [done, setDone] = useState(false);

  async function submit(form: FormData) {
    // O token vem no fragmento do endereço, que não é enviado ao servidor.
    const body = { token: window.location.hash.slice(1), password: form.get("password") };
    if (await run(() => api("/auth/reset", "POST", body))) setDone(true);
  }

  return (
    <main className="page narrow">
      <h1>Criar senha nova</h1>
      {done ? (
        <p className="success" role="status">
          Senha trocada.
        </p>
      ) : (
        <form
          method="post"
          className="stack"
          onSubmit={(event) => {
            event.preventDefault();
            void submit(new FormData(event.currentTarget));
          }}
        >
          <Field label="Senha nova (10 caracteres ou mais)">
            <input
              name="password"
              type="password"
              autoComplete="new-password"
              minLength={10}
              maxLength={128}
              required
            />
          </Field>
          <ErrorBox message={error} />
          <Button type="submit" variant="primary" disabled={busy}>
            {busy ? "Salvando…" : "Salvar"}
          </Button>
        </form>
      )}
      <p>
        <Link href="/entrar">Entrar</Link>
      </p>
    </main>
  );
}
