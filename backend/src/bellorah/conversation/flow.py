"""Conversa por botões e listas (RF14 a RF19, RF26). Sem IA.

Todo identificador recebido vem do cliente e é tratado como não confiável: as consultas
são limitadas à empresa (RLS) e, para agendamentos, ao telefone da conversa.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import Connection, text

from bellorah.conversation import confirmation, waitlist
from bellorah.conversation.confirmation import Action, Change, ProposalUnavailable
from bellorah.payments.mercadopago import PaymentError
from bellorah.payments.service import Payments, reais
from bellorah.scheduling import service as agenda
from bellorah.scheduling.schemas import Book, Reschedule

MIN_NOTICE = timedelta(hours=1)  # regra 1 do PRD
MIN_CHANGE_NOTICE = timedelta(hours=2)  # regra 2
HORIZON = timedelta(days=60)  # regra 3
PAGE = 9  # a lista da Meta tem 10 linhas; a última é "Ver mais"
DAY_PAGE = 8  # na lista de dias sobram linhas para "Ver mais" e para a fila
WEEKDAYS = ("seg", "ter", "qua", "qui", "sex", "sáb", "dom")

Message = dict[str, Any]


@dataclass
class Turn:
    connection: Connection
    company_id: UUID
    phone: str
    now: datetime
    state: dict[str, Any]
    timezone: ZoneInfo
    company: str
    replies: list[Message] = field(default_factory=list)
    pause: bool = False
    payments: Payments | None = None

    def say(self, body: str) -> None:
        self.replies.append({"type": "text", "body": body})

    def buttons(self, body: str, buttons: list[tuple[str, str]]) -> None:
        self.replies.append({"type": "buttons", "body": body, "buttons": buttons})

    def choose(self, body: str, rows: list[tuple[str, str, str]], offset: int = 0) -> None:
        page = rows[offset : offset + 10]
        if len(rows) - offset > 10:
            page = rows[offset : offset + PAGE] + [(f"more:{offset + PAGE}", "Ver mais", "")]
        self.replies.append({"type": "list", "body": body, "button": "Ver opções", "rows": page})

    def when(self, start: datetime) -> str:
        local = start.astimezone(self.timezone)
        return f"{WEEKDAYS[local.weekday()]}, {local:%d/%m} às {local:%H:%M}"

    def rows(self, sql: str, **params: Any) -> list[Any]:
        return list(self.connection.execute(text(sql), params).all())


def menu(turn: Turn, note: str = "") -> None:
    confirmation.discard(turn.connection, turn.phone)
    turn.state.clear()
    body = f"{note}\n\n" if note else ""
    turn.buttons(
        f"{body}Como posso ajudar na {turn.company}?",
        [("menu:book", "Agendar"), ("menu:mine", "Meus horários"), ("menu:human", "Atendente")],
    )


def _customer(turn: Turn) -> Any:
    found = turn.rows("select id, name from customers where phone = :phone", phone=turn.phone)
    return found[0] if found else None


def ask_name(turn: Turn) -> None:
    turn.state.clear()
    turn.state["step"] = "name"
    turn.say(f"Olá! Aqui é o atendimento automático da {turn.company}. Qual é o seu nome?")


def save_name(turn: Turn, name: str) -> None:
    name = " ".join(name.split())
    if not 2 <= len(name) <= 60 or not any(c.isalpha() for c in name):
        turn.say("Não entendi. Escreva só o seu nome, por favor.")
        return
    turn.connection.execute(
        text("""
            insert into customers (company_id, name, phone) values (:company, :name, :phone)
            on conflict (company_id, phone) do nothing
        """),
        {"company": turn.company_id, "name": name, "phone": turn.phone},
    )
    menu(turn, f"Prazer, {name}! Para não receber mais mensagens, envie PARAR.")


# Agendar


def _professionals(turn: Turn, service_id: str) -> list[Any]:
    return turn.rows(
        """
        select p.id, p.name from professional_services ps
        join professionals p on p.id = ps.professional_id and p.active
        join services s on s.id = ps.service_id and s.active
        where ps.service_id = :service order by p.id
        """,
        service=UUID(service_id),
    )


def show_services(turn: Turn, offset: int = 0) -> None:
    services = turn.rows(
        """
        select s.id, s.name, s.duration_minutes, s.price_cents from services s
        where s.active and exists (
            select 1 from professional_services ps
            join professionals p on p.id = ps.professional_id and p.active
            where ps.service_id = s.id)
        order by s.name
        """
    )
    if not services:
        menu(turn, "Ainda não há serviços para agendar por aqui.")
        return
    rows = [
        (
            f"svc:{s.id}",
            s.name,
            f"{s.duration_minutes} min · R$ {s.price_cents / 100:.2f}".replace(".", ","),
        )
        for s in services
    ]
    last = turn.rows(
        """
        select s.id as service_id, s.name as service, p.id as professional_id,
            p.name as professional
        from appointments a
        join customers c on c.id = a.customer_id and c.phone = :phone
        join services s on s.id = a.service_id and s.active
        join professionals p on p.id = a.professional_id and p.active
        join professional_services ps on ps.service_id = s.id and ps.professional_id = p.id
        where a.status <> 'cancelled' order by a.starts_at desc limit 1
        """,
        phone=turn.phone,
    )
    if last:
        item = last[0]
        repeat = f"rep:{item.service_id}:{item.professional_id}"
        rows.insert(0, (repeat, "Repetir o último", f"{item.service} com {item.professional}"))
    turn.state.clear()
    turn.state["step"] = "service"
    turn.choose("Qual serviço?", rows, offset)


def pick_service(turn: Turn, service_id: str) -> None:
    professionals = _professionals(turn, service_id)
    if not professionals:
        show_services(turn)
        return
    turn.state.update(step="professional", service=service_id)
    if len(professionals) == 1:
        pick_professional(turn, str(professionals[0].id))
        return
    show_professionals(turn)


def show_professionals(turn: Turn, offset: int = 0) -> None:
    rows = [("pro:any", "Qualquer um", "")]
    rows += [(f"pro:{p.id}", p.name, "") for p in _professionals(turn, turn.state["service"])]
    turn.choose("Com quem?", rows, offset)


def pick_professional(turn: Turn, professional_id: str) -> None:
    turn.state.update(step="day", professional=professional_id)
    show_days(turn)


def _candidates(turn: Turn) -> list[str]:
    wanted = turn.state["professional"]
    everyone = [str(p.id) for p in _professionals(turn, turn.state["service"])]
    return everyone if wanted == "any" else [p for p in everyone if p == wanted]


def _slots(turn: Turn, day: date) -> dict[datetime, str]:
    """Horário livre -> profissional que o atende."""
    moving = turn.state.get("appointment")
    found: dict[datetime, str] = {}
    for professional in _candidates(turn):
        for start in agenda.free_slots(
            turn.connection,
            UUID(professional),
            UUID(turn.state["service"]),
            day,
            not_before=turn.now + MIN_NOTICE,
            ignore=UUID(moving) if moving else None,
        ):
            if start <= turn.now + HORIZON:
                found.setdefault(start, professional)
    return dict(sorted(found.items()))


def show_days(turn: Turn, offset: int = 0) -> None:
    today = turn.now.astimezone(turn.timezone).date()
    days: list[date] = []
    for ahead in range(HORIZON.days + 1):
        day = today + timedelta(days=ahead)
        if _slots(turn, day):
            days.append(day)
        if len(days) > offset + DAY_PAGE:
            break
    moving = "appointment" in turn.state
    if not days and moving:
        menu(turn, "Não encontrei outro horário livre nos próximos 60 dias.")
        return
    turn.state["step"] = "day"
    if not days:
        show_waitlist(turn, "Não há horário livre nos próximos 60 dias.")
        return
    rows = [
        (f"day:{d}", f"{WEEKDAYS[d.weekday()]}, {d:%d/%m}", "")
        for d in days[offset : offset + DAY_PAGE]
    ]
    if len(days) > offset + DAY_PAGE:
        rows.append((f"more:{offset + DAY_PAGE}", "Ver mais", ""))
    if not moving:
        rows.append(("wl:start", "Não achei horário", "Entrar na fila de espera"))
    turn.replies.append({"type": "list", "body": "Qual dia?", "button": "Ver opções", "rows": rows})


def show_times(turn: Turn, offset: int = 0) -> None:
    slots = _slots(turn, date.fromisoformat(turn.state["day"]))
    if not slots:
        show_days(turn)
        return
    rows = [
        (f"time:{start.isoformat()}", f"{start.astimezone(turn.timezone):%H:%M}", "")
        for start in slots
    ]
    turn.state["step"] = "time"
    turn.choose("Qual horário?", rows, offset)


def pick_time(turn: Turn, value: str) -> None:
    start = datetime.fromisoformat(value)
    professional = _slots(turn, date.fromisoformat(turn.state["day"])).get(start)
    if professional is None:
        turn.say("Esse horário não está mais livre.")
        show_times(turn)
        return
    moving = turn.state.get("appointment")
    change = Change(
        Action.RESCHEDULE if moving else Action.BOOK,
        service_id=UUID(turn.state["service"]),
        professional_id=UUID(professional),
        start=start,
        appointment_id=UUID(moving) if moving else None,
    )
    _ask_confirmation(turn, change)


def _ask_confirmation(turn: Turn, change: Change) -> None:
    proposal = confirmation.propose(turn.connection, turn.company_id, turn.phone, change, turn.now)
    if change.action is Action.CANCEL:
        current = agenda.get(turn.connection, change.appointment_id)
        service_id, professional_id, start = (
            current.service_id,
            current.professional_id,
            current.starts_at,
        )
        question = "Cancelar este horário?"
    else:
        service_id, professional_id, start = (
            change.service_id,
            change.professional_id,
            change.start,
        )
        question = "Confirma?"
    row = turn.rows(
        """
        select s.name as service, s.price_cents, p.name as professional
        from services s, professionals p where s.id = :service and p.id = :professional
        """,
        service=service_id,
        professional=professional_id,
    )[0]
    price = f"{row.price_cents / 100:.2f}".replace(".", ",")
    turn.state["step"] = "confirm"
    turn.buttons(
        f"{row.service} com {row.professional}\n{turn.when(start)}\nR$ {price}\n\n{question}",
        [(f"ok:{proposal.id}", "Confirmar"), ("no", "Voltar")],
    )


def apply_confirmation(turn: Turn, proposal_id: str) -> None:
    try:
        change = confirmation.confirm(turn.connection, turn.phone, proposal_id, turn.now)
    except ProposalUnavailable:
        menu(turn, "Essa confirmação não vale mais. Nada foi alterado.")
        return
    if change.appointment_id and not _own_upcoming(turn, change.appointment_id):
        return
    too_soon = change.start and change.start < turn.now + MIN_NOTICE
    charge = None
    try:
        if too_soon:
            raise agenda.Unavailable
        # Ponto de retorno: se o horário foi tomado, a transação continua utilizável.
        with turn.connection.begin_nested():
            if change.action is Action.BOOK:
                done = agenda.book(
                    turn.connection,
                    turn.company_id,
                    Book(
                        service_id=change.service_id,
                        professional_id=change.professional_id,
                        starts_at=change.start,
                        customer_name=_customer(turn).name,
                        customer_phone=turn.phone,
                    ),
                )
                note = f"Agendado para {turn.when(done.starts_at)}. Até lá!"
                if turn.payments:
                    charge = turn.payments.charge(turn.connection, turn.company_id, done, turn.now)
            elif change.action is Action.RESCHEDULE:
                done = agenda.reschedule(
                    turn.connection,
                    change.appointment_id,
                    Reschedule(professional_id=change.professional_id, starts_at=change.start),
                )
                note = f"Remarcado para {turn.when(done.starts_at)}."
            else:
                agenda.cancel(turn.connection, change.appointment_id)
                note = "Horário cancelado."
    except (agenda.Unavailable, agenda.NotFound, agenda.NotAllowed):
        menu(turn, "Esse horário não está mais disponível. Nada foi alterado.")
        return
    except PaymentError:
        menu(turn, "Não consegui gerar o Pix do sinal. Nada foi marcado. Tente de novo.")
        return
    turn.state.clear()
    if charge is None:
        turn.say(note)
        return
    turn.say(
        f"Reservei {turn.when(done.starts_at)}. Para garantir, pague o sinal de "
        f"{reais(charge.amount_cents)} até {charge.expires_at.astimezone(turn.timezone):%H:%M}. "
        "Copie o código Pix da próxima mensagem."
    )
    turn.say(charge.qr_code)


# Fila de vagas


def _full_days(turn: Turn, limit: int = 6) -> list[date]:
    """Dias próximos em que o profissional trabalha, mas não há horário livre."""
    today = turn.now.astimezone(turn.timezone).date()
    wanted = [UUID(p) for p in _candidates(turn)]
    working = {
        row.weekday
        for row in turn.rows(
            "select distinct weekday from working_hours where professional_id = any(:ids)",
            ids=wanted,
        )
    }
    days: list[date] = []
    for ahead in range(14):
        day = today + timedelta(days=ahead)
        if day.weekday() in working and not _slots(turn, day):
            days.append(day)
        if len(days) == limit:
            break
    return days


def show_waitlist(turn: Turn, note: str = "") -> None:
    if not _candidates(turn):
        menu(turn, "Essa opção não vale mais.")
        return
    rows = [
        (f"wl:next:{days}", f"Próximos {days} dias", "Qualquer dia do período")
        for days in (7, 14, 30)
    ]
    rows += [
        (f"wl:day:{d}", f"{WEEKDAYS[d.weekday()]}, {d:%d/%m}", "Lotado") for d in _full_days(turn)
    ]
    body = f"{note}\n\n" if note else ""
    turn.choose(f"{body}Aviso você se vagar um horário. Para quando?", rows)


def join_waitlist(turn: Turn, value: str) -> None:
    if value == "start":
        show_waitlist(turn)
        return
    kind, _, argument = value.partition(":")
    today = turn.now.astimezone(turn.timezone).date()
    if kind == "next" and argument in {"7", "14", "30"}:
        start, end = today, today + timedelta(days=int(argument))
    else:
        start = end = date.fromisoformat(argument)
        if not today <= start <= today + HORIZON:
            raise ValueError("data fora do limite")
    professional = turn.state["professional"]
    if not _candidates(turn):
        raise ValueError("serviço indisponível")
    try:
        waitlist.join(
            turn.connection,
            turn.company_id,
            turn.phone,
            UUID(turn.state["service"]),
            None if professional == "any" else UUID(professional),
            start,
            end,
        )
    except waitlist.QueueFull:
        menu(turn, "Você já está em três filas. Saia de uma em Meus horários.")
        return
    turn.state.clear()
    turn.say("Você está na fila. Se vagar um horário, eu aviso.")


def answer_offer(turn: Turn, offer_id: str, wanted: bool) -> None:
    if not wanted:
        if waitlist.decline(turn.connection, turn.phone, UUID(offer_id)):
            turn.say("Tudo bem, você continua na fila.")
        return
    done = waitlist.accept(turn.connection, turn.company_id, turn.phone, UUID(offer_id), turn.now)
    if done is None:
        turn.say("Essa vaga não está mais disponível.")
        return
    turn.state.clear()
    turn.say(f"A vaga é sua! Agendado para {turn.when(done.starts_at)}.")


# Horários do cliente


def _upcoming(turn: Turn) -> list[Any]:
    return turn.rows(
        """
        select a.id, a.starts_at, a.service_id, a.professional_id, s.name as service
        from appointments a
        join customers c on c.id = a.customer_id and c.phone = :phone
        join services s on s.id = a.service_id
        where a.status = 'booked' and a.starts_at > :now order by a.starts_at
        """,
        phone=turn.phone,
        now=turn.now,
    )


def _own_upcoming(turn: Turn, appointment_id: UUID, changing: bool = True) -> Any:
    """Só devolve agendamento futuro deste telefone; senão responde e devolve None."""
    found = next((a for a in _upcoming(turn) if a.id == appointment_id), None)
    if found is None:
        menu(turn, "Não encontrei esse horário.")
    elif changing and found.starts_at < turn.now + MIN_CHANGE_NOTICE:
        menu(turn, "Falta pouco para esse horário. Para mudar, fale com um atendente.")
        return None
    return found


def show_mine(turn: Turn, offset: int = 0) -> None:
    rows = [(f"apt:{a.id}", turn.when(a.starts_at), a.service) for a in _upcoming(turn)]
    today = turn.now.astimezone(turn.timezone).date()
    rows += [
        (f"wlx:{w.id}", "Sair da fila", f"{w.service}, {w.date_from:%d/%m} a {w.date_to:%d/%m}")
        for w in waitlist.entries(turn.connection, turn.phone, today)
    ]
    if not rows:
        menu(turn, "Você não tem horários marcados.")
        return
    turn.state.clear()
    turn.state["step"] = "mine"
    turn.choose("Seus horários:", rows, offset)


def show_appointment(turn: Turn, appointment_id: str) -> None:
    found = _own_upcoming(turn, UUID(appointment_id), changing=False)
    if found:
        turn.buttons(
            f"{found.service}\n{turn.when(found.starts_at)}",
            [(f"mv:{found.id}", "Remarcar"), (f"cx:{found.id}", "Cancelar"), ("no", "Voltar")],
        )


def start_move(turn: Turn, appointment_id: str) -> None:
    found = _own_upcoming(turn, UUID(appointment_id))
    if found:
        turn.state.clear()
        turn.state.update(
            service=str(found.service_id),
            professional=str(found.professional_id),
            appointment=str(found.id),
        )
        show_days(turn)


def start_cancel(turn: Turn, appointment_id: str) -> None:
    found = _own_upcoming(turn, UUID(appointment_id))
    if found:
        turn.state.clear()
        _ask_confirmation(turn, Change(Action.CANCEL, appointment_id=found.id))


def human(turn: Turn) -> None:
    turn.state.clear()
    turn.pause = True
    turn.say("Certo, alguém da equipe vai responder. Para voltar ao automático, envie MENU.")


def _more(turn: Turn, offset: int) -> None:
    pages = {
        "service": show_services,
        "professional": show_professionals,
        "day": show_days,
        "time": show_times,
        "mine": show_mine,
    }
    pages.get(turn.state.get("step", ""), lambda t, _: menu(t))(turn, offset)


def on_reply(turn: Turn, reply_id: str) -> None:
    kind, _, value = reply_id.partition(":")
    try:
        if reply_id == "menu:book":
            show_services(turn)
        elif reply_id == "menu:mine":
            show_mine(turn)
        elif reply_id == "menu:human":
            human(turn)
        elif kind == "svc":
            turn.state.clear()
            pick_service(turn, value)
        elif kind == "rep":
            service, _, professional = value.partition(":")
            turn.state.clear()
            turn.state.update(service=service, professional=professional)
            show_days(turn)
        elif kind == "pro":
            pick_professional(turn, value)
        elif kind == "day":
            turn.state["day"] = value
            show_times(turn)
        elif kind == "time":
            pick_time(turn, value)
        elif kind == "more":
            _more(turn, int(value))
        elif kind == "ok":
            apply_confirmation(turn, value)
        elif kind == "wl":
            join_waitlist(turn, value)
        elif kind == "wlx":
            if waitlist.leave(turn.connection, turn.phone, UUID(value)):
                menu(turn, "Você saiu da fila.")
            else:
                menu(turn)
        elif kind in {"win", "skip"}:
            answer_offer(turn, value, wanted=kind == "win")
        elif kind == "apt":
            show_appointment(turn, value)
        elif kind == "mv":
            start_move(turn, value)
        elif kind == "cx":
            start_cancel(turn, value)
        elif kind == "rem_ok":
            if _own_upcoming(turn, UUID(value), changing=False):
                agenda.confirm_presence(turn.connection, UUID(value), turn.now)
                turn.say("Presença confirmada. Até lá!")
        else:
            menu(turn)
    except (KeyError, ValueError, agenda.NotFound):
        # Botão antigo, fora de ordem ou adulterado.
        menu(turn, "Essa opção não vale mais.")
