import type { Content } from "../../../shared/api/types";
import { isDirectVideo, toEmbedUrl } from "../../../shared/lib/media";

function Placeholder({ label }: { label: string }) {
  return (
    <div className="media">
      <div className="media__placeholder">
        <span className="dot" aria-hidden />
        <span>{label}</span>
      </div>
    </div>
  );
}

export function LessonMedia({ content }: { content: Content }) {
  const url = content.video_url?.trim() || null;

  if (content.content_type === "VIDEO") {
    if (!url) return <Placeholder label="Esta aula ainda não tem vídeo." />;

    const embed = toEmbedUrl(url);
    if (embed) {
      return (
        <div className="media">
          <iframe
            src={embed}
            title={content.title}
            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
            allowFullScreen
          />
        </div>
      );
    }
    if (isDirectVideo(url)) {
      return (
        <div className="media">
          <video controls preload="metadata" src={url}>
            Seu navegador não suporta vídeo.
          </video>
        </div>
      );
    }
    return (
      <div className="media">
        <iframe src={url} title={content.title} allowFullScreen />
      </div>
    );
  }

  if (content.content_type === "PDF") {
    if (!url) return <Placeholder label="PDF ainda não disponível." />;
    return (
      <div className="media media--flat">
        <iframe src={url} title={content.title} />
        <div className="mt-16">
          <a
            className="btn btn--outline btn--sm"
            href={url}
            target="_blank"
            rel="noreferrer"
          >
            Abrir PDF em nova aba
          </a>
        </div>
      </div>
    );
  }

  if (content.content_type === "EXTERNAL_LINK") {
    return (
      <div className="media--flat card">
        <div className="eyebrow eyebrow--muted">Link externo</div>
        <p className="mt-16" style={{ fontSize: 19, lineHeight: 1.5 }}>
          Este material continua em outro site.
        </p>
        {url ? (
          <a
            className="btn btn--outline mt-24"
            href={url}
            target="_blank"
            rel="noreferrer"
          >
            Abrir material
          </a>
        ) : (
          <p className="muted body-sm mt-16">Nenhum endereço cadastrado.</p>
        )}
      </div>
    );
  }

  return (
    <div className="media--flat card">
      <div className="eyebrow eyebrow--muted">Leitura</div>
      <p
        className="mt-16"
        style={{ fontSize: 20, lineHeight: 1.55, whiteSpace: "pre-wrap" }}
      >
        {content.description || "Sem texto adicionado a esta aula."}
      </p>
    </div>
  );
}
