import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import type { User } from "../../shared/api/types";
import { clearReviewDismissed } from "../student/reviews/motivation";

const STORAGE_KEY = "study-sister.session";

export interface SessionUser {
  id: string;
  name: string;
}

function readSession(): SessionUser | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<SessionUser> | null;
    if (
      parsed &&
      typeof parsed.id === "string" &&
      typeof parsed.name === "string"
    ) {
      return { id: parsed.id, name: parsed.name };
    }
  } catch {
    /* ignore malformed storage */
  }
  return null;
}

interface SessionContextValue {
  user: SessionUser | null;
  signIn: (user: User) => void;
  signOut: () => void;
}

const SessionContext = createContext<SessionContextValue | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<SessionUser | null>(readSession);

  const signIn = useCallback((next: User) => {
    clearReviewDismissed(next.id);
    const value: SessionUser = { id: next.id, name: next.name };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(value));
    setUser(value);
  }, []);

  const signOut = useCallback(() => {
    if (user) clearReviewDismissed(user.id);
    localStorage.removeItem(STORAGE_KEY);
    setUser(null);
  }, [user]);

  const value = useMemo(
    () => ({ user, signIn, signOut }),
    [user, signIn, signOut],
  );

  return (
    <SessionContext.Provider value={value}>{children}</SessionContext.Provider>
  );
}

export function useSession(): SessionContextValue {
  const ctx = useContext(SessionContext);
  if (!ctx) {
    throw new Error("useSession deve ser usado dentro de SessionProvider");
  }
  return ctx;
}
