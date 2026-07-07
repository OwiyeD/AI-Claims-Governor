import { createContext, useContext, useState, type ReactNode } from "react";

interface LastClaimContextValue {
  lastClaimId: string | null;
  setLastClaimId: (id: string) => void;
}

const LastClaimContext = createContext<LastClaimContextValue | undefined>(undefined);

export function LastClaimProvider({ children }: { children: ReactNode }) {
  const [lastClaimId, setLastClaimId] = useState<string | null>(null);
  return (
    <LastClaimContext.Provider value={{ lastClaimId, setLastClaimId }}>
      {children}
    </LastClaimContext.Provider>
  );
}

export function useLastClaim(): LastClaimContextValue {
  const ctx = useContext(LastClaimContext);
  if (!ctx) throw new Error("useLastClaim must be used within LastClaimProvider");
  return ctx;
}
