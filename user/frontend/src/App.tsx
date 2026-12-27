import { Link, Route, Routes } from "react-router-dom";
import AdminPage from "./features/admin/AdminPage";
import CourseEditorPage from "./features/admin/course-editor/CourseEditorPage";
import EntrarPage from "./features/auth/EntrarPage";
import HomePage from "./features/student/HomePage";
import CoursePage from "./features/student/course/CoursePage";
import SummaryPage from "./features/student/course/SummaryPage";
import { AdminLayout } from "./shared/components/AdminLayout";
import { StudentLayout } from "./shared/components/StudentLayout";

function NotFound() {
  return (
    <div className="app-shell">
      <main className="app-main" id="conteudo">
        <div className="container section text-center">
          <div className="eyebrow eyebrow--muted">404</div>
          <h1 className="display-serif mt-16">Página não encontrada</h1>
          <p className="muted mt-16">
            O endereço que você abriu não existe neste caderno.
          </p>
          <div className="mt-32">
            <Link to="/" className="btn btn--filled">
              Voltar ao início
            </Link>
          </div>
        </div>
      </main>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/entrar" element={<EntrarPage />} />

      <Route element={<StudentLayout />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/cursos/:courseId" element={<CoursePage />} />
        <Route path="/cursos/:courseId/aulas/:contentId" element={<CoursePage />} />
        <Route
          path="/cursos/:courseId/aulas/:contentId/resumo"
          element={<SummaryPage />}
        />
        <Route path="/aulas/:contentId/resumo" element={<SummaryPage />} />
      </Route>

      {/* Área de gestão — alcançável apenas por esta URL, sem atalho no app. */}
      <Route path="/gestao" element={<AdminLayout />}>
        <Route index element={<AdminPage />} />
        <Route path="cursos/:courseId" element={<CourseEditorPage />} />
      </Route>

      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
