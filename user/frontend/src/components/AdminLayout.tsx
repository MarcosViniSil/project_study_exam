import { Link, NavLink, Outlet } from "react-router-dom";

export function AdminLayout() {
  return (
    <div className="app-shell">
      <header className="site-header">
        <div className="container nav">
          <Link to="/gestao" className="brand" aria-label="Study Sister — gestão">
            <span className="brand__mark" aria-hidden>
              SS
            </span>
            Study Sister · Gestão
          </Link>

          <nav className="nav__links" aria-label="Navegação de gestão">
            <NavLink
              to="/gestao?aba=pessoas"
              className={({ isActive }) =>
                `nav__link${isActive ? " is-active" : ""}`
              }
            >
              Pessoas
            </NavLink>
            <NavLink
              to="/gestao?aba=cursos"
              className={({ isActive }) =>
                `nav__link${isActive ? " is-active" : ""}`
              }
            >
              Cursos
            </NavLink>
          </nav>

          <div className="nav__aside">
            <Link to="/" className="nav__link">
              App do aluno →
            </Link>
          </div>
        </div>
      </header>

      <main className="app-main" id="conteudo">
        <Outlet />
      </main>

      <footer className="site-footer">
        <div className="site-footer__base" style={{ borderTop: 0 }}>
          <span>Study Sister · Área de gestão</span>
          <span>Esta área não é vinculada ao app do aluno.</span>
        </div>
      </footer>
    </div>
  );
}
