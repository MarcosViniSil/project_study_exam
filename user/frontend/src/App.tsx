import { Link, Route, Routes } from "react-router-dom";
import { AdminLayout } from "./components/AdminLayout";
import { StudentLayout } from "./components/StudentLayout";
import Curso from "./pages/Curso";
import Entrar from "./pages/Entrar";
import Gestao from "./pages/Gestao";
import GestaoCurso from "./pages/GestaoCurso";
import Home from "./pages/Home";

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
      <Route path="/entrar" element={<Entrar />} />

      <Route element={<StudentLayout />}>
        <Route path="/" element={<Home />} />
        <Route path="/cursos/:courseId" element={<Curso />} />
        <Route path="/cursos/:courseId/aulas/:contentId" element={<Curso />} />
      </Route>

      {/* Área de gestão — alcançável apenas por esta URL, sem atalho no app. */}
      <Route path="/gestao" element={<AdminLayout />}>
        <Route index element={<Gestao />} />
        <Route path="cursos/:courseId" element={<GestaoCurso />} />
      </Route>

      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
