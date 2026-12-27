/** Motivational messages and per-session dismissal helpers for spaced reviews. */

export const MOTIVATION_MESSAGES: readonly string[] = [
  "Você é capaz de dominar esse conteúdo! Revisar no momento certo transforma esforço em memória de longo prazo.",
  "Continue firme nos estudos — você já provou que é capaz. Poucos minutos de revisão hoje fazem toda a diferença.",
  "Cada revisão fortalece o que você construiu. Acredite na sua capacidade e siga no seu ritmo!",
  "Constância vence a pressa. Você tem total capacidade de aprender isso de verdade — revisitar o assunto agora fixa o conhecimento.",
  "Seu progresso até aqui mostra do que você é capaz. Voltar a este conteúdo hoje é o segredo para não esquecê-lo amanhã.",
];

export const FORGETTING_CURVE_STEPS = ["1 dia", "7 dias", "1 mês"] as const;

export function pickMotivationMessage(seed: string): string {
  let hash = 0;
  for (let i = 0; i < seed.length; i += 1) {
    hash = (hash * 31 + seed.charCodeAt(i)) >>> 0;
  }
  return MOTIVATION_MESSAGES[hash % MOTIVATION_MESSAGES.length];
}

function dismissKey(userId: string): string {
  return `study-sister.review-dismissed.${userId}`;
}

export function isReviewDismissedThisSession(userId: string): boolean {
  try {
    return sessionStorage.getItem(dismissKey(userId)) === "1";
  } catch {
    return false;
  }
}

export function dismissReviewForSession(userId: string): void {
  try {
    sessionStorage.setItem(dismissKey(userId), "1");
  } catch {
    /* ignore storage errors */
  }
}

export function clearReviewDismissed(userId: string): void {
  try {
    sessionStorage.removeItem(dismissKey(userId));
  } catch {
    /* ignore storage errors */
  }
}
