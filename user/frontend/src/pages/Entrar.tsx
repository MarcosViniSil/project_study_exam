import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { usersApi } from "../api";
import { errorMessage, initials, useAsync } from "../hooks";
import { useSession } from "../session";

export default function Entrar() {
  const { user, signIn } = useSession();
  const navigate = useNavigate();

  const { data, loading, error, reload } = useAsync(
    () => usersApi.list({ limit: 200 }),
    [],
  );

  const [mode, setMode] = useState<"select" | "create">("select");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  if (user) {
    return <Navigate to="/" replace />;
  }

  const users = data ?? [];
  const showCreate = mode === "create" || (!loading && users.length === 0);

  async function handleCreate(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setFormError(null);
    try {
      const created = await usersApi.create({
        name: name.trim(),
        email: email.trim(),
        password,
      });
      signIn(created);
      navigate("/", { replace: true });
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="auth">
      <aside className="auth__aside">
        <Link to="/entrar" className="brand">
          <span className="brand__mark" aria-hidden>
            SS
          </span>
          Study Sister
        </Link>

        <div className="auth__feature">
          <div className="eyebrow">Caderno de estudos</div>
          <h1 className="display-serif" style={{ fontSize: 44 }}>
            Aprender devagar também é avançar.
          </h1>
          <p style={{ fontSize: 19, lineHeight: 1.5 }}>
            Cada curso é uma sequência de semanas, aulas e questões. A trilha
            revela só a aula de hoje e a próxima — o resto aparece quando você
            chega lá.
          </p>
          <div className="hero__meta">
            <div className="stat">
              <span className="stat__value">01</span>
              <span className="stat__label">aula por vez</span>
            </div>
            <div className="stat">
              <span className="stat__value">∞</span>
              <span className="stat__label">tentativas</span>
            </div>
            <div className="stat">
              <span className="stat__value">7d</span>
              <span className="stat__label">por semana</span>
            </div>
          </div>
        </div>

        <p className="body-sm muted">
          Um protótipo editorial para acompanhar cursos no seu próprio ritmo.
        </p>
      </aside>

      <div className="auth__panel">
        <div className="auth__box">
          <div>
            <div className="eyebrow eyebrow--muted">Seu acesso</div>
            <h2 className="auth__title mt-8">
              {showCreate ? "Criar conta" : "Entrar"}
            </h2>
            <p className="muted body-sm mt-8">
              {showCreate
                ? "Basta um nome, um e-mail e uma senha para começar."
                : "Selecione o seu perfil para retomar os estudos."}
            </p>
          </div>

          {formError ? (
            <div className="notice notice--error">{formError}</div>
          ) : null}

          {showCreate ? (
            <form className="form" onSubmit={handleCreate}>
              <label className="field">
                <span className="field__label">Nome</span>
                <input
                  className="input"
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  placeholder="Como quer ser chamado"
                  required
                  minLength={1}
                  maxLength={150}
                />
              </label>
              <label className="field">
                <span className="field__label">E-mail</span>
                <input
                  className="input"
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="voce@exemplo.com"
                  required
                />
              </label>
              <label className="field">
                <span className="field__label">Senha</span>
                <input
                  className="input"
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Mínimo de 8 caracteres"
                  required
                  minLength={8}
                  maxLength={128}
                />
              </label>
              <button
                type="submit"
                className="btn btn--clay btn--wide mt-8"
                disabled={submitting}
              >
                {submitting ? "Criando…" : "Criar conta e começar"}
              </button>
              {users.length > 0 ? (
                <button
                  type="button"
                  className="btn btn--ghost"
                  onClick={() => {
                    setMode("select");
                    setFormError(null);
                  }}
                >
                  Já tenho conta — escolher perfil
                </button>
              ) : null}
            </form>
          ) : loading ? (
            <div className="row">
              <span className="spinner" aria-hidden />
              <span className="body-sm muted">Carregando perfis…</span>
            </div>
          ) : error ? (
            <div className="notice notice--error">
              <div className="row row--between wrap">
                <span>{error}</span>
                <button
                  type="button"
                  className="btn btn--ghost btn--sm"
                  onClick={reload}
                >
                  Tentar de novo
                </button>
              </div>
            </div>
          ) : (
            <>
              <div className="alternatives">
                {users.map((person) => (
                  <button
                    key={person.id}
                    type="button"
                    className="alt"
                    onClick={() => {
                      signIn(person);
                      navigate("/", { replace: true });
                    }}
                  >
                    <span className="avatar" aria-hidden>
                      {initials(person.name)}
                    </span>
                    <span style={{ textAlign: "left" }}>
                      <span className="ink" style={{ fontWeight: 600 }}>
                        {person.name}
                      </span>
                      <span
                        className="muted"
                        style={{ display: "block", fontSize: 12 }}
                      >
                        {person.email}
                      </span>
                    </span>
                  </button>
                ))}
              </div>
              <button
                type="button"
                className="btn btn--outline"
                onClick={() => {
                  setMode("create");
                  setFormError(null);
                }}
              >
                Criar uma nova conta
              </button>
            </>
          )}

          <p
            className="body-sm"
            style={{ color: "var(--cloud-dark)", lineHeight: 1.5 }}
          >
            A API atual não valida sessões; o acesso aqui é uma seleção de
            perfil para fins de demonstração.
          </p>
        </div>
      </div>
    </div>
  );
}
