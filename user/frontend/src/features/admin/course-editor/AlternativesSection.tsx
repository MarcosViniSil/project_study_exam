import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { alternativesApi } from "../../../shared/api/endpoints";
import type { Alternative } from "../../../shared/api/types";
import { errorMessage } from "../../../shared/lib/format";

export function AlternativesSection({ questionId }: { questionId: string }) {
  const queryClient = useQueryClient();
  const queryKey = ["alternatives", questionId] as const;

  const { data: alternatives = [], isLoading, error } = useQuery({
    queryKey,
    queryFn: () => alternativesApi.list({ question_id: questionId, limit: 200 }),
  });

  const [adding, setAdding] = useState(false);
  const [description, setDescription] = useState("");
  const [isCorrect, setIsCorrect] = useState(false);

  const createMutation = useMutation({
    mutationFn: () =>
      alternativesApi.create({
        question_id: questionId,
        description: description.trim(),
        is_correct: isCorrect,
      }),
    onSuccess: () => {
      setAdding(false);
      queryClient.invalidateQueries({ queryKey });
    },
  });

  function openAdd() {
    setAdding(true);
    setDescription("");
    setIsCorrect(false);
    createMutation.reset();
  }

  function handleAdd(event: FormEvent) {
    event.preventDefault();
    createMutation.mutate();
  }

  return (
    <div className="nested">
      <div className="panel-head">
        <h3 className="panel-title">Alternativas</h3>
        {!adding ? (
          <button
            type="button"
            className="btn btn--filled btn--sm"
            onClick={openAdd}
          >
            + Alternativa
          </button>
        ) : null}
      </div>

      {adding ? (
        <form className="form mb-16" onSubmit={handleAdd}>
          <label className="field">
            <span className="field__label">Descrição</span>
            <input
              className="input"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              required
            />
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={isCorrect}
              onChange={(e) => setIsCorrect(e.target.checked)}
            />
            Esta é a alternativa correta
          </label>
          {createMutation.error ? (
            <p className="error-text">{errorMessage(createMutation.error)}</p>
          ) : null}
          <div className="form__actions">
            <button
              type="submit"
              className="btn btn--filled btn--sm"
              disabled={createMutation.isPending}
            >
              {createMutation.isPending ? "Salvando…" : "Adicionar alternativa"}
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

      {isLoading && alternatives.length === 0 ? (
        <p className="body-sm muted">Carregando alternativas…</p>
      ) : error && alternatives.length === 0 ? (
        <div className="notice notice--error">{errorMessage(error)}</div>
      ) : alternatives.length === 0 ? (
        <p className="body-sm muted">Nenhuma alternativa cadastrada.</p>
      ) : (
        alternatives.map((alternative) => (
          <AlternativeItem
            key={alternative.id}
            alternative={alternative}
            onChanged={() => queryClient.invalidateQueries({ queryKey })}
          />
        ))
      )}
    </div>
  );
}

function AlternativeItem({
  alternative,
  onChanged,
}: {
  alternative: Alternative;
  onChanged: () => void;
}) {
  const [editing, setEditing] = useState(false);
  const [description, setDescription] = useState(alternative.description);
  const [isCorrect, setIsCorrect] = useState(alternative.is_correct);

  const updateMutation = useMutation({
    mutationFn: () =>
      alternativesApi.update(alternative.id, {
        description: description.trim(),
        is_correct: isCorrect,
      }),
    onSuccess: () => {
      setEditing(false);
      onChanged();
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => alternativesApi.remove(alternative.id),
    onSuccess: onChanged,
  });

  function save(event: FormEvent) {
    event.preventDefault();
    updateMutation.mutate();
  }

  function remove() {
    if (window.confirm("Excluir esta alternativa?")) {
      deleteMutation.mutate();
    }
  }

  const actionError = updateMutation.error ?? deleteMutation.error;

  if (editing) {
    return (
      <form className="form mb-16" onSubmit={save}>
        <label className="field">
          <span className="field__label">Descrição</span>
          <input
            className="input"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            required
          />
        </label>
        <label className="checkbox">
          <input
            type="checkbox"
            checked={isCorrect}
            onChange={(e) => setIsCorrect(e.target.checked)}
          />
          Alternativa correta
        </label>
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
    );
  }

  return (
    <div className="admin-item">
      <div>
        <div className="admin-item__title">{alternative.description}</div>
        <div className="admin-item__meta">
          {alternative.is_correct ? "Alternativa correta" : "Incorreta"}
        </div>
      </div>
      <div className="admin-item__actions">
        <button
          type="button"
          className="btn btn--ghost btn--sm"
          onClick={() => setEditing(true)}
        >
          Editar
        </button>
        <button
          type="button"
          className="btn btn--ghost btn--sm btn--danger"
          onClick={remove}
        >
          Excluir
        </button>
      </div>
    </div>
  );
}
