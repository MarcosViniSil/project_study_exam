import { useState, type FormEvent } from "react";
import { usersApi } from "../api";
import { Loading } from "../components/states";
import { errorMessage, formatDate, useAsync } from "../hooks";
import type { User } from "../types";

export function GestaoPessoas() {
  const { data, loading, error, reload } = useAsync(
    () => usersApi.list({ limit: 200 }),
    [],
  );

  const [editing, setEditing] = useState<User | null>(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const users = data ?? [];

  function reset() {
    setEditing(null);
    setName("");
    setEmail("");
    setPassword("");
    setFormError(null);
  }

  function startEdit(person: User) {
    setEditing(person);
    setName(person.name);
    setEmail(person.email);
    setPassword("");
    setFormError(null);
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setFormError(null);
    try {
      if (editing) {
        await usersApi.update(editing.id, {
          name: name.trim(),
          email: email.trim(),
          ...(password ? { password } : {}),
        });
      } else {
        await usersApi.create({
          name: name.trim(),
          email: email.trim(),
          password,
        });
      }
      reset();
      reload();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function removePerson(person: User) {
    const ok = window.confirm(
      `Excluir ${person.name}? Isso também apaga matrículas, respostas e progresso ligados a essa conta.`,
    );
    if (!ok) return;
    try {
      await usersApi.remove(person.id);
      if (editing?.id === person.id) reset();
      reload();
    } catch (err) {
      setFormError(errorMessage(err));
    }
  }

  return (
    <div className="admin-grid">
      <div className="panel">
        <div className="panel-head">
          <h2 className="panel-title">
            {editing ? "Editar pessoa" : "Nova pessoa"}
          </h2>
          {editing ? (
            <button
              type="button"
              className="btn btn--ghost btn--sm"
              onClick={reset}
            >
              Cancelar
            </button>
          ) : null}
        </div>

        <form className="form" onSubmit={submit}>
          <label className="field">
            <span className="field__label">Nome</span>
            <input
              className="input"
              value={name}
              onChange={(event) => setName(event.target.value)}
              minLength={1}
              maxLength={150}
              required
            />
          </label>
          <label className="field">
            <span className="field__label">E-mail</span>
            <input
              className="input"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </label>
          <label className="field">
            <span className="field__label">
              {editing ? "Nova senha (opcional)" : "Senha"}
            </span>
            <input
              className="input"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              minLength={editing ? 0 : 8}
              maxLength={128}
              required={!editing}
              placeholder={
                editing ? "Deixe em branco para manter" : "Mínimo de 8 caracteres"
              }
            />
          </label>

          {formError ? <p className="error-text">{formError}</p> : null}

          <button
            type="submit"
            className="btn btn--clay btn--wide"
            disabled={saving}
          >
            {saving
              ? "Salvando…"
              : editing
                ? "Salvar alterações"
                : "Criar pessoa"}
          </button>
        </form>
      </div>

      <div>
        <div className="panel-head">
          <h2 className="panel-title">Pessoas</h2>
          <span className="body-sm muted">
            {users.length} {users.length === 1 ? "cadastrada" : "cadastradas"}
          </span>
        </div>

        {loading && !data ? (
          <Loading label="Carregando pessoas…" />
        ) : error && !data ? (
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
        ) : users.length === 0 ? (
          <div className="empty">Nenhuma pessoa cadastrada ainda.</div>
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Nome</th>
                  <th>E-mail</th>
                  <th>Criada em</th>
                  <th style={{ textAlign: "right" }}>Ações</th>
                </tr>
              </thead>
              <tbody>
                {users.map((person) => (
                  <tr key={person.id}>
                    <td style={{ fontWeight: 600 }}>{person.name}</td>
                    <td className="muted">{person.email}</td>
                    <td className="muted nowrap">
                      {formatDate(person.created_at)}
                    </td>
                    <td>
                      <div className="table__actions">
                        <button
                          type="button"
                          className="btn btn--ghost btn--sm"
                          onClick={() => startEdit(person)}
                        >
                          Editar
                        </button>
                        <button
                          type="button"
                          className="btn btn--ghost btn--sm btn--danger"
                          onClick={() => void removePerson(person)}
                        >
                          Excluir
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
