import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { questionsApi } from "../../../shared/api/endpoints";
import type { Question } from "../../../shared/api/types";
import { errorMessage } from "../../../shared/lib/format";
import { AlternativesSection } from "./AlternativesSection";

export function QuestionsSection({ contentId }: { contentId: string }) {
  const queryClient = useQueryClient();
  const queryKey = ["questions", contentId] as const;

  const { data: questions = [], isLoading, error } = useQuery({
    queryKey,
    queryFn: () => questionsApi.list({ content_id: contentId, limit: 200 }),
  });

  const [adding, setAdding] = useState(false);
  const [statement, setStatement] = useState("");
  const [explanation, setExplanation] = useState("");

  const createMutation = useMutation({
    mutationFn: () =>
      questionsApi.create({
        content_id: contentId,
        statement: statement.trim(),
        explanation: explanation.trim() || null,
        is_active: true,
      }),
    onSuccess: () => {
      setAdding(false);
      queryClient.invalidateQueries({ queryKey });
    },
  });

  function openAdd() {
    setAdding(true);
    setStatement("");
    setExplanation("");
    createMutation.reset();
  }

  function handleAdd(event: FormEvent) {
    event.preventDefault();
    createMutation.mutate();
  }

  return (
    <div className="nested">
      <div className="panel-head">
        <h3 className="panel-title">Questões</h3>
        {!adding ? (
          <button
            type="button"
            className="btn btn--filled btn--sm"
            onClick={openAdd}
          >
            + Questão
          </button>
        ) : null}
      </div>

      {adding ? (
        <form className="form mb-16" onSubmit={handleAdd}>
          <label className="field">
            <span className="field__label">Enunciado</span>
            <textarea
              className="textarea"
              value={statement}
              onChange={(e) => setStatement(e.target.value)}
              required
            />
          </label>
          <label className="field">
            <span className="field__label">Explicação (opcional)</span>
            <input
              className="input"
              value={explanation}
              onChange={(e) => setExplanation(e.target.value)}
            />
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
              {createMutation.isPending ? "Salvando…" : "Adicionar questão"}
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

      {isLoading && questions.length === 0 ? (
        <p className="body-sm muted">Carregando questões…</p>
      ) : error && questions.length === 0 ? (
        <div className="notice notice--error">{errorMessage(error)}</div>
      ) : questions.length === 0 ? (
        <p className="body-sm muted">Nenhuma questão nesta aula.</p>
      ) : (
        questions.map((question) => (
          <QuestionItem
            key={question.id}
            question={question}
            onChanged={() => queryClient.invalidateQueries({ queryKey })}
          />
        ))
      )}
    </div>
  );
}

function QuestionItem({
  question,
  onChanged,
}: {
  question: Question;
  onChanged: () => void;
}) {
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const [statement, setStatement] = useState(question.statement);
  const [explanation, setExplanation] = useState(question.explanation ?? "");
  const [isActive, setIsActive] = useState(question.is_active);

  const updateMutation = useMutation({
    mutationFn: () =>
      questionsApi.update(question.id, {
        statement: statement.trim(),
        explanation: explanation.trim() || null,
        is_active: isActive,
      }),
    onSuccess: () => {
      setEditing(false);
      onChanged();
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => questionsApi.remove(question.id),
    onSuccess: onChanged,
  });

  function save(event: FormEvent) {
    event.preventDefault();
    updateMutation.mutate();
  }

  function remove() {
    if (window.confirm("Excluir esta questão e suas alternativas?")) {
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
        <span
          style={{
            overflow: "hidden",
            textOverflow: "ellipsis",
            whiteSpace: "nowrap",
            maxWidth: "70%",
          }}
        >
          {question.statement}
          {!question.is_active ? " (inativa)" : ""}
        </span>
      </summary>

      <div className="row wrap mb-16">
        <button
          type="button"
          className="btn btn--ghost btn--sm"
          onClick={() => setEditing((v) => !v)}
        >
          {editing ? "Fechar edição" : "Editar questão"}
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
          <label className="field">
            <span className="field__label">Enunciado</span>
            <textarea
              className="textarea"
              value={statement}
              onChange={(e) => setStatement(e.target.value)}
              required
            />
          </label>
          <label className="field">
            <span className="field__label">Explicação</span>
            <input
              className="input"
              value={explanation}
              onChange={(e) => setExplanation(e.target.value)}
            />
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={isActive}
              onChange={(e) => setIsActive(e.target.checked)}
            />
            Questão ativa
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
      ) : null}

      {open ? <AlternativesSection questionId={question.id} /> : null}
    </details>
  );
}
