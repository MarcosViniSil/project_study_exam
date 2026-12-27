import { Link } from "react-router-dom";
import type { Course } from "../../../shared/api/types";

interface Props {
  course: Course;
  enrolling: boolean;
  error: string | null;
  onEnroll: () => void;
}

export function CourseEnrollGate({ course, enrolling, error, onEnroll }: Props) {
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
          {error ? <div className="notice notice--error mt-24">{error}</div> : null}
          <div className="mt-32">
            <button
              type="button"
              className="btn btn--clay"
              disabled={enrolling}
              onClick={onEnroll}
            >
              {enrolling ? "Inscrevendo…" : "Inscrever-se neste curso"}
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}
