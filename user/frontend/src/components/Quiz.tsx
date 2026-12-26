import { useState } from "react";
import { answersApi, alternativesApi, questionsApi } from "../api";
import { errorMessage, useAsync } from "../hooks";
import type { Alternative, Answer, Content, Question } from "../types";
import { ErrorNotice } from "./states";

interface QuestionWithAlternatives {
  question: Question;
  alternatives: Alternative[];
}

interface QuestionState {
  selected?: string;
  result?: Answer;
  submitting?: boolean;
  error?: string;
}

const LETTERS = "ABCDEFGHIJ";

export function Quiz({ content, userId }: { content: Content; userId: string }) {
  const { data, loading, error, reload } = useAsync<QuestionWithAlternatives[]>(
    async () => {
      const questions = await questionsApi.list({
        content_id: content.id,
        is_active: true,
      });
      return Promise.all(
        questions.map(async (question) => ({
          question,
          alternatives: await alternativesApi.list({
            question_id: question.id,
          }),
        })),
      );
    },
    [content.id],
  );

  const [answers, setAnswers] = useState<Record<string, QuestionState>>({});

  function setQuestion(id: string, patch: Partial<QuestionState>) {
    setAnswers((prev) => ({ ...prev, [id]: { ...prev[id], ...patch } }));
  }

  async function submit(question: Question, alternativeId: string) {
    setQuestion(question.id, { submitting: true, error: undefined });
    try {
      const result = await answersApi.create({
        user_id: userId,
        question_id: question.id,
        alternative_id: alternativeId,
      });
      setQuestion(question.id, {
        selected: alternativeId,
        result,
        submitting: false,
      });
    } catch (err) {
      setQuestion(question.id, {
        submitting: false,
        error: errorMessage(err),
      });
    }
  }

  if (loading && !data) {
    return (
      <div className="panel">
        <div className="row">
          <span className="spinner" aria-hidden />
          <span className="body-sm muted">Carregando questões…</span>
        </div>
      </div>
    );
  }

  if (error && !data) {
    return <ErrorNotice message={error} onRetry={reload} />;
  }

  if (!data || data.length === 0) {
    return (
      <div className="panel">
        <div className="eyebrow eyebrow--muted">Questões</div>
        <p className="muted body-sm mt-8">
          Esta aula ainda não tem questões. Siga para a próxima quando estiver
          pronto.
        </p>
      </div>
    );
  }

  return (
    <section className="panel" aria-labelledby="quiz-heading">
      <div className="row row--between wrap mb-24">
        <h2 id="quiz-heading" className="subheading">
          Questões
        </h2>
        <span className="body-sm muted">
          {data.length} {data.length === 1 ? "questão" : "questões"} · tente
          quantas vezes quiser
        </span>
      </div>

      <div className="quiz">
        {data.map(({ question, alternatives }, questionIndex) => {
          const state = answers[question.id] ?? {};
          const answered = Boolean(state.result);
          return (
            <article key={question.id} className="question">
              <p className="question__statement">
                <span className="muted" style={{ marginRight: 8 }}>
                  {String(questionIndex + 1).padStart(2, "0")}
                </span>
                {question.statement}
              </p>

              <div className="alternatives" role="radiogroup">
                {alternatives.map((alternative, index) => {
                  const isSelected = state.selected === alternative.id;
                  let className = "alt";
                  if (answered) {
                    if (alternative.is_correct) className += " is-correct";
                    else if (isSelected) className += " is-wrong";
                  } else if (isSelected) {
                    className += " is-selected";
                  }
                  return (
                    <label key={alternative.id} className={className}>
                      <input
                        type="radio"
                        name={`q-${question.id}`}
                        value={alternative.id}
                        checked={isSelected}
                        onChange={() =>
                          setQuestion(question.id, {
                            selected: alternative.id,
                            result: undefined,
                            error: undefined,
                          })
                        }
                        disabled={state.submitting}
                      />
                      <span className="alt__key">{LETTERS[index] ?? index + 1}</span>
                      <span>{alternative.description}</span>
                    </label>
                  );
                })}
              </div>

              <div className="row wrap mt-16">
                <button
                  type="button"
                  className="btn btn--filled btn--sm"
                  disabled={!state.selected || state.submitting}
                  onClick={() => {
                    if (state.selected)
                      void submit(question, state.selected);
                  }}
                >
                  {state.submitting
                    ? "Enviando…"
                    : answered
                      ? "Responder de novo"
                      : "Responder"}
                </button>
                {answered ? (
                  <span className="body-sm muted">
                    Você pode escolher outra alternativa e tentar novamente.
                  </span>
                ) : null}
              </div>

              {state.error ? (
                <p className="error-text mt-8">{state.error}</p>
              ) : null}

              {state.result ? (
                <div
                  className={
                    state.result.is_correct
                      ? "feedback feedback--correct"
                      : "feedback feedback--wrong"
                  }
                >
                  <strong>
                    {state.result.is_correct
                      ? "Resposta correta."
                      : "Ainda não é essa."}
                  </strong>{" "}
                  {state.result.is_correct
                    ? "Boa — o conceito ficou claro."
                    : "A alternativa correta está destacada acima. Revise e tente outra vez."}
                  {question.explanation ? (
                    <p style={{ marginTop: 8 }}>{question.explanation}</p>
                  ) : null}
                </div>
              ) : null}
            </article>
          );
        })}
      </div>
    </section>
  );
}
