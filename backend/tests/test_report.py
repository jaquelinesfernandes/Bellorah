"""Resumo do mês."""

from sqlalchemy import text

from .test_agenda import setup_salon


def test_summary_counts_the_month(two_companies, database):
    alfa, beta = two_companies
    setup_salon(alfa)
    with database.begin() as connection:
        ids = connection.execute(
            text("""
                select p.company_id as company, p.id as professional, s.id as service
                from professionals p, services s
                where p.company_id = s.company_id limit 1
            """)
        ).one()
        connection.execute(
            text("""
                insert into customers (company_id, name, phone)
                values (:company, 'Cliente', '+5511988887777')
            """),
            {"company": ids.company},
        )
        for day, status in ((3, "done"), (4, "no_show"), (5, "cancelled"), (6, "booked")):
            connection.execute(
                text("""
                    insert into appointments (company_id, professional_id, service_id,
                        customer_id, starts_at, ends_at, price_cents, status)
                    select :company, :professional, :service, c.id,
                        make_timestamptz(2026, 3, :day, 10, 0, 0, 'America/Sao_Paulo'),
                        make_timestamptz(2026, 3, :day, 11, 0, 0, 'America/Sao_Paulo'),
                        5000, :status
                    from customers c where c.company_id = :company
                """),
                {**ids._asdict(), "day": day, "status": status},
            )

    summary = alfa.get("/reports/month", params={"month": "2026-03"}).json()

    assert (summary["done"], summary["no_show"], summary["cancelled"], summary["booked"]) == (
        1,
        1,
        1,
        1,
    )
    assert (summary["done_cents"], summary["booked_cents"]) == (5000, 5000)
    assert 0 < summary["occupancy"] < 1
    other = beta.get("/reports/month", params={"month": "2026-03"}).json()
    assert other["done"] == 0 and other["occupancy"] is None
    assert alfa.get("/reports/month", params={"month": "2026-13"}).status_code == 422
