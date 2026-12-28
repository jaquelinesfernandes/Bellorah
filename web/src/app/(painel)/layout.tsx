"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { ErrorBox, Loading } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import type { Company } from "@/lib/types";

const CompanyContext = createContext<Company | null>(null);
export const useCompany = () => useContext(CompanyContext)!;

const ReloadContext = createContext<() => void>(() => undefined);
/** Para o cabeçalho acompanhar o que foi salvo em Dados do salão. */
export const useReloadCompany = () => useContext(ReloadContext);

const LINKS = [
  ["/", "Agenda"],
  ["/resumo", "Resumo"],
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
  const [version, setVersion] = useState(0);
  const reload = useCallback(() => setVersion((v) => v + 1), []);

  useEffect(() => {
    api<Company>("/company")
      .then(setCompany)
      .catch((failure: ApiError) => {
        if (failure.status === 401) router.replace("/entrar");
        else setError(failure.message);
      });
  }, [router, path, version]);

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
          <div className="row">
            <Link className="button" href="/salao">
              Dados do salão
            </Link>
            <button className="button" onClick={logout}>
              Sair
            </button>
          </div>
        </div>
        <ReloadContext.Provider value={reload}>{children}</ReloadContext.Provider>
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
