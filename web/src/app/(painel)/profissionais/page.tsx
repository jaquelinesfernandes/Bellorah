"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button, Empty, ErrorBox, Field, Loading, useAction } from "@/components/ui";
import { api } from "@/lib/api";
import type { Professional } from "@/lib/types";
import { useData } from "@/lib/useData";

export default function Team() {
  const router = useRouter();
  const { data, error, loading } = useData<Professional[]>("/professionals");
  const action = useAction();

  async function add(name: string) {
    await action.run(async () => {
      const created = await api<Professional>("/professionals", "POST", { name });
      router.push(`/profissionais/${created.id}`);
    });
  }

  return (
    <>
      <h1>Equipe</h1>
      <form
        className="stack card"
        onSubmit={(event) => {
          event.preventDefault();
          void add(String(new FormData(event.currentTarget).get("name")));
        }}
      >
        <Field label="Nome de quem atende">
          <input name="name" maxLength={120} required />
        </Field>
        <ErrorBox message={action.error} />
        <Button type="submit" variant="primary" disabled={action.busy}>
          Adicionar
        </Button>
      </form>
      <ErrorBox message={error} />
      {loading && <Loading />}
      {data?.length === 0 && (
        <Empty title="Ninguém na equipe ainda">Se você atende sozinho, adicione seu nome.</Empty>
      )}
      <ul className="list">
        {data?.map((p) => (
          <li key={p.id} className="card">
            <div className="row between">
              <strong>{p.name}</strong>
              <Link href={`/profissionais/${p.id}`}>Serviços e horários</Link>
            </div>
            {(!p.active || p.service_ids.length === 0) && (
              <p className="muted">{p.active ? "Falta escolher os serviços" : "Desativado"}</p>
            )}
          </li>
        ))}
      </ul>
    </>
  );
}
