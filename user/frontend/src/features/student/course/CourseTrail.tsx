import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import type { Course } from "../../../shared/api/types";
import { CONTENT_TYPE_LABEL } from "../../../shared/lib/format";
import type { ComputedTrail, TrailWeekGroup } from "./trail";

interface Props {
  course: Course;
  trail: ComputedTrail;
  mutating: boolean;
  onCompleteWeek: (weekId: string) => void;
}

function weekStatusLabel(group: TrailWeekGroup): string {
  if (group.isDone) return "Concluída";
  if (group.isLocked) return "Pendente";
  return `${group.completedCount}/${group.items.length}`;
}

export function CourseTrail({
  course,
  trail,
  mutating,
  onCompleteWeek,
}: Props) {
  const {
    completedIds,
    progressPct,
    allDone,
    totalCount,
    selected,
    allGroups,
  } = trail;

  const activeWeekId = selected?.week.id ?? null;

  // Keep only the current lesson's week open by default; completed and pending
  // weeks start collapsed to keep the sidebar focused.
  const [openWeeks, setOpenWeeks] = useState<Record<string, boolean>>(() =>
    activeWeekId ? { [activeWeekId]: true } : {},
  );

  useEffect(() => {
    if (!activeWeekId) return;
    setOpenWeeks({ [activeWeekId]: true });
  }, [activeWeekId, course.id]);

  function toggleWeek(weekId: string) {
    setOpenWeeks((prev) => ({
      ...prev,
      [weekId]: !prev[weekId],
    }));
  }

  return (
    <aside id="course-trail" className="trail" aria-label="Trilha do curso">
      <div className="trail__top">
        <div className="trail__heading">
          <div>
            <div className="eyebrow eyebrow--muted">Trilha</div>
            <div className="serif" style={{ fontSize: 18, marginTop: 4 }}>
              {course.title}
            </div>
          </div>
          {allDone ? (
            <span className="badge">
              <span className="dot dot--done" aria-hidden />
              Completo
            </span>
          ) : null}
        </div>

        <div className="progress" aria-hidden>
          <div className="progress__fill" style={{ width: `${progressPct}%` }} />
        </div>
      </div>

      <div className="trail__list">
        {allGroups.map((group) => {
          const isOpen = Boolean(openWeeks[group.week.id]);
          const isActiveWeek = activeWeekId === group.week.id;
          const panelId = `trail-week-panel-${group.week.id}`;

          return (
            <section
              className={`trail__week${isOpen ? " is-open" : ""}${
                isActiveWeek ? " is-current" : ""
              }${group.isLocked ? " is-locked" : ""}`}
              key={group.week.id}
            >
              <button
                type="button"
                className="trail__week-toggle"
                aria-expanded={isOpen}
                aria-controls={panelId}
                onClick={() => toggleWeek(group.week.id)}
              >
                <span className="trail__week-info">
                  <span className="trail__week-eyebrow">
                    Semana {group.week.week_number}
                  </span>
                  <span className="trail__week-name">{group.week.title}</span>
                </span>
                <span className="trail__week-right">
                  <span
                    className={`trail__week-pill trail__week-pill--${group.status}`}
                  >
                    {group.isDone ? "✓ " : ""}
                    {weekStatusLabel(group)}
                  </span>
                  <svg
                    className="trail__chevron"
                    viewBox="0 0 16 16"
                    width="14"
                    height="14"
                    aria-hidden
                    focusable="false"
                  >
                    <path
                      d="M4 6l4 4 4-4"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1.6"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                  </svg>
                </span>
              </button>

              {isOpen ? (
                <div id={panelId} className="trail__week-body">
                  {!group.isDone && !group.isLocked ? (
                    <div className="trail__week-actions">
                      <span className="body-sm muted" style={{ fontSize: 12 }}>
                        {group.completedCount} de {group.items.length} concluídas
                      </span>
                      <button
                        type="button"
                        className="btn btn--ghost btn--sm"
                        disabled={mutating}
                        onClick={() => onCompleteWeek(group.week.id)}
                        title="Marcar todas as aulas da semana como concluídas"
                      >
                        Concluir semana
                      </button>
                    </div>
                  ) : null}

                  {group.isLocked ? (
                    <>
                      <p className="trail__week-lock-note">
                        Conclua a semana anterior para liberar estas aulas.
                      </p>
                      {group.items.map((item, idx) => (
                        <div
                          key={item.content.id}
                          className="lesson lesson--disabled"
                          aria-disabled="true"
                        >
                          <span className="lesson__index" aria-hidden>
                            {idx + 1}
                          </span>
                          <span className="lesson__text">
                            {item.content.title}
                            <span className="lesson__kind">
                              {item.subject.title} ·{" "}
                              {CONTENT_TYPE_LABEL[item.content.content_type]}
                            </span>
                          </span>
                        </div>
                      ))}
                    </>
                  ) : (
                    group.items.map((item, idx) => {
                      const done = completedIds.has(item.content.id);
                      const current = selected?.content.id === item.content.id;
                      return (
                        <Link
                          key={item.content.id}
                          to={`/cursos/${course.id}/aulas/${item.content.id}`}
                          className={`lesson${done ? " lesson--done" : ""}${
                            current ? " lesson--current" : ""
                          }`}
                          aria-current={current ? "page" : undefined}
                        >
                          <span className="lesson__index" aria-hidden>
                            {done ? "✓" : String(idx + 1)}
                          </span>
                          <span className="lesson__text">
                            {item.content.title}
                            <span className="lesson__kind">
                              {item.subject.title} ·{" "}
                              {CONTENT_TYPE_LABEL[item.content.content_type]}
                              {done ? " · concluída" : ""}
                            </span>
                          </span>
                        </Link>
                      );
                    })
                  )}
                </div>
              ) : null}
            </section>
          );
        })}

        {totalCount === 0 ? (
          <p className="lesson__locked">
            Nenhuma aula publicada neste curso ainda.
          </p>
        ) : null}
      </div>
    </aside>
  );
}
