"use client";

import { useState } from "react";
import { Button, Dialog, Empty, ErrorBox, Field, Loading, useAction } from "@/components/ui";
import { api } from "@/lib/api";
import { money } from "@/lib/time";
import type { Service } from "@/lib/types";
import { useData } from "@/lib/useData";

const NEW: Service = { id: "", name: "", duration_minutes: 30, price_cents: 0, active: true };

export default function Services() {
  const { data, error, loading, reload } = useData<Service[]>("/services");
  const [editing, setEditing] = useState<Service>();

  return (
    <>
      <div className="row between">
        <h1>Serviços</h1>
        <Button variant="primary" onClick={() => setEditing(NEW)}>
          Novo serviço
        </Button>
      </div>
      <ErrorBox message={error} />
      {loading && <Loading />}
      {data?.length === 0 && (
        <Empty title="Nenhum serviço ainda">Cadastre o primeiro, como “Corte”.</Empty>
      )}
      <ul className="list">
        {data?.map((service) => (
          <li key={service.id}>
            <button className="card" onClick={() => setEditing(service)}>
              <strong>{service.name}</strong>
              <br />
              <span className="muted">
                {service.duration_minutes} min · {money(service.price_cents)}
                {!service.active && " · Desativado"}
              </span>
            </button>
          </li>
        ))}
      </ul>
      {editing && (
        <ServiceForm service={editing} onClose={() => setEditing(undefined)} onSaved={reload} />
      )}
    </>
  );
}

function ServiceForm({
  service,
  onClose,
  onSaved,
}: {
  service: Service;
  onClose: () => void;
  onSaved: () => void;
}) {
  const { busy, error, run } = useAction();

  async function save(form: FormData) {
    const body = {
      name: String(form.get("name")),
      duration_minutes: Number(form.get("duration")),
      price_cents: Math.round(Number(form.get("price")) * 100),
      active: form.get("active") === "on",
    };
    const ok = await run(() =>
      service.id ? api(`/services/${service.id}`, "PUT", body) : api("/services", "POST", body),
    );
    if (ok) {
      onSaved();
      onClose();
    }
  }

  return (
    <Dialog title={service.id ? "Editar serviço" : "Novo serviço"} onClose={onClose}>
      <form
        className="stack"
        onSubmit={(event) => {
          event.preventDefault();
          void save(new FormData(event.currentTarget));
        }}
      >
        <Field label="Nome">
          <input name="name" defaultValue={service.name} maxLength={120} required />
        </Field>
        <Field label="Duração em minutos">
          <input
            name="duration"
            type="number"
            min={5}
            max={720}
            step={5}
            defaultValue={service.duration_minutes}
            required
          />
        </Field>
        <Field label="Preço em reais">
          <input
            name="price"
            type="number"
            min={0}
            step="0.01"
            defaultValue={(service.price_cents / 100).toFixed(2)}
            required
          />
        </Field>
        <label className="check">
          <input name="active" type="checkbox" defaultChecked={service.active} />
          Disponível para agendar
        </label>
        <ErrorBox message={error} />
        <Button type="submit" variant="primary" disabled={busy}>
          {busy ? "Salvando…" : "Salvar"}
        </Button>
      </form>
    </Dialog>
  );
}
