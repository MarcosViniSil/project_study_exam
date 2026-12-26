import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import {
  CONTENT_TYPE_LABEL,
  alternativesApi,
  contentsApi,
  coursesApi,
  questionsApi,
  subjectsApi,
  weeksApi,
} from "../api";
import { Loading } from "../components/states";
import { errorMessage, useAsync } from "../hooks";
import type {
  Alternative,
  Content,
  ContentType,
  Question,
  Subject,
  Week,
} from "../types";

const CONTENT_TYPES = Object.keys(CONTENT_TYPE_LABEL) as ContentType[];

function nextPosition(values: number[]): number {
  return values.length ? Math.max(...values) + 1 : 0;
}

function nextWeekNumber(values: number[]): number {
  return values.length ? Math.max(...values) + 1 : 1;
}

export default function GestaoCurso() {
  const { courseId } = useParams<{ courseId: string }>();
  const {
    data: course,
    loading,
    error,
  } = useAsync(() => coursesApi.get(courseId!), [courseId]);

  return (
    <section className="section--tight">
      <div className="container">
        <Link to="/gestao?aba=cursos" className="link body-sm">
          ← Cursos
        </Link>

        {loading && !course ? (
          <Loading label="Carregando curso…" />
        ) : error && !course ? (
          <div className="notice notice--error mt-16">{error}</div>
        ) : !course ? null : (
          <>
            <header className="mt-16">
              <div className="eyebrow eyebrow--muted">Estrutura do curso</div>
              <h1
                className="display-serif mt-8"
                style={{ fontSize: "clamp(30px, 4vw, 46px)" }}
              >
                {course.title}
              </h1>
              <div className="row wrap mt-16">
                <span className="badge">
                  <span
                    className={`dot${course.is_active ? "" : " dot--muted"}`}
                    aria-hidden
                  />
                  {course.is_active ? "Publicado" : "Rascunho"}
                </span>
                <span className="body-sm muted">
                  Semanas → disciplinas → aulas → questões → alternativas
                </span>
              </div>
            </header>

            <div className="mt-32">
              <WeeksSection courseId={courseId!} />
            </div>
          </>
        )}
      </div>
    </section>
  );
}

/* ------------------------------- Weeks -------------------------------- */

function WeeksSection({ courseId }: { courseId: string }) {
  const { data, loading, error, reload } = useAsync(
    () => weeksApi.list({ course_id: courseId, limit: 200 }),
    [courseId],
  );

  const weeks = [...(data ?? [])].sort((a, b) => a.week_number - b.week_number);
  const [adding, setAdding] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [number, setNumber] = useState("");
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  function openAdd() {
    setAdding(true);
    setTitle("");
    setDescription("");
    setNumber(String(nextWeekNumber(weeks.map((week) => week.week_number))));
    setFormError(null);
  }

  async function add(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setFormError(null);
    try {
      await weeksApi.create({
        course_id: courseId,
        title: title.trim(),
        description: description.trim() || null,
        week_number: Number(number),
      });
      setAdding(false);
      reload();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSaving(false);
    }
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
        <form className="panel form mb-16" onSubmit={add}>
          <div className="form-grid form-grid--3">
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
              <span className="field__label">Número</span>
              <input
                className="input"
                type="number"
                min={1}
                value={number}
                onChange={(event) => setNumber(event.target.value)}
                required
              />
            </label>
            <label className="field">
              <span className="field__label">Descrição</span>
              <input
                className="input"
                value={description}
                onChange={(event) => setDescription(event.target.value)}
              />
            </label>
          </div>
          {formError ? <p className="error-text">{formError}</p> : null}
          <div className="form__actions">
            <button
              type="submit"
              className="btn btn--filled btn--sm"
              disabled={saving}
            >
              {saving ? "Salvando…" : "Adicionar semana"}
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

      {loading && !data ? (
        <Loading label="Carregando semanas…" />
      ) : error && !data ? (
        <div className="notice notice--error">{error}</div>
      ) : weeks.length === 0 ? (
        <div className="empty">Nenhuma semana cadastrada ainda.</div>
      ) : (
        <div className="stack">
          {weeks.map((week) => (
            <WeekItem key={week.id} week={week} onChanged={reload} />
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
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await weeksApi.update(week.id, {
        title: title.trim(),
        description: description.trim() || null,
        week_number: Number(number),
      });
      setEditing(false);
      onChanged();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function remove() {
    if (
      !window.confirm(
        `Excluir a semana "${week.title}" e todo o seu conteúdo?`,
      )
    )
      return;
    try {
      await weeksApi.remove(week.id);
      onChanged();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <details
      className="structure"
      onToggle={(event) => setOpen(event.currentTarget.open)}
    >
      <summary>
        <span>Semana {week.week_number} · {week.title}</span>
      </summary>

      <div className="row wrap mb-16">
        <button
          type="button"
          className="btn btn--ghost btn--sm"
          onClick={() => setEditing((value) => !value)}
        >
          {editing ? "Fechar edição" : "Editar semana"}
        </button>
        <button
          type="button"
          className="btn btn--ghost btn--sm btn--danger"
          onClick={() => void remove()}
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
                onChange={(event) => setTitle(event.target.value)}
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
                onChange={(event) => setNumber(event.target.value)}
                required
              />
            </label>
            <label className="field">
              <span className="field__label">Descrição</span>
              <input
                className="input"
                value={description}
                onChange={(event) => setDescription(event.target.value)}
              />
            </label>
          </div>
          {error ? <p className="error-text">{error}</p> : null}
          <div className="form__actions">
            <button
              type="submit"
              className="btn btn--filled btn--sm"
              disabled={saving}
            >
              {saving ? "Salvando…" : "Salvar"}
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

/* ------------------------------ Subjects ------------------------------ */

function SubjectsSection({ weekId }: { weekId: string }) {
  const { data, loading, error, reload } = useAsync(
    () => subjectsApi.list({ week_id: weekId, limit: 200 }),
    [weekId],
  );

  const subjects = [...(data ?? [])].sort((a, b) => a.position - b.position);
  const [adding, setAdding] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [position, setPosition] = useState("");
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  function openAdd() {
    setAdding(true);
    setTitle("");
    setDescription("");
    setPosition(String(nextPosition(subjects.map((item) => item.position))));
    setFormError(null);
  }

  async function add(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setFormError(null);
    try {
      await subjectsApi.create({
        week_id: weekId,
        title: title.trim(),
        description: description.trim() || null,
        position: Number(position),
      });
      setAdding(false);
      reload();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSaving(false);
    }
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
        <form className="form mb-16" onSubmit={add}>
          <div className="form-grid form-grid--3">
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
              <span className="field__label">Posição</span>
              <input
                className="input"
                type="number"
                min={0}
                value={position}
                onChange={(event) => setPosition(event.target.value)}
                required
              />
            </label>
            <label className="field">
              <span className="field__label">Descrição</span>
              <input
                className="input"
                value={description}
                onChange={(event) => setDescription(event.target.value)}
              />
            </label>
          </div>
          {formError ? <p className="error-text">{formError}</p> : null}
          <div className="form__actions">
            <button
              type="submit"
              className="btn btn--filled btn--sm"
              disabled={saving}
            >
              {saving ? "Salvando…" : "Adicionar disciplina"}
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

      {loading && !data ? (
        <p className="body-sm muted">Carregando disciplinas…</p>
      ) : error && !data ? (
        <div className="notice notice--error">{error}</div>
      ) : subjects.length === 0 ? (
        <p className="body-sm muted">Nenhuma disciplina nesta semana.</p>
      ) : (
        subjects.map((subject) => (
          <SubjectItem key={subject.id} subject={subject} onChanged={reload} />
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
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await subjectsApi.update(subject.id, {
        title: title.trim(),
        description: description.trim() || null,
        position: Number(position),
      });
      setEditing(false);
      onChanged();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function remove() {
    if (
      !window.confirm(
        `Excluir a disciplina "${subject.title}" e suas aulas?`,
      )
    )
      return;
    try {
      await subjectsApi.remove(subject.id);
      onChanged();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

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
          onClick={() => setEditing((value) => !value)}
        >
          {editing ? "Fechar edição" : "Editar disciplina"}
        </button>
        <button
          type="button"
          className="btn btn--ghost btn--sm btn--danger"
          onClick={() => void remove()}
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
                onChange={(event) => setTitle(event.target.value)}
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
                onChange={(event) => setPosition(event.target.value)}
                required
              />
            </label>
            <label className="field">
              <span className="field__label">Descrição</span>
              <input
                className="input"
                value={description}
                onChange={(event) => setDescription(event.target.value)}
              />
            </label>
          </div>
          {error ? <p className="error-text">{error}</p> : null}
          <div className="form__actions">
            <button
              type="submit"
              className="btn btn--filled btn--sm"
              disabled={saving}
            >
              {saving ? "Salvando…" : "Salvar"}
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

/* ------------------------------ Contents ------------------------------ */

function ContentsSection({ subjectId }: { subjectId: string }) {
  const { data, loading, error, reload } = useAsync(
    () => contentsApi.list({ subject_id: subjectId, limit: 200 }),
    [subjectId],
  );

  const contents = [...(data ?? [])].sort((a, b) => a.position - b.position);
  const [adding, setAdding] = useState(false);
  const [title, setTitle] = useState("");
  const [contentType, setContentType] = useState<ContentType>("VIDEO");
  const [videoUrl, setVideoUrl] = useState("");
  const [position, setPosition] = useState("");
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  function openAdd() {
    setAdding(true);
    setTitle("");
    setContentType("VIDEO");
    setVideoUrl("");
    setPosition(String(nextPosition(contents.map((item) => item.position))));
    setFormError(null);
  }

  async function add(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setFormError(null);
    try {
      await contentsApi.create({
        subject_id: subjectId,
        title: title.trim(),
        content_type: contentType,
        video_url: videoUrl.trim() || null,
        position: Number(position),
        is_active: true,
      });
      setAdding(false);
      reload();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="nested">
      <div className="panel-head">
        <h3 className="panel-title">Aulas</h3>
        {!adding ? (
          <button
            type="button"
            className="btn btn--filled btn--sm"
            onClick={openAdd}
          >
            + Aula
          </button>
        ) : null}
      </div>

      {adding ? (
        <form className="form mb-16" onSubmit={add}>
          <div className="form-grid">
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
              <span className="field__label">Tipo</span>
              <select
                className="select"
                value={contentType}
                onChange={(event) =>
                  setContentType(event.target.value as ContentType)
                }
              >
                {CONTENT_TYPES.map((type) => (
                  <option key={type} value={type}>
                    {CONTENT_TYPE_LABEL[type]}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div className="form-grid">
            <label className="field">
              <span className="field__label">URL do conteúdo</span>
              <input
                className="input"
                value={videoUrl}
                onChange={(event) => setVideoUrl(event.target.value)}
                placeholder="https://… (vídeo, PDF ou link)"
              />
            </label>
            <label className="field">
              <span className="field__label">Posição</span>
              <input
                className="input"
                type="number"
                min={0}
                value={position}
                onChange={(event) => setPosition(event.target.value)}
                required
              />
            </label>
          </div>
          {formError ? <p className="error-text">{formError}</p> : null}
          <div className="form__actions">
            <button
              type="submit"
              className="btn btn--filled btn--sm"
              disabled={saving}
            >
              {saving ? "Salvando…" : "Adicionar aula"}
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

      {loading && !data ? (
        <p className="body-sm muted">Carregando aulas…</p>
      ) : error && !data ? (
        <div className="notice notice--error">{error}</div>
      ) : contents.length === 0 ? (
        <p className="body-sm muted">Nenhuma aula nesta disciplina.</p>
      ) : (
        contents.map((content) => (
          <ContentItem key={content.id} content={content} onChanged={reload} />
        ))
      )}
    </div>
  );
}

function ContentItem({
  content,
  onChanged,
}: {
  content: Content;
  onChanged: () => void;
}) {
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(content.title);
  const [description, setDescription] = useState(content.description ?? "");
  const [contentType, setContentType] = useState<ContentType>(
    content.content_type,
  );
  const [videoUrl, setVideoUrl] = useState(content.video_url ?? "");
  const [position, setPosition] = useState(String(content.position));
  const [isActive, setIsActive] = useState(content.is_active);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await contentsApi.update(content.id, {
        title: title.trim(),
        description: description.trim() || null,
        content_type: contentType,
        video_url: videoUrl.trim() || null,
        position: Number(position),
        is_active: isActive,
      });
      setEditing(false);
      onChanged();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function remove() {
    if (!window.confirm(`Excluir a aula "${content.title}" e suas questões?`))
      return;
    try {
      await contentsApi.remove(content.id);
      onChanged();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <details
      className="structure"
      onToggle={(event) => setOpen(event.currentTarget.open)}
    >
      <summary>
        <span>
          {String(content.position).padStart(2, "0")} · {content.title}
          {!content.is_active ? " (inativa)" : ""}
        </span>
      </summary>

      <div className="row wrap mb-16">
        <button
          type="button"
          className="btn btn--ghost btn--sm"
          onClick={() => setEditing((value) => !value)}
        >
          {editing ? "Fechar edição" : "Editar aula"}
        </button>
        <button
          type="button"
          className="btn btn--ghost btn--sm btn--danger"
          onClick={() => void remove()}
        >
          Excluir
        </button>
      </div>

      {editing ? (
        <form className="form mb-16" onSubmit={save}>
          <div className="form-grid">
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
              <span className="field__label">Tipo</span>
              <select
                className="select"
                value={contentType}
                onChange={(event) =>
                  setContentType(event.target.value as ContentType)
                }
              >
                {CONTENT_TYPES.map((type) => (
                  <option key={type} value={type}>
                    {CONTENT_TYPE_LABEL[type]}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <label className="field">
            <span className="field__label">Descrição</span>
            <textarea
              className="textarea"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
            />
          </label>
          <div className="form-grid">
            <label className="field">
              <span className="field__label">URL do conteúdo</span>
              <input
                className="input"
                value={videoUrl}
                onChange={(event) => setVideoUrl(event.target.value)}
              />
            </label>
            <label className="field">
              <span className="field__label">Posição</span>
              <input
                className="input"
                type="number"
                min={0}
                value={position}
                onChange={(event) => setPosition(event.target.value)}
                required
              />
            </label>
          </div>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={isActive}
              onChange={(event) => setIsActive(event.target.checked)}
            />
            Aula visível no app
          </label>
          {error ? <p className="error-text">{error}</p> : null}
          <div className="form__actions">
            <button
              type="submit"
              className="btn btn--filled btn--sm"
              disabled={saving}
            >
              {saving ? "Salvando…" : "Salvar"}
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

      {open ? <QuestionsSection contentId={content.id} /> : null}
    </details>
  );
}

/* ----------------------------- Questions ------------------------------ */

function QuestionsSection({ contentId }: { contentId: string }) {
  const { data, loading, error, reload } = useAsync(
    () => questionsApi.list({ content_id: contentId, limit: 200 }),
    [contentId],
  );

  const questions = data ?? [];
  const [adding, setAdding] = useState(false);
  const [statement, setStatement] = useState("");
  const [explanation, setExplanation] = useState("");
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  function openAdd() {
    setAdding(true);
    setStatement("");
    setExplanation("");
    setFormError(null);
  }

  async function add(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setFormError(null);
    try {
      await questionsApi.create({
        content_id: contentId,
        statement: statement.trim(),
        explanation: explanation.trim() || null,
        is_active: true,
      });
      setAdding(false);
      reload();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSaving(false);
    }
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
        <form className="form mb-16" onSubmit={add}>
          <label className="field">
            <span className="field__label">Enunciado</span>
            <textarea
              className="textarea"
              value={statement}
              onChange={(event) => setStatement(event.target.value)}
              required
            />
          </label>
          <label className="field">
            <span className="field__label">Explicação (opcional)</span>
            <input
              className="input"
              value={explanation}
              onChange={(event) => setExplanation(event.target.value)}
            />
          </label>
          {formError ? <p className="error-text">{formError}</p> : null}
          <div className="form__actions">
            <button
              type="submit"
              className="btn btn--filled btn--sm"
              disabled={saving}
            >
              {saving ? "Salvando…" : "Adicionar questão"}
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

      {loading && !data ? (
        <p className="body-sm muted">Carregando questões…</p>
      ) : error && !data ? (
        <div className="notice notice--error">{error}</div>
      ) : questions.length === 0 ? (
        <p className="body-sm muted">Nenhuma questão nesta aula.</p>
      ) : (
        questions.map((question) => (
          <QuestionItem
            key={question.id}
            question={question}
            onChanged={reload}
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
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await questionsApi.update(question.id, {
        statement: statement.trim(),
        explanation: explanation.trim() || null,
        is_active: isActive,
      });
      setEditing(false);
      onChanged();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function remove() {
    if (!window.confirm("Excluir esta questão e suas alternativas?")) return;
    try {
      await questionsApi.remove(question.id);
      onChanged();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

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
          onClick={() => setEditing((value) => !value)}
        >
          {editing ? "Fechar edição" : "Editar questão"}
        </button>
        <button
          type="button"
          className="btn btn--ghost btn--sm btn--danger"
          onClick={() => void remove()}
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
              onChange={(event) => setStatement(event.target.value)}
              required
            />
          </label>
          <label className="field">
            <span className="field__label">Explicação</span>
            <input
              className="input"
              value={explanation}
              onChange={(event) => setExplanation(event.target.value)}
            />
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={isActive}
              onChange={(event) => setIsActive(event.target.checked)}
            />
            Questão ativa
          </label>
          {error ? <p className="error-text">{error}</p> : null}
          <div className="form__actions">
            <button
              type="submit"
              className="btn btn--filled btn--sm"
              disabled={saving}
            >
              {saving ? "Salvando…" : "Salvar"}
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

/* ---------------------------- Alternatives ---------------------------- */

function AlternativesSection({ questionId }: { questionId: string }) {
  const { data, loading, error, reload } = useAsync(
    () => alternativesApi.list({ question_id: questionId, limit: 200 }),
    [questionId],
  );

  const alternatives = data ?? [];
  const [adding, setAdding] = useState(false);
  const [description, setDescription] = useState("");
  const [isCorrect, setIsCorrect] = useState(false);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  function openAdd() {
    setAdding(true);
    setDescription("");
    setIsCorrect(false);
    setFormError(null);
  }

  async function add(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setFormError(null);
    try {
      await alternativesApi.create({
        question_id: questionId,
        description: description.trim(),
        is_correct: isCorrect,
      });
      setAdding(false);
      reload();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSaving(false);
    }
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
        <form className="form mb-16" onSubmit={add}>
          <label className="field">
            <span className="field__label">Descrição</span>
            <input
              className="input"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              required
            />
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={isCorrect}
              onChange={(event) => setIsCorrect(event.target.checked)}
            />
            Esta é a alternativa correta
          </label>
          {formError ? <p className="error-text">{formError}</p> : null}
          <div className="form__actions">
            <button
              type="submit"
              className="btn btn--filled btn--sm"
              disabled={saving}
            >
              {saving ? "Salvando…" : "Adicionar alternativa"}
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

      {loading && !data ? (
        <p className="body-sm muted">Carregando alternativas…</p>
      ) : error && !data ? (
        <div className="notice notice--error">{error}</div>
      ) : alternatives.length === 0 ? (
        <p className="body-sm muted">Nenhuma alternativa cadastrada.</p>
      ) : (
        alternatives.map((alternative) => (
          <AlternativeItem
            key={alternative.id}
            alternative={alternative}
            onChanged={reload}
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
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await alternativesApi.update(alternative.id, {
        description: description.trim(),
        is_correct: isCorrect,
      });
      setEditing(false);
      onChanged();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function remove() {
    if (!window.confirm("Excluir esta alternativa?")) return;
    try {
      await alternativesApi.remove(alternative.id);
      onChanged();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  if (editing) {
    return (
      <form className="form mb-16" onSubmit={save}>
        <label className="field">
          <span className="field__label">Descrição</span>
          <input
            className="input"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            required
          />
        </label>
        <label className="checkbox">
          <input
            type="checkbox"
            checked={isCorrect}
            onChange={(event) => setIsCorrect(event.target.checked)}
          />
          Alternativa correta
        </label>
        {error ? <p className="error-text">{error}</p> : null}
        <div className="form__actions">
          <button
            type="submit"
            className="btn btn--filled btn--sm"
            disabled={saving}
          >
            {saving ? "Salvando…" : "Salvar"}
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
          onClick={() => void remove()}
        >
          Excluir
        </button>
      </div>
    </div>
  );
}
