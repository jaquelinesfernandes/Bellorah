"use client";

import { useState } from "react";
import { ErrorBox, Field, Loading } from "@/components/ui";
import { money, todayIn } from "@/lib/time";
import type { Summary } from "@/lib/types";
import { useData } from "@/lib/useData";
import { useCompany } from "../layout";

export default function MonthSummary() {
  const company = useCompany();
  const [month, setMonth] = useState(() => todayIn(company.timezone).slice(0, 7));
  const { data, error, loading } = useData<Summary>(month ? `/reports/month?month=${month}` : null);
  const attended = data ? data.done + data.no_show : 0;

  return (
    <>
      <h1>Resumo do mês</h1>
      <Field label="Mês">
        <input type="month" value={month} onChange={(event) => setMonth(event.target.value)} />
      </Field>
      <ErrorBox message={error} />
      {month && loading && <Loading />}
      {data && (
        <ul className="list">
          <Item
            title="Faturamento realizado"
            value={money(data.done_cents)}
            note={`${data.done} atendimentos realizados`}
          />
          <Item
            title="Ainda previsto"
            value={money(data.booked_cents)}
            note={`${data.booked} horários marcados`}
          />
          <Item
            title="Faltas"
            value={String(data.no_show)}
            note={
              attended
                ? `${percent(data.no_show / attended)} dos atendimentos encerrados`
                : "Nenhum atendimento encerrado"
            }
          />
          <Item
            title="Ocupação da agenda"
            value={data.occupancy === null ? "—" : percent(data.occupancy)}
            note="Tempo marcado sobre a jornada da equipe"
          />
          <Item
            title="Recuperado pela fila"
            value={money(data.recovered_cents)}
            note={`${data.filled} vagas preenchidas`}
          />
          <Item title="Cancelamentos" value={String(data.cancelled)} />
        </ul>
      )}
    </>
  );
}

const percent = (value: number) =>
  value.toLocaleString("pt-BR", { style: "percent", maximumFractionDigits: 0 });

function Item({ title, value, note }: { title: string; value: string; note?: string }) {
  return (
    <li className="card">
      <span className="muted">{title}</span>
      <br />
      <strong>{value}</strong>
      {note && (
        <>
          <br />
          <span className="muted">{note}</span>
        </>
      )}
    </li>
  );
}
