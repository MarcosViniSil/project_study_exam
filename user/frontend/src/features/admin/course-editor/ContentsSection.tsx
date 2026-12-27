import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { contentsApi } from "../../../shared/api/endpoints";
import type { Content, ContentType } from "../../../shared/api/types";
import {
  CONTENT_TYPE_LABEL,
  CONTENT_TYPES,
  errorMessage,
} from "../../../shared/lib/format";
import { QuestionsSection } from "./QuestionsSection";

function nextPosition(items: { position: number }[]): number {
  return items.length ? Math.max(...items.map((i) => i.position)) + 1 : 0;
}

export function ContentsSection({ subjectId }: { subjectId: string }) {
  const queryClient = useQueryClient();
  const queryKey = ["contents", subjectId] as const;

  const { data = [], isLoading, error } = useQuery({
    queryKey,
    queryFn: () => contentsApi.list({ subject_id: subjectId, limit: 200 }),
  });

  const contents = [...data].sort((a, b) => a.position - b.position);
  const [adding, setAdding] = useState(false);
  const [title, setTitle] = useState("");
  const [contentType, setContentType] = useState<ContentType>("VIDEO");
  const [videoUrl, setVideoUrl] = useState("");
  const [summaryPath, setSummaryPath] = useState("");
  const [position, setPosition] = useState("");

  const createMutation = useMutation({
    mutationFn: () =>
      contentsApi.create({
        subject_id: subjectId,
        title: title.trim(),
        content_type: contentType,
        video_url: videoUrl.trim() || null,
        summary_path: summaryPath.trim() || null,
        position: Number(position),
        is_active: true,
      }),
    onSuccess: () => {
      setAdding(false);
      queryClient.invalidateQueries({ queryKey });
    },
  });

  function openAdd() {
    setAdding(true);
    setTitle("");
    setContentType("VIDEO");
    setVideoUrl("");
    setSummaryPath("");
    setPosition(String(nextPosition(contents)));
    createMutation.reset();
  }

  function handleAdd(event: FormEvent) {
    event.preventDefault();
    createMutation.mutate();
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
        <form className="form mb-16" onSubmit={handleAdd}>
          <div className="form-grid">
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
              <span className="field__label">Tipo</span>
              <select
                className="select"
                value={contentType}
                onChange={(e) => setContentType(e.target.value as ContentType)}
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
                onChange={(e) => setVideoUrl(e.target.value)}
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
                onChange={(e) => setPosition(e.target.value)}
                required
              />
            </label>
          </div>
          <label className="field">
            <span className="field__label">Caminho do resumo (.md)</span>
            <input
              className="input"
              value={summaryPath}
              onChange={(e) => setSummaryPath(e.target.value)}
              placeholder="id_do_video/summary/id_do_video.md"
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
              {createMutation.isPending ? "Salvando…" : "Adicionar aula"}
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

      {isLoading && contents.length === 0 ? (
        <p className="body-sm muted">Carregando aulas…</p>
      ) : error && contents.length === 0 ? (
        <div className="notice notice--error">{errorMessage(error)}</div>
      ) : contents.length === 0 ? (
        <p className="body-sm muted">Nenhuma aula nesta disciplina.</p>
      ) : (
        contents.map((content) => (
          <ContentItem
            key={content.id}
            content={content}
            onChanged={() => queryClient.invalidateQueries({ queryKey })}
          />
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
  const [summaryPath, setSummaryPath] = useState(content.summary_path ?? "");
  const [position, setPosition] = useState(String(content.position));
  const [isActive, setIsActive] = useState(content.is_active);

  const updateMutation = useMutation({
    mutationFn: () =>
      contentsApi.update(content.id, {
        title: title.trim(),
        description: description.trim() || null,
        content_type: contentType,
        video_url: videoUrl.trim() || null,
        summary_path: summaryPath.trim() || null,
        position: Number(position),
        is_active: isActive,
      }),
    onSuccess: () => {
      setEditing(false);
      onChanged();
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => contentsApi.remove(content.id),
    onSuccess: onChanged,
  });

  function save(event: FormEvent) {
    event.preventDefault();
    updateMutation.mutate();
  }

  function remove() {
    if (window.confirm(`Excluir a aula "${content.title}" e suas questões?`)) {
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
          {String(content.position).padStart(2, "0")} · {content.title}
          {!content.is_active ? " (inativa)" : ""}
        </span>
      </summary>

      <div className="row wrap mb-16">
        <button
          type="button"
          className="btn btn--ghost btn--sm"
          onClick={() => setEditing((v) => !v)}
        >
          {editing ? "Fechar edição" : "Editar aula"}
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
          <div className="form-grid">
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
              <span className="field__label">Tipo</span>
              <select
                className="select"
                value={contentType}
                onChange={(e) => setContentType(e.target.value as ContentType)}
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
              onChange={(e) => setDescription(e.target.value)}
            />
          </label>
          <div className="form-grid">
            <label className="field">
              <span className="field__label">URL do conteúdo</span>
              <input
                className="input"
                value={videoUrl}
                onChange={(e) => setVideoUrl(e.target.value)}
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
          </div>
          <label className="field">
            <span className="field__label">Caminho do resumo (.md)</span>
            <input
              className="input"
              value={summaryPath}
              onChange={(e) => setSummaryPath(e.target.value)}
              placeholder="id_do_video/summary/id_do_video.md"
            />
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={isActive}
              onChange={(e) => setIsActive(e.target.checked)}
            />
            Aula visível no app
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

      {open ? <QuestionsSection contentId={content.id} /> : null}
    </details>
  );
}
