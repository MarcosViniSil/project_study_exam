import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  CONTENT_TYPE_LABEL,
  contentsApi,
  coursesApi,
  enrollmentsApi,
  progressApi,
  subjectsApi,
  weeksApi,
} from "../api";
import { LessonMedia } from "../components/LessonMedia";
import { Quiz } from "../components/Quiz";
import { EmptyState, ErrorNotice, Loading } from "../components/states";
import { errorMessage, useAsync } from "../hooks";
import { useSession } from "../session";
import type { Content, Course, Enrollment, Subject, Week } from "../types";

interface LessonItem {
  content: Content;
  week: Week;
  subject: Subject;
}

interface Bundle {
  course: Course;
  enrollment: Enrollment | null;
  items: LessonItem[];
  completed: Set<string>;
}

export default function Curso() {
  const { courseId, contentId } = useParams<{
    courseId: string;
    contentId?: string;
  }>();
  const { user } = useSession();
  const navigate = useNavigate();

  const { data: bundle, loading, error, reload } = useAsync<Bundle>(
    async () => {
      const course = await coursesApi.get(courseId!);
      const enrollments = await enrollmentsApi.list({
        user_id: user!.id,
        course_id: courseId,
        limit: 200,
      });
      const enrollment =
        enrollments.find((item) => item.status !== "CANCELLED") ?? null;

      if (!enrollment) {
        return {
          course,
          enrollment: null,
          items: [],
          completed: new Set<string>(),
        };
      }

      const weeks = (
        await weeksApi.list({ course_id: courseId, limit: 200 })
      ).sort((a, b) => a.week_number - b.week_number);

      const trees = await Promise.all(
        weeks.map(async (week) => {
          const subjects = (
            await subjectsApi.list({ week_id: week.id, limit: 200 })
          ).sort((a, b) => a.position - b.position);
          const subjectTrees = await Promise.all(
            subjects.map(async (subject) => {
              const contents = (
                await contentsApi.list({
                  subject_id: subject.id,
                  is_active: true,
                  limit: 200,
                })
              ).sort((a, b) => a.position - b.position);
              return { subject, contents };
            }),
          );
          return { week, subjectTrees };
        }),
      );

      const items: LessonItem[] = trees.flatMap(({ week, subjectTrees }) =>
        subjectTrees.flatMap(({ subject, contents }) =>
          contents.map((content) => ({ content, week, subject })),
        ),
      );

      const progress = await progressApi.list({
        user_id: user!.id,
        limit: 200,
      });
      const completed = new Set<string>(
        progress
          .filter((entry) => entry.is_completed)
          .map((entry) => entry.content_id),
      );

      return { course, enrollment, items, completed };
    },
    [courseId, user!.id],
  );

  const [mutating, setMutating] = useState(false);
  const [enrolling, setEnrolling] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [trailOpen, setTrailOpen] = useState(true);

  const course = bundle?.course ?? null;
  const items = bundle?.items ?? [];
  const completedIds = bundle?.completed ?? new Set<string>();
  const enrollment = bundle?.enrollment ?? null;

  const completedItems = items.filter((item) =>
    completedIds.has(item.content.id),
  );

  // Semanas na ordem da trilha.
  const orderedWeeks: Week[] = [];
  for (const item of items) {
    if (!orderedWeeks.some((week) => week.id === item.week.id)) {
      orderedWeeks.push(item.week);
    }
  }

  const weekIsDone = (weekId: string) => {
    const weekItems = items.filter((item) => item.week.id === weekId);
    return (
      weekItems.length > 0 &&
      weekItems.every((item) => completedIds.has(item.content.id))
    );
  };

  // A semana atual é a primeira ainda não concluída. Todas as aulas da
  // semana atual (e das anteriores) ficam liberadas; as semanas posteriores
  // só aparecem quando a atual é concluída por inteiro.
  const firstOpenWeek = orderedWeeks.findIndex(
    (week) => !weekIsDone(week.id),
  );
  const currentWeekIndex =
    firstOpenWeek === -1 ? orderedWeeks.length - 1 : firstOpenWeek;
  const visibleWeekIds = new Set(
    orderedWeeks.slice(0, currentWeekIndex + 1).map((week) => week.id),
  );

  const nextItem =
    items.find((item) => !completedIds.has(item.content.id)) ?? null;
  const visibleItems = items.filter((item) =>
    visibleWeekIds.has(item.week.id),
  );
  const hiddenCount = items.length - visibleItems.length;
  const allDone = items.length > 0 && nextItem === null;
  const progressPct = items.length
    ? Math.round((completedItems.length / items.length) * 100)
    : 0;

  const requested =
    contentId != null
      ? items.find(
          (item) =>
            item.content.id === contentId &&
            visibleWeekIds.has(item.week.id),
        ) ?? null
      : null;
  const fallback =
    nextItem ?? completedItems[completedItems.length - 1] ?? items[0] ?? null;
  const selected = requested ?? fallback;

  useEffect(() => {
    if (!bundle) return;
    if (!selected) return;
    const canonical = `/cursos/${courseId}/aulas/${selected.content.id}`;
    if (contentId !== selected.content.id) {
      navigate(canonical, { replace: true });
    }
  }, [bundle, selected, contentId, courseId, navigate]);

  async function maybeCompleteEnrollment(doneIds: Set<string>) {
    if (!enrollment || enrollment.status === "COMPLETED") return;
    if (items.length === 0) return;
    const allComplete = items.every((item) =>
      doneIds.has(item.content.id),
    );
    if (!allComplete) return;
    try {
      await enrollmentsApi.update(enrollment.id, { status: "COMPLETED" });
    } catch {
      /* best effort — progress is still saved */
    }
  }

  async function completeContent(id: string) {
    setMutating(true);
    setActionError(null);
    try {
      await progressApi.upsert({
        user_id: user!.id,
        content_id: id,
        is_completed: true,
      });
      const done = new Set(completedIds);
      done.add(id);
      await maybeCompleteEnrollment(done);
      reload();
    } catch (err) {
      setActionError(errorMessage(err));
    } finally {
      setMutating(false);
    }
  }

  async function completeWeek(weekId: string) {
    const pending = items.filter(
      (item) => item.week.id === weekId && !completedIds.has(item.content.id),
    );
    if (pending.length === 0) return;
    setMutating(true);
    setActionError(null);
    try {
      await Promise.all(
        pending.map((item) =>
          progressApi.upsert({
            user_id: user!.id,
            content_id: item.content.id,
            is_completed: true,
          }),
        ),
      );
      const done = new Set(completedIds);
      pending.forEach((item) => done.add(item.content.id));
      await maybeCompleteEnrollment(done);
      reload();
    } catch (err) {
      setActionError(errorMessage(err));
    } finally {
      setMutating(false);
    }
  }

  async function handleEnroll() {
    setEnrolling(true);
    setActionError(null);
    try {
      await enrollmentsApi.create({
        user_id: user!.id,
        course_id: courseId!,
        status: "ACTIVE",
      });
      reload();
    } catch (err) {
      setActionError(errorMessage(err));
    } finally {
      setEnrolling(false);
    }
  }

  if (loading && !bundle) return <Loading label="Montando a trilha…" />;

  if (error && !bundle) {
    return (
      <div className="container section">
        <ErrorNotice message={error} onRetry={reload} />
      </div>
    );
  }

  if (!bundle || !course) return null;

  if (!enrollment) {
    return (
      <section className="section">
        <div className="container">
          <Link to="/" className="link body-sm">
            ← Meus cursos
          </Link>
          <div className="card card--feature mt-24" style={{ padding: 48 }}>
            <div className="eyebrow">Curso</div>
            <h1
              className="display-serif mt-16"
              style={{ fontSize: "clamp(34px, 5vw, 52px)" }}
            >
              {course.title}
            </h1>
            <p
              className="mt-24"
              style={{ fontSize: 20, lineHeight: 1.5, maxWidth: "62ch" }}
            >
              {course.description ||
                "Uma trilha de aulas organizada por semanas. Inscreva-se para liberar a primeira aula e começar."}
            </p>
            {actionError ? (
              <div className="notice notice--error mt-24">{actionError}</div>
            ) : null}
            <div className="mt-32">
              <button
                type="button"
                className="btn btn--clay"
                disabled={enrolling}
                onClick={() => void handleEnroll()}
              >
                {enrolling ? "Inscrevendo…" : "Inscrever-se neste curso"}
              </button>
            </div>
          </div>
        </div>
      </section>
    );
  }

  const groups: { week: Week; items: LessonItem[] }[] = [];
  for (const item of visibleItems) {
    let group = groups.find((entry) => entry.week.id === item.week.id);
    if (!group) {
      group = { week: item.week, items: [] };
      groups.push(group);
    }
    group.items.push(item);
  }

  return (
    <div className="container">
      <div
        className="row row--between wrap"
        style={{ paddingTop: 20 }}
      >
        <Link to="/" className="link body-sm">
          ← Meus cursos
        </Link>
        <div className="row wrap" style={{ gap: 12 }}>
          <span className="body-sm muted">
            {completedItems.length} de {items.length}{" "}
            {items.length === 1 ? "aula concluída" : "aulas concluídas"}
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
        <aside
          id="course-trail"
          className="trail"
          aria-label="Trilha do curso"
        >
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
            <div
              className="progress__fill"
              style={{ width: `${progressPct}%` }}
            />
          </div>

          {groups.map((group) => {
            const weekContents = items.filter(
              (item) => item.week.id === group.week.id,
            );
            const weekDone =
              weekContents.length > 0 &&
              weekContents.every((item) =>
                completedIds.has(item.content.id),
              );
            return (
              <div className="trail__week" key={group.week.id}>
                <div className="trail__week-head">
                  <span className="trail__week-title">
                    Semana {group.week.week_number} · {group.week.title}
                  </span>
                  {weekDone ? (
                    <span className="badge body-sm" aria-label="Semana concluída">
                      ✓
                    </span>
                  ) : (
                    <button
                      type="button"
                      className="btn btn--ghost btn--sm"
                      disabled={mutating}
                      onClick={() => void completeWeek(group.week.id)}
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
                      to={`/cursos/${courseId}/aulas/${item.content.id}`}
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
            );
          })}

          {hiddenCount > 0 ? (
            <p className="lesson__locked">
              {hiddenCount}{" "}
              {hiddenCount === 1 ? "aula ainda bloqueada" : "aulas ainda bloqueadas"}{" "}
              nas semanas seguintes — conclua a semana atual para liberá-las.
            </p>
          ) : null}

          {items.length === 0 ? (
            <p className="lesson__locked">
              Nenhuma aula publicada neste curso ainda.
            </p>
          ) : null}
        </aside>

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
                  {completedIds.has(selected.content.id) ? (
                    <span className="badge">
                      <span className="dot dot--done" aria-hidden />
                      Aula concluída
                    </span>
                  ) : (
                    <span className="badge">
                      <span className="dot" aria-hidden />
                      Aula atual
                    </span>
                  )}
                </div>
              </div>

              <LessonMedia content={selected.content} />

              {selected.content.description &&
              selected.content.content_type !== "TEXT" ? (
                <p
                  style={{
                    fontSize: 19,
                    lineHeight: 1.5,
                    maxWidth: "72ch",
                  }}
                >
                  {selected.content.description}
                </p>
              ) : null}

              <div className="lesson-actions">
                <span className="lesson-note">
                  {completedIds.has(selected.content.id)
                    ? "Você concluiu esta aula."
                    : "Ao concluir, a próxima aula da trilha é liberada."}
                </span>
                <div className="row wrap">
                  {!completedIds.has(selected.content.id) ? (
                    <button
                      type="button"
                      className="btn btn--clay"
                      disabled={mutating}
                      onClick={() =>
                        void completeContent(selected.content.id)
                      }
                    >
                      {mutating
                        ? "Salvando…"
                        : "Marcar aula como concluída"}
                    </button>
                  ) : nextItem ? (
                    <Link
                      to={`/cursos/${courseId}/aulas/${nextItem.content.id}`}
                      className="btn btn--filled"
                    >
                      Próxima aula →
                    </Link>
                  ) : allDone ? (
                    <span className="badge">
                      <span className="dot dot--done" aria-hidden />
                      Todas as aulas concluídas
                    </span>
                  ) : null}
                </div>
              </div>

              {actionError ? <ErrorNotice message={actionError} /> : null}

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
