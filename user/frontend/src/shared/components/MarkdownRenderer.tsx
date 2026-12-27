import { Fragment, useState, type ReactNode } from "react";

export interface MarkdownHeading {
  id: string;
  level: number;
  text: string;
}

function slugify(text: string): string {
  return (
    text
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/[^a-z0-9\s-]/g, "")
      .trim()
      .replace(/\s+/g, "-")
      .replace(/-+/g, "-") || "secao"
  );
}

function stripInlineFormatting(text: string): string {
  return text
    .replace(/!\[([^\]]*)\]\([^)]+\)/g, "$1")
    .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
    .replace(/`([^`]+)`/g, "$1")
    .replace(/(\*\*\*|___|\*\*|__|~~|==|\*|_)/g, "")
    .trim();
}

export function extractMarkdownHeadings(markdown: string): MarkdownHeading[] {
  const headings: MarkdownHeading[] = [];
  const used = new Map<string, number>();
  const lines = markdown.replace(/\r\n?/g, "\n").split("\n");
  let inFence = false;

  for (const line of lines) {
    if (/^\s*```/.test(line)) {
      inFence = !inFence;
      continue;
    }
    if (inFence) continue;
    const match = line.match(/^(#{1,3})\s+(.+?)\s*#*\s*$/);
    if (!match) continue;
    const level = match[1].length;
    const text = stripInlineFormatting(match[2]);
    if (!text) continue;
    const base = slugify(text);
    const count = used.get(base) ?? 0;
    used.set(base, count + 1);
    const id = count === 0 ? base : `${base}-${count + 1}`;
    headings.push({ id, level, text });
  }
  return headings;
}

function isSafeUrl(url: string): boolean {
  const trimmed = url.trim().toLowerCase();
  return (
    trimmed.startsWith("http://") ||
    trimmed.startsWith("https://") ||
    trimmed.startsWith("mailto:") ||
    trimmed.startsWith("#") ||
    trimmed.startsWith("/")
  );
}

const INLINE_PATTERN =
  /!\[([^\]]*)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)|\[([^\]]+)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)|`([^`]+)`|\*\*\*([^*]+)\*\*\*|\*\*([^*]+)\*\*|__([^_]+)__|~~([^~]+)~~|==([^=]+)==|\*([^*\n]+)\*|_([^_\n]+)_/;

function renderInline(text: string, keyPrefix: string): ReactNode[] {
  const nodes: ReactNode[] = [];
  let remaining = text;
  let idx = 0;

  while (remaining.length > 0) {
    const match = INLINE_PATTERN.exec(remaining);
    if (!match) {
      nodes.push(remaining);
      break;
    }

    if (match.index > 0) {
      nodes.push(remaining.slice(0, match.index));
    }

    const key = `${keyPrefix}-${idx++}`;

    if (match[0].startsWith("![")) {
      const alt = match[1] ?? "";
      const src = match[2] ?? "";
      const title = match[3];
      if (isSafeUrl(src)) {
        nodes.push(
          <img
            key={key}
            src={src}
            alt={alt}
            title={title}
            className="md-img"
            loading="lazy"
          />,
        );
      } else {
        nodes.push(alt);
      }
    } else if (match[0].startsWith("[")) {
      const label = match[4] ?? "";
      const href = match[5] ?? "";
      const title = match[6];
      if (isSafeUrl(href)) {
        const external = /^https?:\/\//i.test(href);
        nodes.push(
          <a
            key={key}
            href={href}
            title={title}
            className="md-link"
            target={external ? "_blank" : undefined}
            rel={external ? "noreferrer noopener" : undefined}
          >
            {renderInline(label, key)}
          </a>,
        );
      } else {
        nodes.push(label);
      }
    } else if (match[7] !== undefined) {
      nodes.push(
        <code key={key} className="md-code-inline">
          {match[7]}
        </code>,
      );
    } else if (match[8] !== undefined) {
      nodes.push(
        <strong key={key}>
          <em>{renderInline(match[8], key)}</em>
        </strong>,
      );
    } else if (match[9] !== undefined || match[10] !== undefined) {
      nodes.push(
        <strong key={key}>
          {renderInline(match[9] ?? match[10], key)}
        </strong>,
      );
    } else if (match[11] !== undefined) {
      nodes.push(<del key={key}>{renderInline(match[11], key)}</del>);
    } else if (match[12] !== undefined) {
      nodes.push(
        <mark key={key} className="md-mark">
          {renderInline(match[12], key)}
        </mark>,
      );
    } else if (match[13] !== undefined || match[14] !== undefined) {
      nodes.push(
        <em key={key}>{renderInline(match[13] ?? match[14], key)}</em>,
      );
    }

    remaining = remaining.slice(match.index + match[0].length);
  }

  return nodes;
}

function renderLinesWithBreaks(lines: string[], keyPrefix: string): ReactNode {
  return lines.map((line, i) => {
    const hardBreak = / {2}$/.test(line);
    const cleaned = hardBreak ? line.slice(0, -2) : line;
    const isLast = i === lines.length - 1;
    return (
      <Fragment key={`${keyPrefix}-l-${i}`}>
        {renderInline(cleaned, `${keyPrefix}-l-${i}`)}
        {!isLast ? (hardBreak ? <br /> : " ") : null}
      </Fragment>
    );
  });
}

function CodeBlock({ language, code }: { language: string; code: string }) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard API may be unavailable in non-HTTPS contexts
    }
  }

  return (
    <div className="md-code-block">
      <div className="md-code-block__head">
        <span className="md-code-block__lang">{language || "código"}</span>
        <button
          type="button"
          className="md-code-block__copy"
          onClick={() => void handleCopy()}
        >
          {copied ? "Copiado" : "Copiar"}
        </button>
      </div>
      <pre>
        <code>{code}</code>
      </pre>
    </div>
  );
}

type TableAlign = "left" | "center" | "right";

function splitTableRow(line: string): string[] {
  const trimmed = line.trim().replace(/^\|/, "").replace(/\|$/, "");
  return trimmed.split("|").map((cell) => cell.trim());
}

function isTableSeparator(line: string): boolean {
  const trimmed = line.trim();
  if (!trimmed.includes("|")) return false;
  const cells = splitTableRow(trimmed);
  return (
    cells.length > 0 &&
    cells.every((cell) => /^:?-{3,}:?$/.test(cell.replace(/\s+/g, "")))
  );
}

function parseTableAlignments(line: string): TableAlign[] {
  return splitTableRow(line).map((cell) => {
    const c = cell.replace(/\s+/g, "");
    if (c.startsWith(":") && c.endsWith(":")) return "center";
    if (c.endsWith(":")) return "right";
    return "left";
  });
}

function isHorizontalRule(line: string): boolean {
  return /^\s*(?:[-*_]\s*){3,}$/.test(line);
}

function isUnorderedItem(line: string): RegExpMatchArray | null {
  return line.match(/^(\s*)[-*+]\s+(.*)$/);
}

function isOrderedItem(line: string): RegExpMatchArray | null {
  return line.match(/^(\s*)\d+\.\s+(.*)$/);
}

function isBlockStart(line: string, nextLine?: string): boolean {
  if (!line.trim()) return true;
  if (/^\s*```/.test(line)) return true;
  if (/^#{1,6}\s+/.test(line)) return true;
  if (/^\s*>\s?/.test(line)) return true;
  if (isHorizontalRule(line)) return true;
  if (isUnorderedItem(line) || isOrderedItem(line)) return true;
  if (line.includes("|") && nextLine && isTableSeparator(nextLine)) return true;
  return false;
}

function renderBlocks(
  lines: string[],
  keyPrefix: string,
  headingCounts: Map<string, number>,
): ReactNode[] {
  const elements: ReactNode[] = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];

    // Blank line
    if (!line.trim()) {
      i += 1;
      continue;
    }

    // Fenced code block
    const fenceMatch = line.match(/^\s*```([a-zA-Z0-9_+-]*)\s*$/);
    if (fenceMatch) {
      const lang = fenceMatch[1] ?? "";
      const codeLines: string[] = [];
      i += 1;
      while (i < lines.length && !/^\s*```\s*$/.test(lines[i])) {
        codeLines.push(lines[i]);
        i += 1;
      }
      if (i < lines.length) i += 1;
      elements.push(
        <CodeBlock
          key={`${keyPrefix}-code-${i}`}
          language={lang}
          code={codeLines.join("\n")}
        />,
      );
      continue;
    }

    // Heading
    const headingMatch = line.match(/^(#{1,6})\s+(.+?)\s*#*\s*$/);
    if (headingMatch) {
      const level = headingMatch[1].length;
      const rawText = headingMatch[2];
      const plain = stripInlineFormatting(rawText);
      const base = slugify(plain);
      const count = headingCounts.get(base) ?? 0;
      headingCounts.set(base, count + 1);
      const id = count === 0 ? base : `${base}-${count + 1}`;
      const Tag = `h${level}` as keyof JSX.IntrinsicElements;
      elements.push(
        <Tag key={`${keyPrefix}-h-${i}`} id={id} className={`md-h${level}`}>
          {renderInline(rawText, `${keyPrefix}-h-${i}`)}
        </Tag>,
      );
      i += 1;
      continue;
    }

    // Horizontal rule
    if (isHorizontalRule(line)) {
      elements.push(<hr key={`${keyPrefix}-hr-${i}`} className="md-hr" />);
      i += 1;
      continue;
    }

    // Blockquote
    if (/^\s*>\s?/.test(line)) {
      const quoteLines: string[] = [];
      while (i < lines.length && /^\s*>\s?/.test(lines[i])) {
        quoteLines.push(lines[i].replace(/^\s*>\s?/, ""));
        i += 1;
      }
      elements.push(
        <blockquote key={`${keyPrefix}-bq-${i}`} className="md-blockquote">
          {renderBlocks(quoteLines, `${keyPrefix}-bq-${i}`, headingCounts)}
        </blockquote>,
      );
      continue;
    }

    // GFM Table
    if (
      line.includes("|") &&
      i + 1 < lines.length &&
      isTableSeparator(lines[i + 1])
    ) {
      const headers = splitTableRow(line);
      const alignments = parseTableAlignments(lines[i + 1]);
      i += 2;
      const bodyRows: string[][] = [];
      while (
        i < lines.length &&
        lines[i].trim() &&
        lines[i].includes("|") &&
        !isBlockStart(lines[i], lines[i + 1])
      ) {
        bodyRows.push(splitTableRow(lines[i]));
        i += 1;
      }
      elements.push(
        <div key={`${keyPrefix}-tbl-${i}`} className="md-table-wrap">
          <table className="md-table">
            <thead>
              <tr>
                {headers.map((cell, colIdx) => (
                  <th
                    key={colIdx}
                    style={{ textAlign: alignments[colIdx] ?? "left" }}
                  >
                    {renderInline(cell, `${keyPrefix}-th-${i}-${colIdx}`)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {bodyRows.map((row, rowIdx) => (
                <tr key={rowIdx}>
                  {headers.map((_, colIdx) => (
                    <td
                      key={colIdx}
                      style={{ textAlign: alignments[colIdx] ?? "left" }}
                    >
                      {renderInline(
                        row[colIdx] ?? "",
                        `${keyPrefix}-td-${i}-${rowIdx}-${colIdx}`,
                      )}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>,
      );
      continue;
    }

    // Lists (unordered or ordered)
    const ulMatch = isUnorderedItem(line);
    const olMatch = isOrderedItem(line);
    if (ulMatch || olMatch) {
      const ordered = Boolean(olMatch);
      const baseIndent = (ordered ? olMatch![1] : ulMatch![1]).length;
      const items: { content: string; nested: string[] }[] = [];

      while (i < lines.length) {
        const current = lines[i];
        if (!current.trim()) {
          // Stop list if next non-empty line is not a list item or nested continuation
          const next = lines[i + 1];
          if (!next) break;
          const nextMatch = ordered
            ? isOrderedItem(next)
            : isUnorderedItem(next);
          if (nextMatch && nextMatch[1].length === baseIndent) {
            i += 1;
            continue;
          }
          break;
        }

        const sameMatch = ordered
          ? isOrderedItem(current)
          : isUnorderedItem(current);
        if (sameMatch && sameMatch[1].length === baseIndent) {
          items.push({ content: sameMatch[2], nested: [] });
          i += 1;
          continue;
        }

        // Indented continuation or nested list
        const indentMatch = current.match(/^(\s+)/);
        if (indentMatch && indentMatch[1].length > baseIndent && items.length) {
          items[items.length - 1].nested.push(
            current.slice(Math.min(indentMatch[1].length, baseIndent + 2)),
          );
          i += 1;
          continue;
        }

        break;
      }

      const ListTag = ordered ? "ol" : "ul";
      elements.push(
        <ListTag
          key={`${keyPrefix}-list-${i}`}
          className={ordered ? "md-ol" : "md-ul"}
        >
          {items.map((item, itemIdx) => {
            const taskMatch = !ordered
              ? item.content.match(/^\[( |x|X)\]\s+(.*)$/)
              : null;
            return (
              <li
                key={itemIdx}
                className={taskMatch ? "md-task-item" : undefined}
              >
                {taskMatch ? (
                  <>
                    <span
                      className={
                        taskMatch[1].toLowerCase() === "x"
                          ? "md-checkbox is-checked"
                          : "md-checkbox"
                      }
                      aria-hidden
                    >
                      {taskMatch[1].toLowerCase() === "x" ? "✓" : ""}
                    </span>
                    <span>
                      {renderInline(
                        taskMatch[2],
                        `${keyPrefix}-li-${i}-${itemIdx}`,
                      )}
                    </span>
                  </>
                ) : (
                  renderInline(
                    item.content,
                    `${keyPrefix}-li-${i}-${itemIdx}`,
                  )
                )}
                {item.nested.length > 0
                  ? renderBlocks(
                      item.nested,
                      `${keyPrefix}-nested-${i}-${itemIdx}`,
                      headingCounts,
                    )
                  : null}
              </li>
            );
          })}
        </ListTag>,
      );
      continue;
    }

    // Paragraph
    const paragraphLines: string[] = [];
    while (
      i < lines.length &&
      !isBlockStart(lines[i], lines[i + 1])
    ) {
      paragraphLines.push(lines[i]);
      i += 1;
    }
    if (paragraphLines.length > 0) {
      elements.push(
        <p key={`${keyPrefix}-p-${i}`} className="md-p">
          {renderLinesWithBreaks(paragraphLines, `${keyPrefix}-p-${i}`)}
        </p>,
      );
    } else {
      // Fallback for single unparsed line so we never loop infinitely
      elements.push(
        <p key={`${keyPrefix}-p-${i}`} className="md-p">
          {renderInline(line, `${keyPrefix}-p-${i}`)}
        </p>,
      );
      i += 1;
    }
  }

  return elements;
}

export function MarkdownRenderer({ content }: { content: string }) {
  const lines = content.replace(/\r\n?/g, "\n").split("\n");
  const headingCounts = new Map<string, number>();

  return (
    <div className="markdown-body">
      {renderBlocks(lines, "md", headingCounts)}
    </div>
  );
}
