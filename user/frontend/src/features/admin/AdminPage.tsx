import { useSearchParams } from "react-router-dom";
import { CoursesTab } from "./CoursesTab";
import { UsersTab } from "./UsersTab";

export default function AdminPage() {
  const [params, setParams] = useSearchParams();
  const tab = params.get("aba") === "cursos" ? "cursos" : "pessoas";

  return (
    <section className="section--tight">
      <div className="container">
        <div className="eyebrow eyebrow--muted">Área de gestão</div>
        <h1
          className="display-serif mt-16"
          style={{ fontSize: "clamp(34px, 4.5vw, 52px)" }}
        >
          Pessoas e cursos
        </h1>
        <p className="body-sm muted mt-16" style={{ maxWidth: "64ch" }}>
          Esta área existe somente nesta URL e não possui atalho no app do
          aluno. Aqui você gerencia contas e a estrutura completa dos cursos:
          semanas, disciplinas, aulas, questões e alternativas.
        </p>

        <div className="tabs mt-32" role="tablist">
          <button
            type="button"
            role="tab"
            aria-selected={tab === "pessoas"}
            className={`tab${tab === "pessoas" ? " is-active" : ""}`}
            onClick={() => setParams({ aba: "pessoas" })}
          >
            Pessoas
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={tab === "cursos"}
            className={`tab${tab === "cursos" ? " is-active" : ""}`}
            onClick={() => setParams({ aba: "cursos" })}
          >
            Cursos
          </button>
        </div>

        <div className="mt-32">
          {tab === "pessoas" ? <UsersTab /> : <CoursesTab />}
        </div>
      </div>
    </section>
  );
}
