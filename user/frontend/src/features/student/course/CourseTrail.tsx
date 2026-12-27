import { Link } from "react-router-dom";
import type { Course } from "../../../shared/api/types";
import { CONTENT_TYPE_LABEL } from "../../../shared/lib/format";
import type { ComputedTrail } from "./trail";

interface Props {
  course: Course;
  trail: ComputedTrail;
  mutating: boolean;
  onCompleteWeek: (weekId: string) => void;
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
    hiddenCount,
    totalCount,
    selected,
    visibleGroups,
  } = trail;

  return (
    <aside id="course-trail" className="trail" aria-label="Trilha do curso">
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

      {visibleGroups.map((group) => (
        <div className="trail__week" key={group.week.id}>
          <div className="trail__week-head">
            <span className="trail__week-title">
              Semana {group.week.week_number} · {group.week.title}
            </span>
            {group.isDone ? (
              <span className="badge body-sm" aria-label="Semana concluída">
                ✓
              </span>
            ) : (
              <button
                type="button"
                className="btn btn--ghost btn--sm"
                disabled={mutating}
                onClick={() => onCompleteWeek(group.week.id)}
                title="Marcar todas as aulas da semana como concluídas"
              >
                Concluir semana
              </button>
            )}
          </div>

          {group.items.map((item) => {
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
                  {done ? "✓" : String(item.content.position + 1)}
                </span>
                <span className="lesson__text">
                  {item.content.title}
                  <span className="lesson__kind">
                    {CONTENT_TYPE_LABEL[item.content.content_type]}
                    {done ? " · concluída" : ""}
                  </span>
                </span>
              </Link>
            );
          })}
        </div>
      ))}

      {hiddenCount > 0 ? (
        <p className="lesson__locked">
          {hiddenCount}{" "}
          {hiddenCount === 1
            ? "aula ainda bloqueada"
            : "aulas ainda bloqueadas"}{" "}
          nas semanas seguintes — conclua a semana atual para liberá-las.
        </p>
      ) : null}

      {totalCount === 0 ? (
        <p className="lesson__locked">
          Nenhuma aula publicada neste curso ainda.
        </p>
      ) : null}
    </aside>
  );
}
