import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { coursesApi } from "../../shared/api/endpoints";
import type { Course } from "../../shared/api/types";
import { ErrorNotice, Loading } from "../../shared/components/States";
import { errorMessage, formatDate } from "../../shared/lib/format";

export function CoursesTab() {
  const queryClient = useQueryClient();
  const { data: courses = [], isLoading, error, refetch } = useQuery({
    queryKey: ["courses"],
    queryFn: () => coursesApi.list({ limit: 200 }),
  });

  const [editing, setEditing] = useState<Course | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [thumbnailUrl, setThumbnailUrl] = useState("");
  const [isActive, setIsActive] = useState(true);

  function reset() {
    setEditing(null);
    setTitle("");
    setDescription("");
    setThumbnailUrl("");
    setIsActive(true);
    saveMutation.reset();
    deleteMutation.reset();
  }

  function startEdit(course: Course) {
    setEditing(course);
    setTitle(course.title);
    setDescription(course.description ?? "");
    setThumbnailUrl(course.thumbnail_url ?? "");
    setIsActive(course.is_active);
    saveMutation.reset();
  }

  const saveMutation = useMutation({
    mutationFn: async () => {
      const payload = {
        title: title.trim(),
        description: description.trim() || null,
        thumbnail_url: thumbnailUrl.trim() || null,
        is_active: isActive,
      };
      return editing
        ? coursesApi.update(editing.id, payload)
        : coursesApi.create(payload);
    },
    onSuccess: () => {
      reset();
      queryClient.invalidateQueries({ queryKey: ["courses"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => coursesApi.remove(id),
    onSuccess: (_data, id) => {
      if (editing?.id === id) reset();
      queryClient.invalidateQueries({ queryKey: ["courses"] });
    },
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    saveMutation.mutate();
  }

  function removeCourse(course: Course) {
    const ok = window.confirm(
      `Excluir o curso "${course.title}"? Semanas, aulas, questões e progresso ligados a ele também serão apagados.`,
    );
    if (ok) deleteMutation.mutate(course.id);
  }

  const actionError = saveMutation.error ?? deleteMutation.error;

  return (
    <div className="admin-grid">
      <div className="panel">
        <div className="panel-head">
          <h2 className="panel-title">
            {editing ? "Editar curso" : "Novo curso"}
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
            <span className="field__label">Descrição</span>
            <textarea
              className="textarea"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Uma ou duas frases sobre o curso"
            />
          </label>
          <label className="field">
            <span className="field__label">Imagem de capa (URL)</span>
            <input
              className="input"
              value={thumbnailUrl}
              onChange={(e) => setThumbnailUrl(e.target.value)}
              placeholder="https://…"
            />
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={isActive}
              onChange={(e) => setIsActive(e.target.checked)}
            />
            Curso publicado no app do aluno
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
                : "Criar curso"}
          </button>
        </form>
      </div>

      <div>
        <div className="panel-head">
          <h2 className="panel-title">Cursos</h2>
          <span className="body-sm muted">{courses.length} no total</span>
        </div>

        {isLoading && courses.length === 0 ? (
          <Loading label="Carregando cursos…" />
        ) : error && courses.length === 0 ? (
          <ErrorNotice
            message={errorMessage(error)}
            onRetry={() => void refetch()}
          />
        ) : courses.length === 0 ? (
          <div className="empty">Nenhum curso criado ainda.</div>
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Curso</th>
                  <th>Situação</th>
                  <th>Atualizado</th>
                  <th style={{ textAlign: "right" }}>Ações</th>
                </tr>
              </thead>
              <tbody>
                {courses.map((course) => (
                  <tr key={course.id}>
                    <td>
                      <div style={{ fontWeight: 600 }}>{course.title}</div>
                      <div
                        className="muted"
                        style={{ fontSize: 12, marginTop: 2, maxWidth: 360 }}
                      >
                        {course.description || "Sem descrição"}
                      </div>
                    </td>
                    <td>
                      <span className="badge">
                        <span
                          className={
                            course.is_active ? "dot" : "dot dot--muted"
                          }
                          aria-hidden
                        />
                        {course.is_active ? "Publicado" : "Rascunho"}
                      </span>
                    </td>
                    <td className="muted nowrap">
                      {formatDate(course.updated_at)}
                    </td>
                    <td>
                      <div className="table__actions">
                        <Link
                          to={`/gestao/cursos/${course.id}`}
                          className="btn btn--ghost btn--sm"
                        >
                          Estrutura
                        </Link>
                        <button
                          type="button"
                          className="btn btn--ghost btn--sm"
                          onClick={() => startEdit(course)}
                        >
                          Editar
                        </button>
                        <button
                          type="button"
                          className="btn btn--ghost btn--sm btn--danger"
                          onClick={() => removeCourse(course)}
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
