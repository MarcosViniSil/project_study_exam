import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { subjectsApi } from "../../../shared/api/endpoints";
import type { Subject } from "../../../shared/api/types";
import { errorMessage } from "../../../shared/lib/format";
import { ContentsSection } from "./ContentsSection";

function nextPosition(items: { position: number }[]): number {
  return items.length ? Math.max(...items.map((i) => i.position)) + 1 : 0;
}

export function SubjectsSection({ weekId }: { weekId: string }) {
  const queryClient = useQueryClient();
  const queryKey = ["subjects", weekId] as const;

  const { data = [], isLoading, error } = useQuery({
    queryKey,
    queryFn: () => subjectsApi.list({ week_id: weekId, limit: 200 }),
  });

  const subjects = [...data].sort((a, b) => a.position - b.position);
  const [adding, setAdding] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [position, setPosition] = useState("");

  const createMutation = useMutation({
    mutationFn: () =>
      subjectsApi.create({
        week_id: weekId,
        title: title.trim(),
        description: description.trim() || null,
        position: Number(position),
      }),
    onSuccess: () => {
      setAdding(false);
      queryClient.invalidateQueries({ queryKey });
    },
  });

  function openAdd() {
    setAdding(true);
    setTitle("");
    setDescription("");
    setPosition(String(nextPosition(subjects)));
    createMutation.reset();
  }

  function handleAdd(event: FormEvent) {
    event.preventDefault();
    createMutation.mutate();
  }

  return (
    <div className="nested">
      <div className="panel-head">
        <h3 className="panel-title">Disciplinas</h3>
        {!adding ? (
          <button
            type="button"
            className="btn btn--filled btn--sm"
            onClick={openAdd}
          >
            + Disciplina
          </button>
        ) : null}
      </div>

      {adding ? (
        <form className="form mb-16" onSubmit={handleAdd}>
          <div className="form-grid form-grid--3">
            <label className="field">
              <span className="field__label">Título</span>
              <input
                className="input"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                maxLength={150}
                required
              />
            </label>
            <label className="field">
              <span className="field__label">Posição</span>
              <input
                className="input"
                type="number"
                min={0}
                value={position}
                onChange={(e) => setPosition(e.target.value)}
                required
              />
            </label>
            <label className="field">
              <span className="field__label">Descrição</span>
              <input
                className="input"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </label>
          </div>
          {createMutation.error ? (
            <p className="error-text">{errorMessage(createMutation.error)}</p>
          ) : null}
          <div className="form__actions">
            <button
              type="submit"
              className="btn btn--filled btn--sm"
              disabled={createMutation.isPending}
            >
              {createMutation.isPending ? "Salvando…" : "Adicionar disciplina"}
            </button>
            <button
              type="button"
              className="btn btn--ghost btn--sm"
              onClick={() => setAdding(false)}
            >
              Cancelar
            </button>
          </div>
        </form>
      ) : null}

      {isLoading && subjects.length === 0 ? (
        <p className="body-sm muted">Carregando disciplinas…</p>
      ) : error && subjects.length === 0 ? (
        <div className="notice notice--error">{errorMessage(error)}</div>
      ) : subjects.length === 0 ? (
        <p className="body-sm muted">Nenhuma disciplina nesta semana.</p>
      ) : (
        subjects.map((subject) => (
          <SubjectItem
            key={subject.id}
            subject={subject}
            onChanged={() => queryClient.invalidateQueries({ queryKey })}
          />
        ))
      )}
    </div>
  );
}

function SubjectItem({
  subject,
  onChanged,
}: {
  subject: Subject;
  onChanged: () => void;
}) {
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(subject.title);
  const [description, setDescription] = useState(subject.description ?? "");
  const [position, setPosition] = useState(String(subject.position));

  const updateMutation = useMutation({
    mutationFn: () =>
      subjectsApi.update(subject.id, {
        title: title.trim(),
        description: description.trim() || null,
        position: Number(position),
      }),
    onSuccess: () => {
      setEditing(false);
      onChanged();
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => subjectsApi.remove(subject.id),
    onSuccess: onChanged,
  });

  function save(event: FormEvent) {
    event.preventDefault();
    updateMutation.mutate();
  }

  function remove() {
    if (
      window.confirm(`Excluir a disciplina "${subject.title}" e suas aulas?`)
    ) {
      deleteMutation.mutate();
    }
  }

  const actionError = updateMutation.error ?? deleteMutation.error;

  return (
    <details
      className="structure"
      onToggle={(event) => setOpen(event.currentTarget.open)}
    >
      <summary>
        <span>
          {String(subject.position).padStart(2, "0")} · {subject.title}
        </span>
      </summary>

      <div className="row wrap mb-16">
        <button
          type="button"
          className="btn btn--ghost btn--sm"
          onClick={() => setEditing((v) => !v)}
        >
          {editing ? "Fechar edição" : "Editar disciplina"}
        </button>
        <button
          type="button"
          className="btn btn--ghost btn--sm btn--danger"
          onClick={remove}
        >
          Excluir
        </button>
      </div>

      {editing ? (
        <form className="form mb-16" onSubmit={save}>
          <div className="form-grid form-grid--3">
            <label className="field">
              <span className="field__label">Título</span>
              <input
                className="input"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                maxLength={150}
                required
              />
            </label>
            <label className="field">
              <span className="field__label">Posição</span>
              <input
                className="input"
                type="number"
                min={0}
                value={position}
                onChange={(e) => setPosition(e.target.value)}
                required
              />
            </label>
            <label className="field">
              <span className="field__label">Descrição</span>
              <input
                className="input"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </label>
          </div>
          {actionError ? (
            <p className="error-text">{errorMessage(actionError)}</p>
          ) : null}
          <div className="form__actions">
            <button
              type="submit"
              className="btn btn--filled btn--sm"
              disabled={updateMutation.isPending}
            >
              {updateMutation.isPending ? "Salvando…" : "Salvar"}
            </button>
            <button
              type="button"
              className="btn btn--ghost btn--sm"
              onClick={() => setEditing(false)}
            >
              Cancelar
            </button>
          </div>
        </form>
      ) : null}

      {open ? <ContentsSection subjectId={subject.id} /> : null}
    </details>
  );
}
