"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Button, Empty, ErrorBox, Field, Loading, useAction } from "@/components/ui";
import { api } from "@/lib/api";
import { dayOf, formatDay, formatTime, money, todayIn } from "@/lib/time";
import type { Booked, Deposit, PublicSalon } from "@/lib/types";
import { useData } from "@/lib/useData";

export default function BookingPage() {
  const { slug } = useParams<{ slug: string }>();
  const path = `/public/${encodeURIComponent(slug)}`;
  const { data, error, loading } = useData<PublicSalon>(path);
  return (
    <main className="page narrow">
      <ErrorBox message={error} />
      {loading && <Loading />}
      {data && <Booking salon={data} path={path} />}
    </main>
  );
}

function Pix({ deposit, path, timezone }: { deposit: Deposit; path: string; timezone: string }) {
  const { data, reload } = useData<{ status: string }>(`${path}/payments/${deposit.id}`);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const timer = setInterval(reload, 10_000);
    return () => clearInterval(timer);
  }, [reload]);

  if (data?.status === "paid") return <p className="success">✓ Sinal recebido.</p>;
  if (data?.status === "expired") {
    return <p className="error">O prazo do Pix acabou e o horário foi liberado.</p>;
  }
  return (
    <div className="stack">
      <p>
        Pague o sinal de <strong>{money(deposit.amount_cents)}</strong> até{" "}
        {formatTime(deposit.expires_at, timezone)} para garantir o horário.
      </p>
      <Field label="Pix copia e cola">
        <input readOnly value={deposit.qr_code} onFocus={(event) => event.target.select()} />
      </Field>
      <Button
        variant="primary"
        onClick={() => void navigator.clipboard.writeText(deposit.qr_code).then(() => setCopied(true))}
      >
        {copied ? "Copiado" : "Copiar código"}
      </Button>
    </div>
  );
}

function Booking({ salon, path }: { salon: PublicSalon; path: string }) {
  const [serviceId, setServiceId] = useState("");
  const [professionalId, setProfessionalId] = useState("");
  const [day, setDay] = useState("");
  const [start, setStart] = useState("");
  const [booked, setBooked] = useState<Booked>();
  const { busy, error, run } = useAction();
  const service = salon.services.find((item) => item.id === serviceId);
  const query = new URLSearchParams({ service_id: serviceId, day });
  if (professionalId) query.set("professional_id", professionalId);
  const slots = useData<string[]>(serviceId && day ? `${path}/slots?${query}` : null);
  const today = todayIn(salon.timezone);

  async function submit(form: FormData) {
    const body = {
      ...Object.fromEntries(form),
      service_id: serviceId,
      professional_id: professionalId || null,
      starts_at: start,
    };
    const ok = await run(async () =>
      setBooked(await api<Booked>(`${path}/appointments`, "POST", body)),
    );
    if (!ok) {
      setStart("");
      slots.reload();
    }
  }

  if (booked) {
    const date = formatDay(dayOf(booked.starts_at, salon.timezone));
    return (
      <div className="card stack" role="status">
        <h1>{booked.deposit ? "Horário reservado" : "✓ Horário marcado"}</h1>
        <p>
          {booked.service} com {booked.professional}
          <br />
          {date}, às {formatTime(booked.starts_at, salon.timezone)}
          <br />
          {salon.name}, {salon.address}
        </p>
        {booked.deposit && (
          <Pix deposit={booked.deposit} path={path} timezone={salon.timezone} />
        )}
        <p className="muted">Para mudar ou cancelar, fale com o salão: {salon.phone}</p>
      </div>
    );
  }

  return (
    <>
      <div>
        <h1>{salon.name}</h1>
        <p className="muted">{salon.address}</p>
      </div>
      {salon.services.length === 0 ? (
        <Empty title="Ainda não há serviços para agendar">Fale com o salão: {salon.phone}</Empty>
      ) : (
        <div className="stack">
          <Field label="Serviço">
            <select
              value={serviceId}
              onChange={(event) => {
                setServiceId(event.target.value);
                setProfessionalId("");
                setStart("");
              }}
            >
              <option value="">Escolha…</option>
              {salon.services.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name} · {item.duration_minutes} min · {money(item.price_cents)}
                </option>
              ))}
            </select>
          </Field>
          {service && (
            <>
              <Field label="Com quem">
                <select
                  value={professionalId}
                  onChange={(event) => {
                    setProfessionalId(event.target.value);
                    setStart("");
                  }}
                >
                  <option value="">Qualquer pessoa</option>
                  {service.professionals.map((person) => (
                    <option key={person.id} value={person.id}>
                      {person.name}
                    </option>
                  ))}
                </select>
              </Field>
              <Field label="Dia">
                <input
                  type="date"
                  value={day}
                  min={today}
                  onChange={(event) => {
                    setDay(event.target.value);
                    setStart("");
                  }}
                />
              </Field>
            </>
          )}
          <ErrorBox message={slots.error} />
          {service && day && slots.loading && <Loading />}
          {slots.data?.length === 0 && <p className="muted">Sem horário livre nesse dia.</p>}
          {slots.data && slots.data.length > 0 && (
            <div className="row" role="group" aria-label="Horários">
              {slots.data.map((time) => (
                <Button key={time} aria-pressed={time === start} onClick={() => setStart(time)}>
                  {formatTime(time, salon.timezone)}
                </Button>
              ))}
            </div>
          )}
        </div>
      )}
      <ErrorBox message={error} />
      {start && (
        <form
          className="stack card"
          onSubmit={(event) => {
            event.preventDefault();
            void submit(new FormData(event.currentTarget));
          }}
        >
          <Field label="Seu nome">
            <input name="name" autoComplete="name" maxLength={120} required />
          </Field>
          <Field label="Telefone com DDD">
            <input name="phone" inputMode="tel" autoComplete="tel" maxLength={25} required />
          </Field>
          <input name="website" className="trap" tabIndex={-1} autoComplete="off" aria-hidden="true" />
          <p className="muted">
            Seu nome e telefone são usados pelo salão para este agendamento e avisos sobre ele.
          </p>
          <Button type="submit" variant="primary" disabled={busy}>
            {busy ? "Marcando…" : "Marcar horário"}
          </Button>
        </form>
      )}
    </>
  );
}
