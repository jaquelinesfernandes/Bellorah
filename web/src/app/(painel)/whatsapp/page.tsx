"use client";

import { Button, ErrorBox, Field, Loading, useAction } from "@/components/ui";
import { api } from "@/lib/api";
import { useData } from "@/lib/useData";

export default function WhatsApp() {
  const { data, error, reload } = useData<{ phone_number_id: string | null }>(
    "/whatsapp/connection",
  );
  const action = useAction();

  async function connect(form: HTMLFormElement) {
    const body = Object.fromEntries(new FormData(form));
    if (await action.run(() => api("/whatsapp/connection", "PUT", body))) {
      form.reset();
      reload();
    }
  }

  return (
    <>
      <h1>WhatsApp</h1>
      <ErrorBox message={error} />
      {!data && !error && <Loading />}
      {data && (
        <p className="card">
          {data.phone_number_id
            ? `✓ Número vinculado (identificador ${data.phone_number_id}).`
            : "✕ Nenhum número vinculado. Os clientes ainda não conseguem agendar pelo WhatsApp."}
        </p>
      )}
      <form
        method="post"
        className="stack card"
        onSubmit={(event) => {
          event.preventDefault();
          void connect(event.currentTarget);
        }}
      >
        <h2>Vincular número</h2>
        <p className="muted">
          Por enquanto a conexão é feita com os dados do aplicativo da Meta, com ajuda da nossa
          equipe.
        </p>
        <Field label="Identificador do número">
          <input name="phone_number_id" inputMode="numeric" pattern="\d{5,30}" required />
        </Field>
        <Field label="Token de acesso">
          <input name="access_token" type="password" autoComplete="off" minLength={10} required />
        </Field>
        <ErrorBox message={action.error} />
        <Button type="submit" variant="primary" disabled={action.busy}>
          {action.busy ? "Verificando…" : "Vincular"}
        </Button>
      </form>
    </>
  );
}
