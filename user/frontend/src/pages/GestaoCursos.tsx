import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { coursesApi } from "../api";
import { Loading } from "../components/states";
import { errorMessage, formatDate, useAsync } from "../hooks";
import type { Course } from "../types";

export function GestaoCursos() {
  const { data, loading, error, reload } = useAsync(
    () => coursesApi.list({ limit: 200 }),
    [],
  );

  const [editing, setEditing] = useState<Course | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [thumbnailUrl, setThumbnailUrl] = useState("");
  const [isActive, setIsActive] = useState(true);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const courses = data ?? [];

  function reset() {
    setEditing(null);
    setTitle("");
    setDescription("");
    setThumbnailUrl("");
    setIsActive(true);
    setFormError(null);
  }

  function startEdit(course: Course) {
    setEditing(course);
    setTitle(course.title);
    setDescription(course.description ?? "");
    setThumbnailUrl(course.thumbnail_url ?? "");
    setIsActive(course.is_active);
    setFormError(null);
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setFormError(null);
    const payload = {
      title: title.trim(),
      description: description.trim() || null,
      thumbnail_url: thumbnailUrl.trim() || null,
      is_active: isActive,
    };
    try {
      if (editing) {
        await coursesApi.update(editing.id, payload);
      } else {
        await coursesApi.create(payload);
      }
      reset();
      reload();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function removeCourse(course: Course) {
    const ok = window.confirm(
      `Excluir o curso "${course.title}"? Semanas, aulas, questões e progresso ligados a ele também serão apagados.`,
    );
    if (!ok) return;
    try {
      await coursesApi.remove(course.id);
      if (editing?.id === course.id) reset();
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
              onChange={(event) => setTitle(event.target.value)}
              maxLength={150}
              required
            />
          </label>
          <label className="field">
            <span className="field__label">Descrição</span>
            <textarea
              className="textarea"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="Uma ou duas frases sobre o curso"
            />
          </label>
          <label className="field">
            <span className="field__label">Imagem de capa (URL)</span>
            <input
              className="input"
              value={thumbnailUrl}
              onChange={(event) => setThumbnailUrl(event.target.value)}
              placeholder="https://…"
            />
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={isActive}
              onChange={(event) => setIsActive(event.target.checked)}
            />
            Curso publicado no app do aluno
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
                : "Criar curso"}
          </button>
        </form>
      </div>

      <div>
        <div className="panel-head">
          <h2 className="panel-title">Cursos</h2>
          <span className="body-sm muted">{courses.length} no total</span>
        </div>

        {loading && !data ? (
          <Loading label="Carregando cursos…" />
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
                          onClick={() => void removeCourse(course)}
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
