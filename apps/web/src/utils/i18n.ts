import type { ActionType, LegalActionType, Street, Verdict } from "../api/types";

export const streetLabels: Record<Street, string> = {
  preflop: "Префлоп",
  flop: "Флоп",
  turn: "Терн",
  river: "Ривер",
};

export const actionLabels: Record<ActionType | LegalActionType, string> = {
  fold: "Фолд",
  check: "Чек",
  call: "Колл",
  bet: "Бет",
  raise: "Рейз",
  all_in: "Олл-ин",
  post_blind: "Блайнд",
  post_ante: "Анте",
};

export const verdictLabels: Record<Verdict, string> = {
  best: "Лучшее",
  plus_ev: "+EV",
  mixed: "Микс",
  minus_ev: "-EV",
  bad: "Плохо",
};

export const sourceLabels: Record<string, string> = {
  mock: "mock",
  cache: "кэш",
  solver: "solver",
  approx_model: "AI-модель",
};

export const healthLabels: Record<string, string> = {
  checking: "проверка",
  ok: "онлайн",
  offline: "недоступен",
};

export const jobStatusLabels: Record<string, string> = {
  queued: "в очереди",
  running: "считается",
  done: "готово",
  failed: "ошибка",
};

export function displayActionLabel(label: string): string {
  return label
    .replace(/^Fold$/, "Фолд")
    .replace(/^Check$/, "Чек")
    .replace(/^Call /, "Колл ")
    .replace(/^Raise /, "Рейз ")
    .replace(/^All-in /, "Олл-ин ")
    .replace(/^Bet (\d+)% pot$/, "Бет $1% банка");
}
