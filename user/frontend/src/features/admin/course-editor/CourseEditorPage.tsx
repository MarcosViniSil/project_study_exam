import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { coursesApi } from "../../../shared/api/endpoints";
import { ErrorNotice, Loading } from "../../../shared/components/States";
import { errorMessage } from "../../../shared/lib/format";
import { WeeksSection } from "./WeeksSection";

export default function CourseEditorPage() {
  const { courseId } = useParams<{ courseId: string }>();
  const { data: course, isLoading, error, refetch } = useQuery({
    queryKey: ["course", courseId],
    queryFn: () => coursesApi.get(courseId!),
  });

  return (
    <section className="section--tight">
      <div className="container">
        <Link to="/gestao?aba=cursos" className="link body-sm">
          ← Cursos
        </Link>

        {isLoading && !course ? (
          <Loading label="Carregando curso…" />
        ) : error && !course ? (
          <div className="mt-16">
            <ErrorNotice
              message={errorMessage(error)}
              onRetry={() => void refetch()}
            />
          </div>
        ) : !course ? null : (
          <>
            <header className="mt-16">
              <div className="eyebrow eyebrow--muted">Estrutura do curso</div>
              <h1
                className="display-serif mt-8"
                style={{ fontSize: "clamp(30px, 4vw, 46px)" }}
              >
                {course.title}
              </h1>
              <div className="row wrap mt-16">
                <span className="badge">
                  <span
                    className={`dot${course.is_active ? "" : " dot--muted"}`}
                    aria-hidden
                  />
                  {course.is_active ? "Publicado" : "Rascunho"}
                </span>
                <span className="body-sm muted">
                  Semanas → disciplinas → aulas → questões → alternativas
                </span>
              </div>
            </header>

            <div className="mt-32">
              <WeeksSection courseId={courseId!} />
            </div>
          </>
        )}
      </div>
    </section>
  );
}
