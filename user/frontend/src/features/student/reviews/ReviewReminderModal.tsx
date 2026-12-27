import { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { reviewsApi } from "../../../shared/api/endpoints";
import type { DueReview } from "../../../shared/api/types";
import { CONTENT_TYPE_LABEL, errorMessage } from "../../../shared/lib/format";
import {
  FORGETTING_CURVE_STEPS,
  pickMotivationMessage,
} from "./motivation";

interface Props {
  open: boolean;
  userId: string;
  userName: string;
  reviews: DueReview[];
  onClose: () => void;
}

export function ReviewReminderModal({
  open,
  userId,
  userName,
  reviews,
  onClose,
}: Props) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [feedback, setFeedback] = useState<string | null>(null);

  const completeMutation = useMutation({
    mutationFn: (contentId: string) =>
      reviewsApi.complete({ user_id: userId, content_id: contentId }),
    onSuccess: (result) => {
      if (result.next_interval_label) {
        setFeedback(
          `Revisão concluída! Próximo lembrete em ${result.next_interval_label}.`,
        );
      } else {
        setFeedback(
          "Excelente! Você completou todo o ciclo de revisões deste conteúdo.",
        );
      }
      queryClient.invalidateQueries({ queryKey: ["due-reviews", userId] });
    },
  });

  useEffect(() => {
    if (!open) return;
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  if (!open || reviews.length === 0) return null;

  const firstName = userName.trim().split(/\s+/)[0] || "estudante";
  const todaySeed = `${userId}-${new Date().toISOString().slice(0, 10)}-${reviews[0].content_id}`;
  const motivation = pickMotivationMessage(todaySeed);

  function goToLesson(review: DueReview) {
    onClose();
    navigate(`/cursos/${review.course_id}/aulas/${review.content_id}`);
  }

  return (
    <div
      className="modal-backdrop"
      role="presentation"
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="review-modal-title"
      >
        <div className="modal__head">
          <div>
            <div className="eyebrow">Curva do esquecimento · Lembrete</div>
            <h2 id="review-modal-title" className="modal__title mt-8">
              Hora de revisar, {firstName}
            </h2>
          </div>
          <button
            type="button"
            className="btn btn--ghost btn--sm"
            aria-label="Fechar lembrete de revisão"
            onClick={onClose}
          >
            ✕
          </button>
        </div>

        <div className="review-motivation">
          <span className="eyebrow">Continue assim</span>
          <p>{motivation}</p>
        </div>

        {feedback ? <div className="notice">{feedback}</div> : null}
        {completeMutation.error ? (
          <div className="notice notice--error">
            {errorMessage(completeMutation.error)}
          </div>
        ) : null}

        <div className="review-list">
          {reviews.map((review) => {
            const completingThis =
              completeMutation.isPending &&
              completeMutation.variables === review.content_id;
            return (
              <article key={review.progress_id} className="review-card">
                <div className="row row--between wrap" style={{ gap: 8 }}>
                  <span className="badge">
                    <span className="dot" aria-hidden />
                    {review.review_step}ª revisão · {review.interval_label}
                  </span>
                  <span className="body-sm muted">
                    {review.course_title} · Semana {review.week_number}
                  </span>
                </div>

                <div className="review-card__subject">
                  Disciplina: <strong>{review.subject_title}</strong>
                </div>

                <h3 className="review-card__content">{review.content_title}</h3>

                <div className="review-card__meta">
                  <span className="badge badge--soft">
                    {CONTENT_TYPE_LABEL[review.content_type] ?? review.content_type}
                  </span>
                  <div
                    className="review-steps"
                    aria-label={`Etapa ${review.review_step} de ${review.total_steps}`}
                  >
                    {FORGETTING_CURVE_STEPS.map((label, idx) => {
                      const state =
                        idx < review.review_stage
                          ? "is-done"
                          : idx === review.review_stage
                            ? "is-current"
                            : "";
                      return (
                        <span key={label} className={`review-step ${state}`}>
                          {label}
                        </span>
                      );
                    })}
                  </div>
                </div>

                <div className="review-card__actions">
                  <button
                    type="button"
                    className="btn btn--clay btn--sm"
                    onClick={() => goToLesson(review)}
                  >
                    Revisar aula →
                  </button>
                  <button
                    type="button"
                    className="btn btn--filled btn--sm"
                    disabled={completingThis}
                    onClick={() => completeMutation.mutate(review.content_id)}
                  >
                    {completingThis ? "Registrando…" : "Já revisei"}
                  </button>
                </div>
              </article>
            );
          })}
        </div>

        <div className="modal__foot">
          <span className="body-sm muted">
            Ciclo de revisão: 1 dia → 7 dias → 1 mês
          </span>
          <button
            type="button"
            className="btn btn--ghost btn--sm"
            onClick={onClose}
          >
            Lembrar depois
          </button>
        </div>
      </div>
    </div>
  );
}
