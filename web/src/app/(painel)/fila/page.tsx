"use client";

import { useState } from "react";
import { Empty, ErrorBox, Loading } from "@/components/ui";
import { addDays, formatDay, money, todayIn, toInstant } from "@/lib/time";
import type { Recovered, Service, Waiting } from "@/lib/types";
import { useData } from "@/lib/useData";
import { useCompany } from "../layout";

export default function Waitlist() {
  const { timezone } = useCompany();
  // Do começo deste mês até 60 dias à frente, que é o limite de agendamento.
  const [period] = useState(() => {
    const today = todayIn(timezone);
    return new URLSearchParams({
      start: toInstant(`${today.slice(0, 7)}-01`, "00:00", timezone),
      end: toInstant(addDays(today, 61), "00:00", timezone),
    }).toString();
  });
  const report = useData<Recovered>(`/waitlist/report?${period}`);
  const waiting = useData<Waiting[]>("/waitlist");
  const services = useData<Service[]>("/services");

  return (
    <>
      <h1>Fila de vagas</h1>
      <ErrorBox message={report.error ?? waiting.error} />
      {report.data && (
        <section className="card">
          <p className="muted">Recuperado com a fila, de 1º deste mês em diante</p>
          <h2>{money(report.data.recovered_cents)}</h2>
          <p className="muted">
            {report.data.filled === 1
              ? "1 vaga preenchida"
              : `${report.data.filled} vagas preenchidas`}
          </p>
        </section>
      )}
      <h2>Esperando</h2>
      {waiting.loading && <Loading />}
      {waiting.data?.length === 0 && (
        <Empty title="Ninguém na fila">
          Quando um cliente não acha horário no WhatsApp, ele pode entrar aqui.
        </Empty>
      )}
      <ul className="list">
        {waiting.data?.map((w, index) => (
          <li key={index} className="card">
            <strong>{w.customer_name}</strong>
            <br />
            <span className="muted">
              {services.data?.find((s) => s.id === w.service_id)?.name} · de{" "}
              {formatDay(w.date_from)} a {formatDay(w.date_to)} · {w.customer_phone}
            </span>
          </li>
        ))}
      </ul>
    </>
  );
}
