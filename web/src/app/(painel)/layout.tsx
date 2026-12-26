"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { ErrorBox, Loading } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import type { Company } from "@/lib/types";

const CompanyContext = createContext<Company | null>(null);
export const useCompany = () => useContext(CompanyContext)!;

const LINKS = [
  ["/", "Agenda"],
  ["/servicos", "Serviços"],
  ["/profissionais", "Equipe"],
  ["/fila", "Fila"],
  ["/whatsapp", "WhatsApp"],
];

export default function PanelLayout({ children }: { children: ReactNode }) {
  const router = useRouter();
  const path = usePathname();
  const [company, setCompany] = useState<Company>();
  const [error, setError] = useState<string>();

  useEffect(() => {
    api<Company>("/company")
      .then(setCompany)
      .catch((failure: ApiError) => {
        if (failure.status === 401) router.replace("/entrar");
        else setError(failure.message);
      });
  }, [router, path]);

  async function logout() {
    await api("/auth/logout", "POST").catch(() => undefined);
    router.replace("/entrar");
  }

  if (!company) {
    return <main className="page">{error ? <ErrorBox message={error} /> : <Loading />}</main>;
  }
  return (
    <CompanyContext.Provider value={company}>
      <main className="page">
        <div className="row between">
          <p className="muted">{company.name}</p>
          <button className="button" onClick={logout}>
            Sair
          </button>
        </div>
        {children}
      </main>
      <nav className="bar" aria-label="Principal">
        {LINKS.map(([href, label]) => {
          const active = href === "/" ? path === "/" : path.startsWith(href);
          return (
            <Link key={href} href={href} aria-current={active ? "page" : undefined}>
              {label}
            </Link>
          );
        })}
      </nav>
    </CompanyContext.Provider>
  );
}
