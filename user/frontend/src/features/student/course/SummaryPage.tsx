import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { contentsApi } from "../../../shared/api/endpoints";
import {
  MarkdownRenderer,
  extractMarkdownHeadings,
} from "../../../shared/components/MarkdownRenderer";
import { ErrorNotice, Loading } from "../../../shared/components/States";
import { errorMessage } from "../../../shared/lib/format";

function estimateReadingMinutes(markdown: string): number {
  const words = markdown
    .replace(/```[\s\S]*?```/g, " ")
    .replace(/[#*_`>\-|[\]()]/g, " ")
    .trim()
    .split(/\s+/)
    .filter(Boolean).length;
  return Math.max(1, Math.round(words / 200));
}

export default function SummaryPage() {
  const { courseId, contentId } = useParams<{
    courseId?: string;
    contentId: string;
  }>();

  const {
    data: summary,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: ["content-summary", contentId],
    queryFn: () => contentsApi.getSummary(contentId!),
    enabled: Boolean(contentId),
  });

  const headings = useMemo(
    () => (summary ? extractMarkdownHeadings(summary.markdown) : []),
    [summary],
  );
  const tocHeadings = useMemo(
    () => headings.filter((h) => h.level === 2),
    [headings],
  );
  const readingMinutes = useMemo(
    () => (summary ? estimateReadingMinutes(summary.markdown) : 0),
    [summary],
  );

  const resolvedCourseId = courseId ?? summary?.course_id;
  const backToLessonUrl =
    resolvedCourseId && contentId
      ? `/cursos/${resolvedCourseId}/aulas/${contentId}`
      : "/";

  if (isLoading && !summary) {
    return <Loading label="Carregando resumo da aula…" />;
  }

  if (error && !summary) {
    return (
      <div className="container section">
        <div className="summary-shell">
          <div className="mb-24">
            <Link to={backToLessonUrl} className="link body-sm">
              ← Voltar para a aula
            </Link>
          </div>
          <ErrorNotice
            message={errorMessage(error)}
            onRetry={() => void refetch()}
          />
        </div>
      </div>
    );
  }

  if (!summary) return null;

  return (
    <div className="container">
      <div className="summary-shell">
        <div className="summary-topbar no-print">
          <Link to={backToLessonUrl} className="link body-sm">
            ← Voltar para o vídeo e questões
          </Link>
          <div className="row wrap" style={{ gap: 12 }}>
            <span className="body-sm muted">
              ~{readingMinutes} min de leitura
            </span>
            <button
              type="button"
              className="btn btn--outline btn--sm"
              onClick={() => window.print()}
            >
              Imprimir resumo
            </button>
          </div>
        </div>

        <header className="summary-header">
          <div className="eyebrow eyebrow--muted">
            {summary.course_title} · Semana {summary.week_number}
          </div>

          <h1 className="summary-header__title">{summary.content_title}</h1>

          <div className="summary-meta">
            <div className="summary-meta__item">
              <span className="summary-meta__label">Disciplina</span>
              <span className="summary-meta__value">
                {summary.subject_title}
              </span>
            </div>
            <div className="summary-meta__divider" aria-hidden />
            <div className="summary-meta__item">
              <span className="summary-meta__label">Conteúdo estudado</span>
              <span className="summary-meta__value">
                {summary.content_title}
              </span>
            </div>
          </div>
        </header>

        {tocHeadings.length >= 3 ? (
          <nav
            className="summary-toc no-print"
            aria-label="Índice do resumo"
          >
            <div className="eyebrow eyebrow--muted mb-8">Neste resumo</div>
            <ol className="summary-toc__list">
              {tocHeadings.map((item) => (
                <li key={item.id}>
                  <a href={`#${item.id}`} className="summary-toc__link">
                    {item.text}
                  </a>
                </li>
              ))}
            </ol>
          </nav>
        ) : null}

        <article className="summary-paper" aria-label="Resumo em Markdown">
          <MarkdownRenderer content={summary.markdown} />
        </article>

        <footer className="summary-footer no-print">
          <span className="body-sm muted">
            Disciplina: <strong>{summary.subject_title}</strong> ·{" "}
            {summary.content_title}
          </span>
          <Link to={backToLessonUrl} className="btn btn--filled">
            ← Voltar para o vídeo e questões
          </Link>
        </footer>
      </div>
    </div>
  );
}
