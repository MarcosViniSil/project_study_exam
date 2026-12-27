import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { usersApi } from "../../shared/api/endpoints";
import type { User } from "../../shared/api/types";
import { ErrorNotice, Loading } from "../../shared/components/States";
import { errorMessage, formatDate } from "../../shared/lib/format";

export function UsersTab() {
  const queryClient = useQueryClient();
  const { data: users = [], isLoading, error, refetch } = useQuery({
    queryKey: ["users"],
    queryFn: () => usersApi.list({ limit: 200 }),
  });

  const [editing, setEditing] = useState<User | null>(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  function reset() {
    setEditing(null);
    setName("");
    setEmail("");
    setPassword("");
    saveMutation.reset();
    deleteMutation.reset();
  }

  function startEdit(person: User) {
    setEditing(person);
    setName(person.name);
    setEmail(person.email);
    setPassword("");
    saveMutation.reset();
  }

  const saveMutation = useMutation({
    mutationFn: async () => {
      if (editing) {
        return usersApi.update(editing.id, {
          name: name.trim(),
          email: email.trim(),
          ...(password ? { password } : {}),
        });
      }
      return usersApi.create({
        name: name.trim(),
        email: email.trim(),
        password,
      });
    },
    onSuccess: () => {
      reset();
      queryClient.invalidateQueries({ queryKey: ["users"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => usersApi.remove(id),
    onSuccess: (_data, id) => {
      if (editing?.id === id) reset();
      queryClient.invalidateQueries({ queryKey: ["users"] });
    },
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    saveMutation.mutate();
  }

  function removePerson(person: User) {
    const ok = window.confirm(
      `Excluir ${person.name}? Isso também apaga matrículas, respostas e progresso ligados a essa conta.`,
    );
    if (ok) deleteMutation.mutate(person.id);
  }

  const actionError = saveMutation.error ?? deleteMutation.error;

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
              onChange={(e) => setName(e.target.value)}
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
              onChange={(e) => setEmail(e.target.value)}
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
              onChange={(e) => setPassword(e.target.value)}
              minLength={editing ? 0 : 8}
              maxLength={128}
              required={!editing}
              placeholder={
                editing ? "Deixe em branco para manter" : "Mínimo de 8 caracteres"
              }
            />
          </label>

          {actionError ? (
            <p className="error-text">{errorMessage(actionError)}</p>
          ) : null}

          <button
            type="submit"
            className="btn btn--clay btn--wide"
            disabled={saveMutation.isPending}
          >
            {saveMutation.isPending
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

        {isLoading && users.length === 0 ? (
          <Loading label="Carregando pessoas…" />
        ) : error && users.length === 0 ? (
          <ErrorNotice
            message={errorMessage(error)}
            onRetry={() => void refetch()}
          />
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
                          onClick={() => removePerson(person)}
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
