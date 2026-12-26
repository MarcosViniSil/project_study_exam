import type { ReactNode } from "react";

export function Loading({ label = "Carregando…" }: { label?: string }) {
  return (
    <div className="center-screen">
      <div className="row">
        <span className="spinner" aria-hidden />
        <span>{label}</span>
      </div>
    </div>
  );
}

export function ErrorNotice({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div className="notice notice--error" role="alert">
      <div className="row row--between wrap">
        <span>{message}</span>
        {onRetry ? (
          <button type="button" className="btn btn--ghost btn--sm" onClick={onRetry}>
            Tentar de novo
          </button>
        ) : null}
      </div>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  children,
}: {
  title: string;
  description?: string;
  children?: ReactNode;
}) {
  return (
    <div className="panel text-center">
      <h3 className="subheading">{title}</h3>
      {description ? (
        <p className="muted mt-8" style={{ fontFamily: "var(--sans)", fontSize: 14 }}>
          {description}
        </p>
      ) : null}
      {children ? <div className="mt-24">{children}</div> : null}
    </div>
  );
}
