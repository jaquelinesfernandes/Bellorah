"use client";

import Link from "next/link";
import { useState } from "react";
import { Button, Dialog, Empty, ErrorBox, Field, Loading, Status, useAction } from "@/components/ui";
import { api } from "@/lib/api";
import { addDays, dayOf, formatDay, formatTime, money, todayIn, toInstant } from "@/lib/time";
import type { Appointment, Professional, Service } from "@/lib/types";
import { useData } from "@/lib/useData";
import { useCompany, useIsOwner } from "./layout";

export default function Agenda() {
  const { timezone } = useCompany();
  const owner = useIsOwner();
  const [day, setDay] = useState(() => todayIn(timezone));
  const [days, setDays] = useState(1);
  const [professional, setProfessional] = useState("");
  const [selected, setSelected] = useState<Appointment>();
  const [creating, setCreating] = useState(false);

  const period = new URLSearchParams({
    start: toInstant(day, "00:00", timezone),
    end: toInstant(addDays(day, days), "00:00", timezone),
  });
  if (professional) period.set("professional_id", professional);
  const appointments = useData<Appointment[]>(`/appointments?${period}`);
  const services = useData<Service[]>("/services");
  const professionals = useData<Professional[]>("/professionals");

  const serviceName = (id: string) => services.data?.find((s) => s.id === id)?.name ?? "";
  const professionalName = (id: string) =>
    professionals.data?.find((p) => p.id === id)?.name ?? "";
  const ready = services.data && professionals.data;
  const configured = professionals.data?.some((p) => p.active && p.service_ids.length > 0);

  return (
    <>
      <div className="row between">
        <h1>{owner ? "Agenda" : "Minha agenda"}</h1>
        {owner && (
          <Button variant="primary" onClick={() => setCreating(true)} disabled={!configured}>
            Novo horário
          </Button>
        )}
      </div>

      <div className="row">
        <Button onClick={() => setDay(addDays(day, -days))} aria-label="Anterior">
          ‹
        </Button>
        <Button onClick={() => setDay(todayIn(timezone))}>Hoje</Button>
        <Button onClick={() => setDay(addDays(day, days))} aria-label="Próximo">
          ›
        </Button>
        <Button aria-pressed={days === 1} onClick={() => setDays(1)}>
          Dia
        </Button>
        <Button aria-pressed={days === 7} onClick={() => setDays(7)}>
          Semana
        </Button>
      </div>
      {owner && (
        <Field label="Profissional">
          <select value={professional} onChange={(e) => setProfessional(e.target.value)}>
            <option value="">Todos</option>
            {professionals.data?.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </Field>
      )}

      <ErrorBox message={appointments.error ?? services.error ?? professionals.error} />
      {owner && ready && !configured && (
        <Empty title="Falta pouco para começar a agendar">
          <span>
            1. Cadastre seus <Link href="/servicos">serviços</Link>.
          </span>
          <span>
            2. Cadastre a <Link href="/profissionais">equipe</Link>, com serviços e horários.
          </span>
        </Empty>
      )}
      {appointments.loading && <Loading />}

      {appointments.data &&
        Array.from({ length: days }, (_, i) => addDays(day, i)).map((date) => {
          const items = appointments.data!.filter((a) => dayOf(a.starts_at, timezone) === date);
          return (
            <section key={date} className="stack">
              <h2>{formatDay(date)}</h2>
              {items.length === 0 && <p className="muted">Nenhum horário marcado.</p>}
              <ul className="list">
                {items.map((a) => (
                  <li key={a.id}>
                    <button className="card" onClick={() => setSelected(a)}>
                      <span className="row between">
                        <strong>
                          {formatTime(a.starts_at, timezone)} · {a.customer_name}
                        </strong>
                        <Status value={a.status} />
                      </span>
                      <span className="muted">
                        {serviceName(a.service_id)} com {professionalName(a.professional_id)}
                        {a.confirmed && a.status === "booked" && " · Presença confirmada"}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          );
        })}

      {creating && ready && (
        <NewAppointment
          day={day}
          services={services.data!}
          professionals={professionals.data!}
          onClose={() => setCreating(false)}
          onSaved={(startsAt) => {
            // Mostra o dia do novo horário, mesmo que seja outro.
            setDay(dayOf(startsAt, timezone));
            appointments.reload();
          }}
        />
      )}
      {selected && (
        <AppointmentDialog
          appointment={selected}
          title={`${serviceName(selected.service_id)} com ${professionalName(selected.professional_id)}`}
          onClose={() => setSelected(undefined)}
          onSaved={appointments.reload}
        />
      )}
    </>
  );
}

function SlotPicker({
  professionalId,
  serviceId,
  initialDay,
  value,
  onChange,
}: {
  professionalId: string;
  serviceId: string;
  initialDay: string;
  value: string;
  onChange: (slot: string) => void;
}) {
  const { timezone } = useCompany();
  const [day, setDay] = useState(initialDay);
  const slots = useData<string[]>(
    professionalId && serviceId && day
      ? `/availability?professional_id=${professionalId}&service_id=${serviceId}&day=${day}`
      : null,
  );
  return (
    <>
      <Field label="Dia">
        <input
          type="date"
          value={day}
          onChange={(e) => {
            setDay(e.target.value);
            onChange("");
          }}
        />
      </Field>
      <ErrorBox message={slots.error} />
      <div className="field">
        <span>Horário</span>
        {slots.loading && professionalId && day && <Loading />}
        {slots.data?.length === 0 && (
          <p className="muted">
            Sem horário livre neste dia: a pessoa não atende ou a agenda está cheia. Escolha outro
            dia.
          </p>
        )}
        {!professionalId && (
          <p className="muted">Escolha o serviço e com quem para ver os horários.</p>
        )}
        <div className="row" role="group" aria-label="Horários livres">
          {slots.data?.map((slot) => (
            <Button key={slot} aria-pressed={value === slot} onClick={() => onChange(slot)}>
              {formatTime(slot, timezone)}
            </Button>
          ))}
        </div>
      </div>
    </>
  );
}

function NewAppointment({
  day,
  services,
  professionals,
  onClose,
  onSaved,
}: {
  day: string;
  services: Service[];
  professionals: Professional[];
  onClose: () => void;
  onSaved: (startsAt: string) => void;
}) {
  const [serviceId, setServiceId] = useState("");
  const [professionalId, setProfessionalId] = useState("");
  const [slot, setSlot] = useState("");
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const { busy, error, run } = useAction();

  async function save() {
    const digits = phone.replace(/\D/g, "");
    // Sem código do país (até 11 dígitos), assume Brasil.
    const full = `+${digits.length <= 11 ? "55" : ""}${digits}`;
    const ok = await run(() =>
      api("/appointments", "POST", {
        service_id: serviceId,
        professional_id: professionalId,
        starts_at: slot,
        customer_name: name,
        customer_phone: full,
      }),
    );
    if (ok) {
      onSaved(slot);
      onClose();
    }
  }

  const able = professionals.filter((p) => p.active && p.service_ids.includes(serviceId));
  return (
    <Dialog title="Novo horário" onClose={onClose}>
      <form
        className="stack"
        onSubmit={(event) => {
          event.preventDefault();
          void save();
        }}
      >
        <Field label="Serviço">
          <select
            required
            value={serviceId}
            onChange={(e) => {
              setServiceId(e.target.value);
              // Com uma só pessoa para o serviço, ela já vem escolhida.
              const only = professionals.filter(
                (p) => p.active && p.service_ids.includes(e.target.value),
              );
              setProfessionalId(only.length === 1 ? only[0].id : "");
              setSlot("");
            }}
          >
            <option value="">Escolha</option>
            {services
              .filter((s) => s.active)
              .map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} ({money(s.price_cents)})
                </option>
              ))}
          </select>
        </Field>
        <Field label="Com quem">
          <select
            required
            value={professionalId}
            onChange={(e) => {
              setProfessionalId(e.target.value);
              setSlot("");
            }}
          >
            <option value="">Escolha</option>
            {able.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </Field>
        <SlotPicker
          professionalId={professionalId}
          serviceId={serviceId}
          initialDay={day}
          value={slot}
          onChange={setSlot}
        />
        <Field label="Nome do cliente">
          <input required value={name} onChange={(e) => setName(e.target.value)} />
        </Field>
        <Field label="WhatsApp com DDD">
          <input
            required
            type="tel"
            minLength={10}
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
          />
        </Field>
        <ErrorBox message={error} />
        <Button type="submit" variant="primary" disabled={busy || !slot}>
          {busy ? "Salvando…" : "Agendar"}
        </Button>
      </form>
    </Dialog>
  );
}

function AppointmentDialog({
  appointment,
  title,
  onClose,
  onSaved,
}: {
  appointment: Appointment;
  title: string;
  onClose: () => void;
  onSaved: () => void;
}) {
  const { timezone } = useCompany();
  const owner = useIsOwner();
  const [mode, setMode] = useState<"view" | "move" | "cancel">("view");
  const [slot, setSlot] = useState("");
  const { busy, error, run } = useAction();
  const day = dayOf(appointment.starts_at, timezone);
  const started = new Date(appointment.starts_at) <= new Date();

  async function act(path: string, body?: unknown) {
    if (await run(() => api(`/appointments/${appointment.id}/${path}`, "POST", body))) {
      onSaved();
      onClose();
    }
  }

  return (
    <Dialog title={appointment.customer_name} onClose={onClose}>
      <div className="stack">
        <p>
          {title}
          <br />
          {formatDay(day)} às {formatTime(appointment.starts_at, timezone)} ·{" "}
          {money(appointment.price_cents)}
          {appointment.deposit === "pending" && " · Sinal aguardando pagamento"}
          {appointment.deposit === "paid" && " · Sinal pago"}
          {appointment.deposit === "expired" && " · Sinal não pago"}
          <br />
          {!appointment.customer_phone.startsWith("removido-") && appointment.customer_phone}
          {appointment.confirmed && " · Presença confirmada"}
        </p>
        <Status value={appointment.status} />
        <ErrorBox message={error} />

        {appointment.status === "booked" && mode === "view" && (
          <div className="row">
            {owner && <Button onClick={() => setMode("move")}>Remarcar</Button>}
            {started && (
              <>
                <Button onClick={() => act("status", { status: "done" })} disabled={busy}>
                  Realizado
                </Button>
                <Button onClick={() => act("status", { status: "no_show" })} disabled={busy}>
                  Faltou
                </Button>
              </>
            )}
            {owner && (
              <Button variant="danger" onClick={() => setMode("cancel")}>
                Cancelar horário
              </Button>
            )}
          </div>
        )}
        {mode === "move" && (
          <>
            <SlotPicker
              professionalId={appointment.professional_id}
              serviceId={appointment.service_id}
              initialDay={day}
              value={slot}
              onChange={setSlot}
            />
            <Button
              variant="primary"
              disabled={!slot || busy}
              onClick={() =>
                act("reschedule", {
                  professional_id: appointment.professional_id,
                  starts_at: slot,
                })
              }
            >
              Confirmar novo horário
            </Button>
          </>
        )}
        {mode === "cancel" && (
          <div className="stack">
            <strong>Cancelar este horário? O cliente será avisado.</strong>
            <div className="row">
              <Button variant="danger" onClick={() => act("cancel")} disabled={busy}>
                Sim, cancelar
              </Button>
              <Button onClick={() => setMode("view")}>Voltar</Button>
            </div>
          </div>
        )}
      </div>
    </Dialog>
  );
}
