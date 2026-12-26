import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { coursesApi, enrollmentsApi } from "../api";
import { ErrorNotice, EmptyState, Loading } from "../components/states";
import { errorMessage, useAsync } from "../hooks";
import { useSession } from "../session";
import type { Course, Enrollment } from "../types";

function Thumb({ course }: { course: Course }) {
  return (
    <div className="course-card__thumb">
      {course.thumbnail_url ? (
        <img src={course.thumbnail_url} alt="" />
      ) : (
        <span className="serif" style={{ letterSpacing: 0 }}>
          {course.title.slice(0, 22)}
        </span>
      )}
    </div>
  );
}

function statusLabel(status: Enrollment["status"]): string {
  if (status === "COMPLETED") return "Concluído";
  if (status === "CANCELLED") return "Cancelado";
  return "Em andamento";
}

export default function Home() {
  const { user } = useSession();
  const navigate = useNavigate();
  const location = useLocation();
  const [enrolling, setEnrolling] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const { data, loading, error, reload } = useAsync(
    async () => {
      const [courses, enrollments] = await Promise.all([
        coursesApi.list({ limit: 200 }),
        enrollmentsApi.list({ user_id: user!.id, limit: 200 }),
      ]);
      return { courses, enrollments };
    },
    [user!.id],
  );

  useEffect(() => {
    if (location.hash) {
      const el = document.getElementById(location.hash.slice(1));
      el?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [location.hash, loading]);

  if (loading && !data) return <Loading label="Abrindo seu caderno…" />;
  if (error && !data) {
    return (
      <div className="container section">
        <ErrorNotice message={error} onRetry={reload} />
      </div>
    );
  }

  const courses = data?.courses ?? [];
  const enrollments = data?.enrollments ?? [];
  const courseById = new Map(courses.map((course) => [course.id, course]));

  const activeEnrollments = enrollments.filter(
    (enrollment) =>
      enrollment.status !== "CANCELLED" && courseById.has(enrollment.course_id),
  );
  const enrolledCourseIds = new Set(
    activeEnrollments.map((enrollment) => enrollment.course_id),
  );
  const explore = courses.filter(
    (course) => course.is_active && !enrolledCourseIds.has(course.id),
  );

  const inProgress = activeEnrollments.filter(
    (enrollment) => enrollment.status === "ACTIVE",
  );
  const completed = activeEnrollments.filter(
    (enrollment) => enrollment.status === "COMPLETED",
  );

  const firstName = (user?.name ?? "").trim().split(/\s+/)[0] || "estudante";
  const continueTarget = inProgress[0] ?? activeEnrollments[0] ?? null;

  async function enroll(course: Course) {
    setEnrolling(course.id);
    setActionError(null);
    try {
      await enrollmentsApi.create({
        user_id: user!.id,
        course_id: course.id,
        status: "ACTIVE",
      });
      navigate(`/cursos/${course.id}`);
    } catch (err) {
      setActionError(errorMessage(err));
      setEnrolling(null);
    }
  }

  return (
    <>
      <section className="hero">
        <div className="container hero__grid">
          <div>
            <div className="eyebrow eyebrow--muted">Seu caderno de estudos</div>
            <h1 className="display mt-16">Olá, {firstName}.</h1>
          </div>
          <div className="hero__aside">
            <p>
              Retome uma aula, avance uma semana, teste o que aprendeu. A trilha
              mostra apenas o que você já viu e o próximo passo — sem pressa,
              sem excesso.
            </p>
            <div className="hero__meta">
              <div className="stat">
                <span className="stat__value">
                  {String(activeEnrollments.length).padStart(2, "0")}
                </span>
                <span className="stat__label">cursos seus</span>
              </div>
              <div className="stat">
                <span className="stat__value">
                  {String(completed.length).padStart(2, "0")}
                </span>
                <span className="stat__label">concluídos</span>
              </div>
              <div className="stat">
                <span className="stat__value">
                  {String(explore.length).padStart(2, "0")}
                </span>
                <span className="stat__label">para descobrir</span>
              </div>
            </div>
            <div className="mt-32">
              {continueTarget ? (
                <Link
                  to={`/cursos/${continueTarget.course_id}`}
                  className="btn btn--clay"
                >
                  Continuar estudando
                </Link>
              ) : explore.length > 0 ? (
                <a href="#explorar" className="btn btn--clay">
                  Explorar cursos
                </a>
              ) : null}
            </div>
          </div>
        </div>
      </section>

      <section className="section--tight" id="meus-cursos">
        <div className="container">
          <div className="row row--between wrap mb-24">
            <div>
              <div className="eyebrow eyebrow--muted">Em andamento</div>
              <h2 className="subheading mt-8">Seus cursos</h2>
            </div>
            {activeEnrollments.length > 0 ? (
              <span className="body-sm muted">
                {activeEnrollments.length}{" "}
                {activeEnrollments.length === 1 ? "curso" : "cursos"} no seu
                caderno
              </span>
            ) : null}
          </div>

          {actionError ? (
            <div className="notice notice--error mb-16">{actionError}</div>
          ) : null}

          {activeEnrollments.length === 0 ? (
            <EmptyState
              title="Seu caderno ainda está em branco"
              description="Escolha um curso abaixo e inscreva-se para começar a trilha."
            >
              <a href="#explorar" className="btn btn--outline">
                Ver cursos disponíveis
              </a>
            </EmptyState>
          ) : (
            <div className="course-grid">
              {activeEnrollments.map((enrollment) => {
                const course = courseById.get(enrollment.course_id);
                if (!course) return null;
                return (
                  <article key={enrollment.id} className="course-card">
                    <Thumb course={course} />
                    <div className="row wrap" style={{ gap: 8 }}>
                      <span className="badge">
                        <span
                          className={
                            enrollment.status === "COMPLETED"
                              ? "dot dot--done"
                              : "dot"
                          }
                          aria-hidden
                        />
                        {statusLabel(enrollment.status)}
                      </span>
                    </div>
                    <h3 className="course-card__title">{course.title}</h3>
                    <p className="course-card__desc">
                      {course.description ||
                        "Uma trilha de aulas organizada por semanas."}
                    </p>
                    <div className="course-card__foot">
                      <Link
                        to={`/cursos/${course.id}`}
                        className="link body-sm"
                      >
                        {enrollment.status === "COMPLETED"
                          ? "Revisar curso →"
                          : "Continuar →"}
                      </Link>
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </div>
      </section>

      <section className="section" id="explorar">
        <div className="container">
          <div className="row row--between wrap mb-24">
            <div>
              <div className="eyebrow eyebrow--muted">Explorar</div>
              <h2 className="subheading mt-8">Cursos disponíveis</h2>
            </div>
            <span className="body-sm muted">
              Inscreva-se para liberar a primeira aula
            </span>
          </div>

          {explore.length === 0 ? (
            <EmptyState
              title="Você já está em todos os cursos"
              description="Novos cursos aparecerão aqui quando forem publicados."
            />
          ) : (
            <div className="course-grid">
              {explore.map((course) => (
                <article key={course.id} className="course-card">
                  <Thumb course={course} />
                  <h3 className="course-card__title">{course.title}</h3>
                  <p className="course-card__desc">
                    {course.description ||
                      "Aulas, leituras e questões organizadas em semanas."}
                  </p>
                  <div className="course-card__foot">
                    <button
                      type="button"
                      className="btn btn--filled btn--sm"
                      disabled={enrolling === course.id}
                      onClick={() => void enroll(course)}
                    >
                      {enrolling === course.id
                        ? "Inscrevendo…"
                        : "Inscrever-se"}
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      </section>
    </>
  );
}
