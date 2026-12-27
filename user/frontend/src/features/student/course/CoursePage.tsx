import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  coursesApi,
  enrollmentsApi,
  progressApi,
  reviewsApi,
} from "../../../shared/api/endpoints";
import {
  EmptyState,
  ErrorNotice,
  Loading,
} from "../../../shared/components/States";
import { CONTENT_TYPE_LABEL, errorMessage } from "../../../shared/lib/format";
import { useSession } from "../../auth/session";
import { pickMotivationMessage } from "../reviews/motivation";
import { CourseEnrollGate } from "./CourseEnrollGate";
import { CourseTrail } from "./CourseTrail";
import { LessonMedia } from "./LessonMedia";
import { Quiz } from "./Quiz";
import { computeTrail } from "./trail";

export default function CoursePage() {
  const { courseId, contentId } = useParams<{
    courseId: string;
    contentId?: string;
  }>();
  const { user } = useSession();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [trailOpen, setTrailOpen] = useState(true);

  const trailQueryKey = ["course-trail", courseId, user!.id] as const;

  const { data: bundle, isLoading, error, refetch } = useQuery({
    queryKey: trailQueryKey,
    queryFn: () => coursesApi.getTrail(courseId!, user!.id),
  });

  const { data: dueReviews = [] } = useQuery({
    queryKey: ["due-reviews", user!.id],
    queryFn: () => reviewsApi.listDue(user!.id),
  });

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: trailQueryKey });
    queryClient.invalidateQueries({ queryKey: ["home", user!.id] });
    queryClient.invalidateQueries({ queryKey: ["due-reviews", user!.id] });
  };

  const enrollMutation = useMutation({
    mutationFn: () =>
      enrollmentsApi.create({
        user_id: user!.id,
        course_id: courseId!,
        status: "ACTIVE",
      }),
    onSuccess: invalidate,
  });

  const completeLessonMutation = useMutation({
    mutationFn: (id: string) =>
      progressApi.upsert({
        user_id: user!.id,
        content_id: id,
        is_completed: true,
      }),
    onSuccess: invalidate,
  });

  const completeWeekMutation = useMutation({
    mutationFn: (weekId: string) =>
      progressApi.completeWeek({ user_id: user!.id, week_id: weekId }),
    onSuccess: invalidate,
  });

  const completeReviewMutation = useMutation({
    mutationFn: (id: string) =>
      reviewsApi.complete({ user_id: user!.id, content_id: id }),
    onSuccess: invalidate,
  });

  const trail = bundle ? computeTrail(bundle, contentId) : null;
  const selected = trail?.selected ?? null;

  useEffect(() => {
    if (!bundle?.enrollment || !selected) return;
    if (contentId !== selected.content.id) {
      navigate(`/cursos/${courseId}/aulas/${selected.content.id}`, {
        replace: true,
      });
    }
  }, [bundle?.enrollment, selected, contentId, courseId, navigate]);

  if (isLoading && !bundle) return <Loading label="Montando a trilha…" />;
  if (error && !bundle) {
    return (
      <div className="container section">
        <ErrorNotice
          message={errorMessage(error)}
          onRetry={() => void refetch()}
        />
      </div>
    );
  }
  if (!bundle || !trail) return null;

  if (!bundle.enrollment) {
    return (
      <CourseEnrollGate
        course={bundle.course}
        enrolling={enrollMutation.isPending}
        error={enrollMutation.error ? errorMessage(enrollMutation.error) : null}
        onEnroll={() => enrollMutation.mutate()}
      />
    );
  }

  const mutating =
    completeLessonMutation.isPending ||
    completeWeekMutation.isPending ||
    completeReviewMutation.isPending;
  const actionError =
    completeLessonMutation.error ??
    completeWeekMutation.error ??
    completeReviewMutation.error;
  const selectedDone = selected
    ? trail.completedIds.has(selected.content.id)
    : false;
  const pendingReview = selected
    ? dueReviews.find((item) => item.content_id === selected.content.id) ?? null
    : null;

  return (
    <div className="container">
      <div className="row row--between wrap" style={{ paddingTop: 20 }}>
        <Link to="/" className="link body-sm">
          ← Meus cursos
        </Link>
        <div className="row wrap" style={{ gap: 12 }}>
          <span className="body-sm muted">
            {trail.completedCount} de {trail.totalCount}{" "}
            {trail.totalCount === 1 ? "aula concluída" : "aulas concluídas"}
          </span>
          <button
            type="button"
            className="btn btn--ghost btn--sm trail-toggle"
            aria-expanded={trailOpen}
            aria-controls="course-trail"
            onClick={() => setTrailOpen((open) => !open)}
          >
            <svg
              viewBox="0 0 16 16"
              width="16"
              height="16"
              aria-hidden
              focusable="false"
            >
              <path
                d="M2 4h12M2 8h12M2 12h12"
                stroke="currentColor"
                strokeWidth="1.5"
                strokeLinecap="round"
              />
            </svg>
            {trailOpen ? "Ocultar trilha" : "Mostrar trilha"}
          </button>
        </div>
      </div>

      <div className={`player${trailOpen ? "" : " player--trail-closed"}`}>
        <CourseTrail
          course={bundle.course}
          trail={trail}
          mutating={mutating}
          onCompleteWeek={(weekId) => completeWeekMutation.mutate(weekId)}
        />

        <div className="player__main">
          {selected ? (
            <>
              <div className="player__head">
                <div className="eyebrow eyebrow--muted">
                  Semana {selected.week.week_number} · {selected.subject.title}
                </div>
                <h1 className="player__title">{selected.content.title}</h1>
                <div className="row wrap" style={{ gap: 8 }}>
                  <span className="badge badge--soft">
                    {CONTENT_TYPE_LABEL[selected.content.content_type]}
                  </span>
                  <span className="badge">
                    <span
                      className={selectedDone ? "dot dot--done" : "dot"}
                      aria-hidden
                    />
                    {selectedDone ? "Aula concluída" : "Aula atual"}
                  </span>
                  {selected.content.summary_path ? (
                    <Link
                      to={`/cursos/${courseId}/aulas/${selected.content.id}/resumo`}
                      className="btn btn--outline btn--sm"
                    >
                      Ver resumo da aula
                    </Link>
                  ) : null}
                </div>
              </div>

              {pendingReview ? (
                <div className="review-banner" role="status">
                  <div>
                    <div className="eyebrow">
                      {pendingReview.review_step}ª revisão ·{" "}
                      {pendingReview.interval_label}
                    </div>
                    <p className="review-banner__text">
                      {pickMotivationMessage(pendingReview.content_id)}
                    </p>
                    <p className="body-sm muted mt-8">
                      Disciplina: <strong>{pendingReview.subject_title}</strong>{" "}
                      · Conteúdo: <strong>{pendingReview.content_title}</strong>
                    </p>
                  </div>
                  <button
                    type="button"
                    className="btn btn--clay btn--sm"
                    disabled={completeReviewMutation.isPending}
                    onClick={() =>
                      completeReviewMutation.mutate(pendingReview.content_id)
                    }
                  >
                    {completeReviewMutation.isPending
                      ? "Salvando…"
                      : "Concluir revisão"}
                  </button>
                </div>
              ) : null}

              <LessonMedia content={selected.content} />

              {selected.content.description &&
              selected.content.content_type !== "TEXT" ? (
                <p style={{ fontSize: 19, lineHeight: 1.5, maxWidth: "72ch" }}>
                  {selected.content.description}
                </p>
              ) : null}

              <div className="lesson-actions">
                <span className="lesson-note">
                  {selectedDone
                    ? "Você concluiu esta aula."
                    : "Ao concluir, a próxima aula da trilha é liberada."}
                </span>
                <div className="row wrap">
                  {!selectedDone ? (
                    <button
                      type="button"
                      className="btn btn--clay"
                      disabled={mutating}
                      onClick={() =>
                        completeLessonMutation.mutate(selected.content.id)
                      }
                    >
                      {mutating ? "Salvando…" : "Marcar aula como concluída"}
                    </button>
                  ) : trail.nextItem ? (
                    <Link
                      to={`/cursos/${courseId}/aulas/${trail.nextItem.content.id}`}
                      className="btn btn--filled"
                    >
                      Próxima aula →
                    </Link>
                  ) : trail.allDone ? (
                    <span className="badge">
                      <span className="dot dot--done" aria-hidden />
                      Todas as aulas concluídas
                    </span>
                  ) : null}
                </div>
              </div>

              {actionError ? (
                <ErrorNotice message={errorMessage(actionError)} />
              ) : null}

              {selected.content.summary_path ? (
                <div className="summary-callout">
                  <div>
                    <div className="eyebrow">Resumo da aula</div>
                    <p className="summary-callout__text">
                      Consulte o resumo de{" "}
                      <strong>{selected.content.title}</strong> ({selected.subject.title})
                      para revisar os pontos principais.
                    </p>
                  </div>
                  <Link
                    to={`/cursos/${courseId}/aulas/${selected.content.id}/resumo`}
                    className="btn btn--filled btn--sm"
                  >
                    Abrir resumo →
                  </Link>
                </div>
              ) : null}

              <Quiz content={selected.content} userId={user!.id} />
            </>
          ) : (
            <EmptyState
              title="Este curso ainda não tem aulas"
              description="Assim que uma aula for publicada, ela aparecerá aqui."
            />
          )}
        </div>
      </div>
    </div>
  );
}
