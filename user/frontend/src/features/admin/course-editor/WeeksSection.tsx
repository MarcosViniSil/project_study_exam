import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { weeksApi } from "../../../shared/api/endpoints";
import type { Week } from "../../../shared/api/types";
import { ErrorNotice, Loading } from "../../../shared/components/States";
import { errorMessage } from "../../../shared/lib/format";
import { SubjectsSection } from "./SubjectsSection";

function nextWeekNumber(weeks: Week[]): number {
  return weeks.length ? Math.max(...weeks.map((w) => w.week_number)) + 1 : 1;
}

export function WeeksSection({ courseId }: { courseId: string }) {
  const queryClient = useQueryClient();
  const queryKey = ["weeks", courseId] as const;

  const { data = [], isLoading, error, refetch } = useQuery({
    queryKey,
    queryFn: () => weeksApi.list({ course_id: courseId, limit: 200 }),
  });

  const weeks = [...data].sort((a, b) => a.week_number - b.week_number);
  const [adding, setAdding] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [number, setNumber] = useState("");

  const createMutation = useMutation({
    mutationFn: () =>
      weeksApi.create({
        course_id: courseId,
        title: title.trim(),
        description: description.trim() || null,
        week_number: Number(number),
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
    setNumber(String(nextWeekNumber(weeks)));
    createMutation.reset();
  }

  function handleAdd(event: FormEvent) {
    event.preventDefault();
    createMutation.mutate();
  }

  return (
    <div>
      <div className="panel-head">
        <h2 className="panel-title">Semanas</h2>
        {!adding ? (
          <button
            type="button"
            className="btn btn--filled btn--sm"
            onClick={openAdd}
          >
            + Nova semana
          </button>
        ) : null}
      </div>

      {adding ? (
        <form className="panel form mb-16" onSubmit={handleAdd}>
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
              <span className="field__label">Número</span>
              <input
                className="input"
                type="number"
                min={1}
                value={number}
                onChange={(e) => setNumber(e.target.value)}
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
              {createMutation.isPending ? "Salvando…" : "Adicionar semana"}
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

      {isLoading && weeks.length === 0 ? (
        <Loading label="Carregando semanas…" />
      ) : error && weeks.length === 0 ? (
        <ErrorNotice
          message={errorMessage(error)}
          onRetry={() => void refetch()}
        />
      ) : weeks.length === 0 ? (
        <div className="empty">Nenhuma semana cadastrada ainda.</div>
      ) : (
        <div className="stack">
          {weeks.map((week) => (
            <WeekItem
              key={week.id}
              week={week}
              onChanged={() => queryClient.invalidateQueries({ queryKey })}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function WeekItem({ week, onChanged }: { week: Week; onChanged: () => void }) {
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(week.title);
  const [description, setDescription] = useState(week.description ?? "");
  const [number, setNumber] = useState(String(week.week_number));

  const updateMutation = useMutation({
    mutationFn: () =>
      weeksApi.update(week.id, {
        title: title.trim(),
        description: description.trim() || null,
        week_number: Number(number),
      }),
    onSuccess: () => {
      setEditing(false);
      onChanged();
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => weeksApi.remove(week.id),
    onSuccess: onChanged,
  });

  function save(event: FormEvent) {
    event.preventDefault();
    updateMutation.mutate();
  }

  function remove() {
    if (
      window.confirm(
        `Excluir a semana "${week.title}" e todo o seu conteúdo?`,
      )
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
          Semana {week.week_number} · {week.title}
        </span>
      </summary>

      <div className="row wrap mb-16">
        <button
          type="button"
          className="btn btn--ghost btn--sm"
          onClick={() => setEditing((v) => !v)}
        >
          {editing ? "Fechar edição" : "Editar semana"}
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
              <span className="field__label">Número</span>
              <input
                className="input"
                type="number"
                min={1}
                value={number}
                onChange={(e) => setNumber(e.target.value)}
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

      {open ? <SubjectsSection weekId={week.id} /> : null}
    </details>
  );
}
