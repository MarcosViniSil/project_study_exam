import { useEffect } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { coursesApi, enrollmentsApi } from "../../shared/api/endpoints";
import type { Course } from "../../shared/api/types";
import { EmptyState, ErrorNotice, Loading } from "../../shared/components/States";
import { enrollmentStatusLabel, errorMessage } from "../../shared/lib/format";
import { useSession } from "../auth/session";

function CourseThumb({ course }: { course: Course }) {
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

export default function HomePage() {
  const { user } = useSession();
  const navigate = useNavigate();
  const location = useLocation();
  const queryClient = useQueryClient();

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["home", user!.id],
    queryFn: async () => {
      const [courses, enrollments] = await Promise.all([
        coursesApi.list({ limit: 200 }),
        enrollmentsApi.list({ user_id: user!.id, limit: 200 }),
      ]);
      return { courses, enrollments };
    },
  });

  const enrollMutation = useMutation({
    mutationFn: (courseId: string) =>
      enrollmentsApi.create({
        user_id: user!.id,
        course_id: courseId,
        status: "ACTIVE",
      }),
    onSuccess: (_data, courseId) => {
      queryClient.invalidateQueries({ queryKey: ["home", user!.id] });
      navigate(`/cursos/${courseId}`);
    },
  });

  useEffect(() => {
    if (location.hash) {
      const el = document.getElementById(location.hash.slice(1));
      el?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [location.hash, isLoading]);

  if (isLoading && !data) return <Loading label="Abrindo seu caderno…" />;
  if (error && !data) {
    return (
      <div className="container section">
        <ErrorNotice
          message={errorMessage(error)}
          onRetry={() => void refetch()}
        />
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
  const inProgress = activeEnrollments.filter((e) => e.status === "ACTIVE");
  const completed = activeEnrollments.filter((e) => e.status === "COMPLETED");

  const firstName = (user?.name ?? "").trim().split(/\s+/)[0] || "estudante";
  const continueTarget = inProgress[0] ?? activeEnrollments[0] ?? null;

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

          {enrollMutation.error ? (
            <div className="notice notice--error mb-16">
              {errorMessage(enrollMutation.error)}
            </div>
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
                    <CourseThumb course={course} />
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
                        {enrollmentStatusLabel(enrollment.status)}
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
              {explore.map((course) => {
                const enrollingThis =
                  enrollMutation.isPending &&
                  enrollMutation.variables === course.id;
                return (
                  <article key={course.id} className="course-card">
                    <CourseThumb course={course} />
                    <h3 className="course-card__title">{course.title}</h3>
                    <p className="course-card__desc">
                      {course.description ||
                        "Aulas, leituras e questões organizadas em semanas."}
                    </p>
                    <div className="course-card__foot">
                      <button
                        type="button"
                        className="btn btn--filled btn--sm"
                        disabled={enrollingThis}
                        onClick={() => enrollMutation.mutate(course.id)}
                      >
                        {enrollingThis ? "Inscrevendo…" : "Inscrever-se"}
                      </button>
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </div>
      </section>
    </>
  );
}
