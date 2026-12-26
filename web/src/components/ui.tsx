"use client";

import { useEffect, useRef, useState, type ButtonHTMLAttributes, type ReactNode } from "react";
import { ApiError } from "@/lib/api";
import type { AppointmentStatus } from "@/lib/types";

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "danger";
};

export function Button({ variant = "secondary", type = "button", ...props }: ButtonProps) {
  return <button type={type} className={`button ${variant}`} {...props} />;
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
    </label>
  );
}

export function ErrorBox({ message }: { message?: string }) {
  return message ? (
    <p className="error" role="alert">
      {message}
    </p>
  ) : null;
}

export function Loading() {
  return (
    <p className="muted" aria-live="polite">
      Carregando…
    </p>
  );
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="empty">
      <strong>{title}</strong>
      {children}
    </div>
  );
}

const STATUS: Record<AppointmentStatus, [string, string]> = {
  booked: ["●", "Marcado"],
  done: ["✓", "Realizado"],
  no_show: ["✕", "Falta"],
  cancelled: ["—", "Cancelado"],
};

/** Status com símbolo e texto, nunca só cor. */
export function Status({ value }: { value: AppointmentStatus }) {
  const [symbol, label] = STATUS[value];
  return (
    <span className={`status ${value}`}>
      <span aria-hidden="true">{symbol}</span> {label}
    </span>
  );
}

export function Dialog({
  title,
  onClose,
  children,
}: {
  title: string;
  onClose: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    if (dialog && !dialog.open) dialog.showModal();
  }, []);
  return (
    <dialog ref={ref} onClose={onClose} aria-label={title}>
      <header>
        <h2>{title}</h2>
        <Button onClick={() => ref.current?.close()}>Fechar</Button>
      </header>
      {children}
    </dialog>
  );
}

/** Executa uma ação, controlando o estado de envio e a mensagem de erro. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  async function run(action: () => Promise<unknown>) {
    setBusy(true);
    setError(undefined);
    try {
      await action();
      return true;
    } catch (failure) {
      setError(failure instanceof ApiError ? failure.message : "Algo deu errado.");
      return false;
    } finally {
      setBusy(false);
    }
  }
  return { busy, error, run };
}
