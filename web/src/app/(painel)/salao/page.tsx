"use client";

import { useState } from "react";
import { Button, ErrorBox, Field, Loading, useAction } from "@/components/ui";
import { api } from "@/lib/api";
import type { CompanyDetails } from "@/lib/types";
import { useData } from "@/lib/useData";
import { useReloadCompany } from "../layout";

export default function Salon() {
  const { data, error, reload } = useData<CompanyDetails>("/company");

  return (
    <>
      <h1>Dados do salão</h1>
      <ErrorBox message={error} />
      {!data && !error && <Loading />}
      {data && <Details company={data} onSaved={reload} />}
      <BookingLink />
      <Assistant />
      <Deposits />
      <Erasure />
    </>
  );
}

function Details({ company, onSaved }: { company: CompanyDetails; onSaved: () => void }) {
  const { busy, error, run } = useAction();
  const [saved, setSaved] = useState(false);
  const reloadCompany = useReloadCompany();
  const zones = Intl.supportedValuesOf("timeZone");

  async function submit(form: FormData) {
    setSaved(false);
    if (await run(() => api("/company", "PUT", Object.fromEntries(form)))) {
      setSaved(true);
      onSaved();
      reloadCompany();
    }
  }

  return (
    <form
      method="post"
      className="stack card"
      onSubmit={(event) => {
        event.preventDefault();
        void submit(new FormData(event.currentTarget));
      }}
    >
      <Field label="Nome do salão">
        <input name="name" defaultValue={company.name} maxLength={120} required />
      </Field>
      <Field label="Telefone (com DDI e DDD)">
        <input
          name="phone"
          defaultValue={company.phone}
          inputMode="tel"
          pattern="\+?\d{10,15}"
          required
        />
      </Field>
      <Field label="Endereço">
        <input name="address" defaultValue={company.address} maxLength={120} required />
      </Field>
      <Field label="Fuso horário">
        <select name="timezone" defaultValue={company.timezone}>
          {!zones.includes(company.timezone) && <option>{company.timezone}</option>}
          {zones.map((zone) => (
            <option key={zone}>{zone}</option>
          ))}
        </select>
      </Field>
      <ErrorBox message={error} />
      {saved && (
        <p className="success" role="status">
          ✓ Salvo.
        </p>
      )}
      <Button type="submit" variant="primary" disabled={busy}>
        {busy ? "Salvando…" : "Salvar"}
      </Button>
    </form>
  );
}

function BookingLink() {
  const { data, error, reload } = useData<{ slug: string | null }>("/booking-link");
  const action = useAction();

  async function save(slug: string | null) {
    if (await action.run(() => api("/booking-link", "PUT", { slug }))) reload();
  }

  return (
    <section className="stack card">
      <h2>Link de agendamento</h2>
      <p className="muted">Envie às clientes para marcarem sozinhas, sem login.</p>
      <ErrorBox message={error} />
      {data && (
        <form
          method="post"
          className="stack"
          onSubmit={(event) => {
            event.preventDefault();
            void save(String(new FormData(event.currentTarget).get("slug")));
          }}
        >
          <Field label="Endereço (ex.: studio-da-ana)">
            <input name="slug" defaultValue={data.slug ?? ""} minLength={3} maxLength={40} required />
          </Field>
          {data.slug && (
            <p>
              <a href={`/agendar/${data.slug}`} target="_blank">
                {window.location.origin}/agendar/{data.slug}
              </a>
            </p>
          )}
          <ErrorBox message={action.error} />
          <div className="row">
            <Button type="submit" variant="primary" disabled={action.busy}>
              Salvar link
            </Button>
            {data.slug && (
              <Button variant="danger" disabled={action.busy} onClick={() => void save(null)}>
                Desligar
              </Button>
            )}
          </div>
        </form>
      )}
    </section>
  );
}

function Assistant() {
  const path = "/assistant";
  const { data, error, reload } = useData<{ enabled: boolean; available: boolean }>(path);
  const action = useAction();

  async function save(enabled: boolean) {
    if (await action.run(() => api(path, "PUT", { enabled }))) reload();
  }

  return (
    <section className="stack card">
      <h2>Assistente de IA no WhatsApp</h2>
      <p className="muted">
        Entende mensagens de texto e áudio. Nada é marcado ou cancelado sem a cliente tocar em
        Confirmar.
      </p>
      <ErrorBox message={error ?? action.error} />
      {data && (
        <label className="check">
          <input
            type="checkbox"
            checked={data.enabled}
            disabled={action.busy}
            onChange={(event) => void save(event.target.checked)}
          />
          Ligar o assistente
        </label>
      )}
      {data && !data.available && (
        <p className="muted">Ainda não disponível neste servidor: falta a chave da IA.</p>
      )}
    </section>
  );
}

function Deposits() {
  const path = "/payments/settings";
  const { data, error, reload } = useData<{ connected: boolean; deposit_percent: number }>(path);
  const action = useAction();
  const [saved, setSaved] = useState(false);

  async function save(form: FormData) {
    setSaved(false);
    const body = {
      deposit_percent: Number(form.get("deposit_percent")),
      access_token: form.get("access_token"),
    };
    if (await action.run(() => api(path, "PUT", body))) {
      setSaved(true);
      reload();
    }
  }

  return (
    <section className="stack card">
      <h2>Sinal por Pix</h2>
      <p className="muted">
        A cliente paga parte do valor para garantir o horário. O dinheiro vai direto para a sua
        conta do Mercado Pago. Sem pagamento em 35 minutos, o horário é liberado. Devoluções são
        feitas por você, no Mercado Pago.
      </p>
      <ErrorBox message={error} />
      {data && (
        <form
          method="post"
          className="stack"
          onSubmit={(event) => {
            event.preventDefault();
            void save(new FormData(event.currentTarget));
          }}
        >
          <Field label="Sinal em % do serviço (0 desliga)">
            <input
              name="deposit_percent"
              type="number"
              min={0}
              max={100}
              defaultValue={data.deposit_percent}
              required
            />
          </Field>
          <Field label={data.connected ? "Token (em branco mantém o atual)" : "Token de acesso"}>
            <input name="access_token" type="password" autoComplete="off" />
          </Field>
          <ErrorBox message={action.error} />
          {saved && (
            <p className="success" role="status">
              ✓ Salvo.
            </p>
          )}
          <Button type="submit" variant="primary" disabled={action.busy}>
            Salvar sinal
          </Button>
        </form>
      )}
    </section>
  );
}

function Erasure() {
  const action = useAction();
  const [phone, setPhone] = useState("");
  const [asking, setAsking] = useState(false);
  const [result, setResult] = useState<string>();

  async function erase() {
    const ok = await action.run(async () => {
      const done = await api<{ found: boolean; cancelled: number }>("/customers/erase", "POST", {
        phone,
      });
      setResult(
        done.found
          ? `✓ Dados excluídos. Horários cancelados: ${done.cancelled}.`
          : "Não há dados com esse telefone.",
      );
    });
    setAsking(false);
    if (ok) setPhone("");
  }

  return (
    <section className="stack card">
      <h2>Excluir dados de uma cliente</h2>
      <p className="muted">
        Use quando ela pedir. O nome, o telefone e as mensagens são apagados e os horários futuros,
        cancelados sem aviso. Os atendimentos passados continuam no faturamento, sem identificação.
      </p>
      <form
        className="stack"
        method="post"
        onSubmit={(event) => {
          event.preventDefault();
          setResult(undefined);
          setAsking(true);
        }}
      >
        <Field label="Telefone da cliente, com DDD">
          <input
            value={phone}
            inputMode="tel"
            minLength={10}
            maxLength={25}
            required
            onChange={(event) => {
              setPhone(event.target.value);
              setAsking(false);
            }}
          />
        </Field>
        {!asking && (
          <Button type="submit" variant="danger">
            Excluir dados
          </Button>
        )}
      </form>
      {asking && (
        <div className="row">
          <Button variant="danger" disabled={action.busy} onClick={() => void erase()}>
            Sim, excluir sem volta
          </Button>
          <Button onClick={() => setAsking(false)}>Voltar</Button>
        </div>
      )}
      <ErrorBox message={action.error} />
      {result && <p role="status">{result}</p>}
    </section>
  );
}
