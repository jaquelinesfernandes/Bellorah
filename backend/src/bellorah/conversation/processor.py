"""Processa as mensagens de um cliente, uma de cada vez e em ordem (decisão 0007)."""

import json
import logging
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import Connection, Engine, text

from bellorah.conversation import flow, waitlist
from bellorah.db import tenant
from bellorah.messaging import outbox

PAUSE = timedelta(minutes=30)
ABANDONED = timedelta(minutes=30)
MAX_ATTEMPTS = 3
STOP_WORDS = {"parar", "sair", "stop"}
START_WORDS = {"voltar", "receber"}
log = logging.getLogger(__name__)


def _handle(
    connection: Connection,
    company_id: UUID,
    message: Any,
    conversation: Any,
    now: datetime,
) -> None:
    company = connection.execute(text("select name, timezone from companies")).one()
    state = dict(conversation.state)
    touched = state.pop("touched", None)
    if touched and now - datetime.fromisoformat(touched) > ABANDONED:
        state = {}
    turn = flow.Turn(
        connection,
        company_id,
        message.phone,
        now,
        state,
        ZoneInfo(company.timezone),
        company.name,
    )
    words = (message.body or "").strip().lower()
    paused = conversation.paused_until
    opted_out = conversation.opted_out

    if words in STOP_WORDS:
        opted_out = True
        waitlist.leave(connection, message.phone)
        state.clear()
        turn.say("Pronto, você não receberá mais avisos. Para voltar, envie VOLTAR.")
    elif words in START_WORDS and opted_out:
        opted_out = False
        flow.menu(turn, "Avisos reativados.")
    elif words == "menu":
        paused = None
        flow.menu(turn)
    elif message.reply_id:
        flow.on_reply(turn, message.reply_id)
    elif paused and paused > now:
        pass  # a equipe está atendendo
    elif flow._customer(turn) is None:
        if state.get("step") == "name" and words:
            flow.save_name(turn, message.body)
        else:
            flow.ask_name(turn)
    elif words:
        greeting = words.rstrip("!.?") in {"oi", "olá", "ola", "bom dia", "boa tarde", "boa noite"}
        flow.menu(turn, "" if greeting else "Não entendi. Escolha uma opção.")
    else:
        flow.menu(turn, "Por enquanto só entendo texto e botões.")

    if turn.pause:
        paused = now + PAUSE
    if turn.state:
        turn.state["touched"] = now.isoformat()
    connection.execute(
        text("""
            update conversations
            set state = cast(:state as jsonb), paused_until = :paused, opted_out = :opted_out
            where phone = :phone
        """),
        {
            "state": json.dumps(turn.state),
            "paused": paused,
            "opted_out": opted_out,
            "phone": message.phone,
        },
    )
    for reply in turn.replies:
        outbox.add(connection, company_id, message.phone, reply, now)


def process(engine: Engine, company_id: UUID, phone: str, now: datetime) -> None:
    while True:
        with tenant(engine, company_id) as connection:
            connection.execute(
                text("""
                    insert into conversations (company_id, phone) values (:company, :phone)
                    on conflict do nothing
                """),
                {"company": company_id, "phone": phone},
            )
            # A trava na conversa impede dois workers no mesmo cliente.
            conversation = connection.execute(
                text("select * from conversations where phone = :phone for update"),
                {"phone": phone},
            ).one()
            message = connection.execute(
                text("""
                    select * from inbound_messages
                    where phone = :phone and processed_at is null order by seq limit 1
                """),
                {"phone": phone},
            ).one_or_none()
            if message is None:
                return
            failed = False
            try:
                with connection.begin_nested():
                    _handle(connection, company_id, message, conversation, now)
            except Exception:
                log.exception("Falha ao processar a mensagem %s", message.seq)
                failed = True
            done = not failed or message.attempts + 1 >= MAX_ATTEMPTS
            connection.execute(
                text("""
                    update inbound_messages set attempts = attempts + 1,
                        processed_at = case when :done then cast(:now as timestamptz) end,
                        body = case when :done then null else body end
                    where seq = :seq
                """),
                {"seq": message.seq, "done": done, "now": now},
            )
        if failed:
            return  # a varredura tenta de novo
