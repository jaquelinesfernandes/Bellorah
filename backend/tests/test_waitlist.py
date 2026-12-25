"""Fila de vagas, pela conversa, com a Meta substituída por um dublê."""

from datetime import UTC, datetime, timedelta

from bellorah import jobs

from .test_whatsapp import body, book, bot, options, registered  # noqa: F401 (fixture)

ANA, BIA, CAIO, DUDA, EVA = (f"55119{n * 8}" for n in "12345")


def join(bot, sender, choice="wl:next:30"):  # noqa: F811
    registered(bot, sender=sender)
    bot.tap("menu:book", sender=sender)
    days = bot.tap(f"svc:{bot.ids['service_id']}", sender=sender)
    assert "wl:start" in options(days)
    periods = bot.tap("wl:start", sender=sender)
    assert options(periods)[:3] == ["wl:next:7", "wl:next:14", "wl:next:30"]
    return bot.tap(choice, sender=sender)


def booked_by_ana(bot) -> str:  # noqa: F811
    registered(bot, sender=ANA)
    bot.tap(options(book(bot, sender=ANA))[0], sender=ANA)
    return str(bot.sql("select id from appointments")[0][0])


def cancel(bot, appointment: str) -> list[dict]:  # noqa: F811
    """Ana cancela; devolve as ofertas enviadas."""
    question = bot.tap(f"cx:{appointment}", sender=ANA)
    before = len(bot.meta.requests)
    bot.tap(options(question)[0], sender=ANA)
    return [m for m in bot.meta.requests[before:] if m["type"] == "template"]


def buttons(offer: dict) -> list[str]:
    return [
        c["parameters"][0]["payload"]
        for c in offer["template"]["components"]
        if c["type"] == "button"
    ]


def press(bot, offer: dict, index: int = 0):  # noqa: F811
    content = {"type": "button", "button": {"payload": buttons(offer)[index]}}
    return bot.send(content, sender=offer["to"])


def test_cancelamento_oferece_a_vaga_e_so_o_primeiro_fica_com_ela(bot):  # noqa: F811
    appointment = booked_by_ana(bot)
    assert "na fila" in body(join(bot, BIA))
    join(bot, CAIO)

    offers = cancel(bot, appointment)

    assert [o["to"] for o in offers] == [BIA, CAIO]
    assert offers[0]["template"]["name"] == "vaga_liberada"
    assert "A vaga é sua" in body(press(bot, offers[1]))
    assert "não está mais disponível" in body(press(bot, offers[0]))
    rows = bot.sql(
        "select c.phone from appointments a join customers c on c.id = a.customer_id"
        " where a.status = 'booked'"
    )
    assert [r[0] for r in rows] == ["+" + CAIO]

    period = {
        "start": datetime.now(UTC).isoformat(),
        "end": (datetime.now(UTC) + timedelta(days=60)).isoformat(),
    }
    report = bot.http.get("/waitlist/report", params=period).json()
    assert report == {"filled": 1, "recovered_cents": 5000}
    assert [w["customer_phone"] for w in bot.http.get("/waitlist").json()] == ["+" + BIA]


def test_oferece_a_poucos_por_vez_e_passa_adiante(bot):  # noqa: F811
    appointment = booked_by_ana(bot)
    for phone in (BIA, CAIO, DUDA, EVA):
        join(bot, phone)

    offers = cancel(bot, appointment)
    assert [o["to"] for o in offers] == [BIA, CAIO, DUDA]

    before = len(bot.meta.requests)
    jobs.sweep(bot.engine, bot.client_meta, bot.settings)
    assert len(bot.meta.requests) == before, "ofertas ainda em andamento"

    later = datetime.now(UTC) + timedelta(minutes=31)
    jobs.sweep(bot.engine, bot.client_meta, bot.settings, now=later)
    assert [m["to"] for m in bot.meta.requests[before:]] == [EVA]


def test_recusa_de_todos_passa_adiante_na_hora(bot):  # noqa: F811
    appointment = booked_by_ana(bot)
    for phone in (BIA, CAIO, DUDA, EVA):
        join(bot, phone)
    offers = cancel(bot, appointment)

    for offer in offers[:2]:
        assert "continua na fila" in body(press(bot, offer, 1))
    before = len(bot.meta.requests)
    press(bot, offers[2], 1)

    assert EVA in [m["to"] for m in bot.meta.requests[before:]]


def test_oferta_de_outra_pessoa_nao_pode_ser_aceita(bot):  # noqa: F811
    appointment = booked_by_ana(bot)
    join(bot, BIA)
    offer = cancel(bot, appointment)[0]
    registered(bot, sender=CAIO)

    content = {"type": "button", "button": {"payload": buttons(offer)[0]}}

    assert "não está mais disponível" in body(bot.send(content, sender=CAIO))
    assert bot.sql("select count(*) from appointments where status = 'booked'")[0][0] == 0


def test_quem_saiu_da_fila_nao_recebe(bot):  # noqa: F811
    appointment = booked_by_ana(bot)
    join(bot, BIA)
    join(bot, CAIO)
    mine = bot.tap("menu:mine", sender=BIA)
    assert "saiu da fila" in body(bot.tap(options(mine)[0], sender=BIA))
    bot.say("PARAR", sender=CAIO)

    assert cancel(bot, appointment) == []
    assert bot.sql("select bool_and(closed) from freed_slots")[0][0]


def test_cancelamento_no_painel_tambem_oferece(bot):  # noqa: F811
    appointment = booked_by_ana(bot)
    join(bot, BIA)
    assert bot.http.post(f"/appointments/{appointment}/cancel").status_code == 200

    jobs.sweep(bot.engine, bot.client_meta, bot.settings)

    names = [m["template"]["name"] for m in bot.meta.requests if m["type"] == "template"]
    assert names.count("vaga_liberada") == 1


def test_dia_lotado_de_outro_periodo_nao_recebe(bot):  # noqa: F811
    appointment = booked_by_ana(bot)
    day = bot.sql("select starts_at from appointments")[0][0] + timedelta(days=20)
    join(bot, BIA, choice=f"wl:day:{day.date()}")

    assert cancel(bot, appointment) == []
