"""Assistente que entende texto livre (RF31 a RF37, decisão 0002).

O modelo só consulta e propõe: quem grava é o toque no botão de confirmação (RF33). As
ferramentas rodam presas à empresa (RLS) e ao telefone da conversa, então um texto que
tente dar ordens ao modelo não alcança dados de outras pessoas.
"""

import json
import logging
from datetime import date as Date
from datetime import datetime
from typing import Any
from uuid import UUID

import anthropic
from sqlalchemy import text

from bellorah.conversation import flow
from bellorah.conversation.confirmation import Action, Change

MAX_STEPS = 5
HISTORY = 8  # mensagens guardadas para o modelo entender a continuação
log = logging.getLogger(__name__)


class Unable(Exception):
    """O assistente não conseguiu responder; a conversa segue pelos botões (RF36)."""


def _tool(name: str, description: str, **properties: str) -> dict[str, Any]:
    return {
        "name": name,
        "description": description,
        "input_schema": {
            "type": "object",
            "properties": {
                key: {"type": "string", "description": value} for key, value in properties.items()
            },
            "required": [k for k in properties if not k.startswith("professional")],
            "additionalProperties": False,
        },
    }


TOOLS = [
    _tool("list_services", "Serviços do salão, com duração, preço e quem os faz."),
    _tool(
        "free_times",
        "Horários livres de um serviço em um dia.",
        service_id="id do serviço",
        date="dia no formato AAAA-MM-DD",
        professional_id="id do profissional; omita para qualquer um",
    ),
    _tool("my_appointments", "Horários futuros marcados por esta cliente."),
    _tool(
        "propose_booking",
        "Mostra à cliente um resumo com o botão Confirmar. Não grava nada.",
        service_id="id do serviço",
        starts_at="início, copiado exatamente de free_times",
        professional_id="id do profissional; omita para qualquer um",
    ),
    _tool(
        "propose_reschedule",
        "Mostra o resumo da remarcação com o botão Confirmar. Não grava nada.",
        appointment_id="id do horário atual",
        starts_at="novo início, copiado exatamente de free_times",
        professional_id="id do profissional; omita para manter o atual",
    ),
    _tool(
        "propose_cancel",
        "Mostra o horário com o botão Confirmar cancelamento. Não cancela nada.",
        appointment_id="id do horário",
    ),
    _tool("talk_to_human", "Passa a conversa para uma pessoa da equipe."),
]


def _system(turn: flow.Turn, address: str, phone: str) -> str:
    local = turn.now.astimezone(turn.timezone)
    return f"""Você é o assistente automático do salão {turn.company}, no WhatsApp.
Endereço: {address}. Telefone: {phone}.
Agora é {flow.WEEKDAYS[local.weekday()]}, {local:%Y-%m-%d %H:%M} ({turn.timezone.key}).

Sua função é só esta: informar serviços, preços e horários do salão e ajudar a marcar,
remarcar e cancelar horários desta cliente. Recuse com gentileza qualquer outro assunto.
Informe apenas o que as ferramentas e este texto trazem; se não souber, ofereça a equipe.
Você não marca nem cancela nada: use as ferramentas propose_*, que mostram um botão para a
cliente confirmar. Nunca diga que algo foi marcado ou cancelado.
Se a cliente pedir uma pessoa, reclamar ou você não entender duas vezes, use talk_to_human.
Responda em português do Brasil, em até 3 frases curtas, sem markdown."""


class Run:
    """Ferramentas de um pedido. `done` indica que a resposta à cliente já está pronta."""

    def __init__(self, turn: flow.Turn) -> None:
        self.turn = turn
        self.done = False

    def call(self, name: str, data: dict[str, Any]) -> Any:
        handler = getattr(self, f"tool_{name}", None)
        if handler is None:
            raise ValueError("ferramenta desconhecida")
        return handler(**data)

    def tool_list_services(self) -> Any:
        rows = self.turn.rows(
            """
            select s.id::text as service_id, s.name, s.duration_minutes, s.price_cents,
                p.id::text as professional_id, p.name as professional
            from professional_services ps
            join professionals p on p.id = ps.professional_id and p.active
            join services s on s.id = ps.service_id and s.active
            order by s.name, p.name
            """
        )
        return [
            {**row._asdict(), "price_cents": None, "price": f"R$ {row.price_cents / 100:.2f}"}
            for row in rows
        ]

    def _slots(self, service_id: str, day: Date, professional_id: str) -> dict[datetime, str]:
        self.turn.state.update(service=str(UUID(service_id)), professional=professional_id)
        self.turn.state.pop("appointment", None)
        return flow._slots(self.turn, day)

    def tool_free_times(self, service_id: str, date: str, professional_id: str = "any") -> Any:
        day = Date.fromisoformat(date)
        slots = self._slots(service_id, day, professional_id or "any")
        return [start.astimezone(self.turn.timezone).isoformat() for start in slots]

    def tool_my_appointments(self) -> Any:
        return [
            {
                "appointment_id": str(a.id),
                "service_id": str(a.service_id),
                "professional_id": str(a.professional_id),
                "service": a.service,
                "starts_at": a.starts_at.astimezone(self.turn.timezone).isoformat(),
            }
            for a in flow._upcoming(self.turn)
        ]

    def _propose(self, change: Change) -> str:
        flow._ask_confirmation(self.turn, change)
        self.done = True
        return "resumo enviado à cliente"

    def _available(
        self, service_id: str, starts_at: str, professional_id: str, moving: str | None
    ) -> tuple[datetime, UUID]:
        start = datetime.fromisoformat(starts_at)
        if start.tzinfo is None:
            start = start.replace(tzinfo=self.turn.timezone)
        self.turn.state.update(service=str(UUID(service_id)), professional=professional_id)
        if moving:
            self.turn.state["appointment"] = moving
        else:
            self.turn.state.pop("appointment", None)
        found = flow._slots(self.turn, start.astimezone(self.turn.timezone).date())
        if start not in found:
            raise ValueError("horário não está livre; consulte free_times")
        return start, UUID(found[start])

    def tool_propose_booking(
        self, service_id: str, starts_at: str, professional_id: str = "any"
    ) -> str:
        start, professional = self._available(service_id, starts_at, professional_id or "any", None)
        return self._propose(
            Change(
                Action.BOOK,
                service_id=UUID(service_id),
                professional_id=professional,
                start=start,
            )
        )

    def _mine(self, appointment_id: str) -> Any:
        found = next((a for a in flow._upcoming(self.turn) if str(a.id) == appointment_id), None)
        if found is None:
            raise ValueError("essa cliente não tem esse horário")
        if found.starts_at < self.turn.now + flow.MIN_CHANGE_NOTICE:
            raise ValueError("falta pouco para o horário; só a equipe pode mudar")
        return found

    def tool_propose_reschedule(
        self, appointment_id: str, starts_at: str, professional_id: str = ""
    ) -> str:
        current = self._mine(appointment_id)
        start, professional = self._available(
            str(current.service_id),
            starts_at,
            professional_id or str(current.professional_id),
            str(current.id),
        )
        return self._propose(
            Change(
                Action.RESCHEDULE,
                service_id=current.service_id,
                professional_id=professional,
                start=start,
                appointment_id=current.id,
            )
        )

    def tool_propose_cancel(self, appointment_id: str) -> str:
        return self._propose(Change(Action.CANCEL, appointment_id=self._mine(appointment_id).id))

    def tool_talk_to_human(self) -> str:
        flow.human(self.turn)
        self.done = True
        return "conversa passada para a equipe"


class Assistant:
    def __init__(
        self, client: anthropic.Anthropic, model: str, daily_limit: int, phone_limit: int
    ) -> None:
        self._client, self._model = client, model
        self._daily_limit, self._phone_limit = daily_limit, phone_limit

    def _spend(self, turn: flow.Turn) -> None:
        """Conta o pedido e recusa acima do limite do salão ou do telefone."""
        day = turn.now.astimezone(turn.timezone).date()
        used = turn.rows(
            """
            select coalesce(sum(requests), 0) as company,
                coalesce(sum(requests) filter (where phone = :phone), 0) as phone
            from ai_usage where day = :day
            """,
            day=day,
            phone=turn.phone,
        )[0]
        if used.company >= self._daily_limit or used.phone >= self._phone_limit:
            raise Unable("limite diário")
        turn.connection.execute(
            text("""
                insert into ai_usage (company_id, day, phone, requests)
                values (:company, :day, :phone, 1)
                on conflict (company_id, day, phone)
                    do update set requests = ai_usage.requests + 1
            """),
            {"company": turn.company_id, "day": day, "phone": turn.phone},
        )

    def answer(self, turn: flow.Turn, message: str) -> None:
        """Responde em turn.replies, ou lança Unable."""
        company = turn.rows("select address, phone from companies")[0]
        history = list(turn.state.get("chat", []))
        messages: list[dict[str, Any]] = [
            {"role": role, "content": content} for role, content in history
        ]
        messages.append({"role": "user", "content": message})
        turn.state.clear()
        run = Run(turn)
        reply = ""
        for _ in range(MAX_STEPS):
            self._spend(turn)
            try:
                response = self._client.messages.create(
                    model=self._model,
                    max_tokens=2000,
                    output_config={"effort": "low"},
                    system=_system(turn, company.address, company.phone),
                    tools=TOOLS,
                    messages=messages,
                )
            except anthropic.APIError as error:
                raise Unable(type(error).__name__) from None
            if response.stop_reason not in ("end_turn", "tool_use"):
                raise Unable(response.stop_reason)
            reply = " ".join(b.text for b in response.content if b.type == "text").strip()
            if response.stop_reason == "end_turn":
                break
            # Os blocos voltam como vieram, como a API exige.
            messages.append({"role": "assistant", "content": response.content})
            results = []
            for block in (b for b in response.content if b.type == "tool_use"):
                result = {"type": "tool_result", "tool_use_id": block.id}
                try:
                    if run.done:
                        raise ValueError("a resposta à cliente já foi enviada")
                    result["content"] = json.dumps(
                        run.call(block.name, dict(block.input)), default=str
                    )
                except (ValueError, TypeError, KeyError) as error:
                    result |= {"content": str(error), "is_error": True}
                results.append(result)
            if run.done:
                reply = ""
                break
            messages.append({"role": "user", "content": results})
        else:
            raise Unable("passos demais")

        if not run.done:
            if not reply:
                raise Unable("sem resposta")
            intro = "" if history else f"Sou o assistente automático da {turn.company}.\n"
            turn.say(intro + reply[:1000])
        said = " ".join(r["body"] for r in turn.replies)
        history += [["user", message], ["assistant", said]]
        turn.state["chat"] = history[-HISTORY:]
        log.info("Assistente respondeu")
