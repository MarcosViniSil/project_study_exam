import { ApiError } from "../api/client";
import type { ContentType, EnrollmentStatus } from "../api/types";

export const CONTENT_TYPE_LABEL: Record<ContentType, string> = {
  VIDEO: "Vídeo",
  TEXT: "Leitura",
  PDF: "PDF",
  EXTERNAL_LINK: "Link externo",
};

export const CONTENT_TYPES = Object.keys(CONTENT_TYPE_LABEL) as ContentType[];

export function enrollmentStatusLabel(status: EnrollmentStatus): string {
  if (status === "COMPLETED") return "Concluído";
  if (status === "CANCELLED") return "Cancelado";
  return "Em andamento";
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error) return error.message;
  return "Algo deu errado.";
}

export function initials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "?";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}
