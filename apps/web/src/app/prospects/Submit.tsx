"use client";

import type { ReactNode } from "react";
import { useFormStatus } from "react-dom";

export function Submit({ children }: { children: ReactNode }) {
  const { pending } = useFormStatus();
  return (
    <button disabled={pending} aria-busy={pending}>
      {pending ? "Saving…" : children}
    </button>
  );
}
