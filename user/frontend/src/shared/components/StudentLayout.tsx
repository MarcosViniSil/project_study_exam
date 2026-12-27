import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, NavLink, Navigate, Outlet, useNavigate } from "react-router-dom";
import { useSession } from "../../features/auth/session";
import { ReviewReminderModal } from "../../features/student/reviews/ReviewReminderModal";
import {
  dismissReviewForSession,
  isReviewDismissedThisSession,
} from "../../features/student/reviews/motivation";
import { reviewsApi } from "../api/endpoints";
import { initials } from "../lib/format";

function Footer() {
  const { signOut } = useSession();
  const navigate = useNavigate();
  return (
    <footer className="site-footer">
      <div className="site-footer__inner">
        <div>
          <div className="footer__brand">Study Sister</div>
          <p className="footer__tagline">
            Um caderno de estudos para ler com calma, uma semana de cada vez.
          </p>
        </div>
        <div className="footer__col">
          <h4>Estudar</h4>
          <Link to="/">Meus cursos</Link>
          <Link to="/#explorar">Explorar cursos</Link>
        </div>
        <div className="footer__col">
          <h4>Conta</h4>
          <a
            href="#"
            onClick={(event) => {
              event.preventDefault();
              signOut();
              navigate("/entrar");
            }}
          >
            Sair
          </a>
        </div>
        <div className="footer__col">
          <h4>Sobre</h4>
          <p
            style={{
              fontFamily: "var(--sans)",
              fontSize: 12,
              color: "var(--cloud-medium)",
              lineHeight: 1.5,
            }}
          >
            Aulas, leituras e questões organizadas em semanas. Seu progresso
            revela o próximo passo.
          </p>
        </div>
      </div>
      <div className="site-footer__base">
        <span>© {new Date().getFullYear()} Study Sister</span>
        <span>Feito para estudar no próprio ritmo.</span>
      </div>
    </footer>
  );
}

export function StudentLayout() {
  const { user, signOut } = useSession();
  const navigate = useNavigate();
  const [modalOpen, setModalOpen] = useState(false);

  const { data: dueReviews = [] } = useQuery({
    queryKey: ["due-reviews", user?.id],
    queryFn: () => reviewsApi.listDue(user!.id),
    enabled: Boolean(user?.id),
  });

  useEffect(() => {
    if (!user) return;
    if (dueReviews.length > 0 && !isReviewDismissedThisSession(user.id)) {
      setModalOpen(true);
    } else if (dueReviews.length === 0) {
      setModalOpen(false);
    }
  }, [user, dueReviews.length]);

  if (!user) {
    return <Navigate to="/entrar" replace />;
  }

  function handleCloseModal() {
    dismissReviewForSession(user!.id);
    setModalOpen(false);
  }

  return (
    <div className="app-shell">
      <header className="site-header">
        <div className="container nav">
          <Link to="/" className="brand" aria-label="Study Sister — início">
            <span className="brand__mark" aria-hidden>
              SS
            </span>
            Study Sister
          </Link>

          <nav className="nav__links" aria-label="Navegação principal">
            <NavLink
              to="/"
              end
              className={({ isActive }) =>
                `nav__link${isActive ? " is-active" : ""}`
              }
            >
              Meus cursos
            </NavLink>
            <Link to="/#explorar" className="nav__link">
              Explorar
            </Link>
          </nav>

          <div className="nav__aside">
            {dueReviews.length > 0 ? (
              <button
                type="button"
                className="btn btn--outline btn--sm review-pill"
                onClick={() => setModalOpen(true)}
                title="Abrir lembretes de revisão"
              >
                <span className="dot" aria-hidden />
                Revisões ({dueReviews.length})
              </button>
            ) : null}
            <span className="avatar" aria-hidden>
              {initials(user.name)}
            </span>
            <span className="nav__user">{user.name}</span>
            <button
              type="button"
              className="btn btn--ghost btn--sm"
              onClick={() => {
                signOut();
                navigate("/entrar");
              }}
            >
              Sair
            </button>
          </div>
        </div>
      </header>

      <main className="app-main" id="conteudo">
        <Outlet />
      </main>

      <ReviewReminderModal
        open={modalOpen}
        userId={user.id}
        userName={user.name}
        reviews={dueReviews}
        onClose={handleCloseModal}
      />

      <Footer />
    </div>
  );
}
