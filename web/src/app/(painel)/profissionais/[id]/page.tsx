"use client";

import { useParams } from "next/navigation";
import { useState } from "react";
import { Button, ErrorBox, Field, Loading, useAction } from "@/components/ui";
import { api } from "@/lib/api";
import { dayOf, formatDay, formatTime, toInstant } from "@/lib/time";
import type { Professional, Service, Shift, TimeOff } from "@/lib/types";
import { useData } from "@/lib/useData";
import { useCompany } from "../../layout";

const WEEKDAYS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"];
// Sugestão para quem ainda não tem jornada: segunda a sábado, com almoço.
const DEFAULT_SHIFTS: Shift[] = [0, 1, 2, 3, 4, 5].flatMap((weekday) => [
  { weekday, start_time: "09:00", end_time: "12:00" },
  { weekday, start_time: "13:00", end_time: "18:00" },
]);

export default function ProfessionalPage() {
  const { id } = useParams<{ id: string }>();
  const professionals = useData<Professional[]>("/professionals");
  const services = useData<Service[]>("/services");
  const hours = useData<Shift[]>(`/professionals/${id}/working-hours`);
  const professional = professionals.data?.find((p) => p.id === id);
  const error = professionals.error ?? services.error ?? hours.error;

  if (error) return <ErrorBox message={error} />;
  if (!professional || !services.data || !hours.data) return <Loading />;
  return (
    <>
      <h1>{professional.name}</h1>
      <Services professional={professional} services={services.data} />
      <Hours id={id} saved={hours.data} />
      <Blocks id={id} />
      <Access id={id} />
    </>
  );
}

function Services({
  professional,
  services,
}: {
  professional: Professional;
  services: Service[];
}) {
  const [chosen, setChosen] = useState(professional.service_ids);
  const [done, setDone] = useState(false);
  const { busy, error, run } = useAction();

  async function save() {
    setDone(
      await run(() => api(`/professionals/${professional.id}/services`, "PUT", chosen)),
    );
  }

  return (
    <section className="card stack">
      <h2>Serviços que executa</h2>
      {services.length === 0 && <p className="muted">Cadastre serviços primeiro.</p>}
      {services.map((s) => (
        <label key={s.id} className="check">
          <input
            type="checkbox"
            checked={chosen.includes(s.id)}
            onChange={(e) => {
              setDone(false);
              setChosen(e.target.checked ? [...chosen, s.id] : chosen.filter((c) => c !== s.id));
            }}
          />
          {s.name}
        </label>
      ))}
      <ErrorBox message={error} />
      {done && <p className="success">Serviços salvos.</p>}
      <Button variant="primary" onClick={save} disabled={busy}>
        Salvar serviços
      </Button>
    </section>
  );
}

type Week = [string, string, string, string][];

function toWeek(shifts: Shift[]): Week {
  return WEEKDAYS.map((_, weekday) => {
    const [a, b] = shifts.filter((s) => s.weekday === weekday);
    return [a, b].flatMap((s) =>
      s ? [s.start_time.slice(0, 5), s.end_time.slice(0, 5)] : ["", ""],
    ) as Week[number];
  });
}

function Hours({ id, saved }: { id: string; saved: Shift[] }) {
  const [week, setWeek] = useState(() => toWeek(saved.length ? saved : DEFAULT_SHIFTS));
  const [done, setDone] = useState(false);
  const { busy, error, run } = useAction();

  function change(day: number, index: number, value: string) {
    setDone(false);
    setWeek(week.map((row, d) => (d === day ? (row.with(index, value) as Week[number]) : row)));
  }

  async function save() {
    const shifts = week.flatMap((row, weekday) =>
      [0, 2]
        .filter((i) => row[i] && row[i + 1])
        .map((i) => ({ weekday, start_time: row[i], end_time: row[i + 1] })),
    );
    setDone(await run(() => api(`/professionals/${id}/working-hours`, "PUT", shifts)));
  }

  return (
    <section className="card stack">
      <h2>Horários de trabalho</h2>
      {saved.length === 0 && !done && (
        <p className="muted">Sugestão preenchida. Ajuste e salve. Deixe em branco a folga.</p>
      )}
      {week.map((row, day) => (
        <fieldset key={day} className="stack">
          <legend>{WEEKDAYS[day]}</legend>
          {[0, 2].map((start) => (
            <div key={start} className="shift">
              <span className="muted">{start === 0 ? "1º turno" : "2º turno"}</span>
              <input
                type="time"
                aria-label={`${WEEKDAYS[day]}, início do ${start / 2 + 1}º turno`}
                value={row[start]}
                onChange={(e) => change(day, start, e.target.value)}
              />
              <input
                type="time"
                aria-label={`${WEEKDAYS[day]}, fim do ${start / 2 + 1}º turno`}
                value={row[start + 1]}
                onChange={(e) => change(day, start + 1, e.target.value)}
              />
            </div>
          ))}
        </fieldset>
      ))}
      <ErrorBox message={error} />
      {done && <p className="success">Horários salvos.</p>}
      <Button variant="primary" onClick={save} disabled={busy}>
        Salvar horários
      </Button>
    </section>
  );
}

function Blocks({ id }: { id: string }) {
  const { timezone } = useCompany();
  const { data, error, reload } = useData<TimeOff[]>(`/professionals/${id}/time-off`);
  const action = useAction();
  const label = (instant: string) =>
    `${formatDay(dayOf(instant, timezone))} ${formatTime(instant, timezone)}`;

  async function add(form: HTMLFormElement) {
    const value = (name: string) => String(new FormData(form).get(name)).split("T");
    const [fromDay, fromTime] = value("from");
    const [toDay, toTime] = value("to");
    const ok = await action.run(() =>
      api(`/professionals/${id}/time-off`, "POST", {
        starts_at: toInstant(fromDay, fromTime, timezone),
        ends_at: toInstant(toDay, toTime, timezone),
      }),
    );
    if (ok) {
      form.reset();
      reload();
    }
  }

  return (
    <section className="card stack">
      <h2>Folgas e bloqueios</h2>
      <ul className="list">
        {data?.map((block) => (
          <li key={block.id} className="row between">
            <span>
              {label(block.starts_at)} até {label(block.ends_at)}
            </span>
            <Button
              variant="danger"
              onClick={async () => {
                if (!window.confirm("Remover este bloqueio?")) return;
                if (await action.run(() => api(`/time-off/${block.id}`, "DELETE"))) reload();
              }}
            >
              Remover
            </Button>
          </li>
        ))}
      </ul>
      <form
        className="stack"
        onSubmit={(event) => {
          event.preventDefault();
          void add(event.currentTarget);
        }}
      >
        <Field label="Início">
          <input name="from" type="datetime-local" required />
        </Field>
        <Field label="Fim">
          <input name="to" type="datetime-local" required />
        </Field>
        <ErrorBox message={action.error ?? error} />
        <Button type="submit" disabled={action.busy}>
          Bloquear período
        </Button>
      </form>
    </section>
  );
}

function Access({ id }: { id: string }) {
  const path = `/professionals/${id}/access`;
  const { data, error, reload } = useData<{ email: string | null }>(path);
  const action = useAction();
  const [sent, setSent] = useState(false);

  async function invite(email: string) {
    setSent(false);
    const ok = await action.run(() => api(path, "POST", { email }));
    setSent(ok);
    reload();
  }

  async function remove() {
    if (!window.confirm("Remover o acesso desta pessoa?")) return;
    setSent(false);
    if (await action.run(() => api(path, "DELETE"))) reload();
  }

  return (
    <section className="card stack">
      <h2>Acesso ao painel</h2>
      <p className="muted">
        Com o próprio login, a pessoa vê só a agenda dela, sem o telefone das clientes, e marca
        quem foi atendida ou faltou.
      </p>
      {data?.email ? (
        <>
          <p>{data.email}</p>
          <div className="row">
            <Button onClick={() => invite(data.email!)} disabled={action.busy}>
              Reenviar convite
            </Button>
            <Button variant="danger" onClick={remove} disabled={action.busy}>
              Remover acesso
            </Button>
          </div>
        </>
      ) : (
        <form
          className="stack"
          onSubmit={(event) => {
            event.preventDefault();
            void invite(String(new FormData(event.currentTarget).get("email")));
          }}
        >
          <Field label="E-mail da pessoa">
            <input name="email" type="email" required />
          </Field>
          <Button type="submit" disabled={action.busy || !data}>
            Enviar convite
          </Button>
        </form>
      )}
      <ErrorBox message={action.error ?? error} />
      {sent && (
        <p className="success" role="status">
          Convite enviado.
        </p>
      )}
    </section>
  );
}
