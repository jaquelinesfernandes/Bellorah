"use client";

import { useCallback, useEffect, useState } from "react";
import { api, ApiError } from "./api";

export function useData<T>(path: string | null) {
  const [result, setResult] = useState<{ path: string; data?: T; error?: string }>();
  const [version, setVersion] = useState(0);

  useEffect(() => {
    if (path === null) return;
    let current = true;
    api<T>(path)
      .then((data) => current && setResult({ path, data }))
      .catch((error: ApiError) => current && setResult({ path, error: error.message }));
    return () => {
      current = false;
    };
  }, [path, version]);

  // Resposta de outro caminho (outro dia, outro filtro) não é mostrada.
  const fresh = result?.path === path ? result : undefined;
  const reload = useCallback(() => setVersion((v) => v + 1), []);
  return { data: fresh?.data, error: fresh?.error, loading: !fresh, reload };
}
