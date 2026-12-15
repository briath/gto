import type { PokerSituation, SolverSettings } from "./api/types";

export interface SituationPreset {
  id: string;
  name: string;
  description: string;
  situation: PokerSituation;
}

export interface SolverSettingsPreset {
  id: string;
  name: string;
  description: string;
  settings: SolverSettings;
}

const defaultIpRange =
  "AA,KK,QQ,JJ,TT,99:0.75,88:0.75,77:0.5,66:0.25,55:0.25,AK,AQs,AQo:0.75,AJs,AJo:0.5,ATs:0.75,A6s:0.25,A5s:0.75,A4s:0.75,A3s:0.5,A2s:0.5,KQs,KQo:0.5,KJs,KTs:0.75,K5s:0.25,K4s:0.25,QJs:0.75,QTs:0.75,Q9s:0.5,JTs:0.75,J9s:0.75,J8s:0.75,T9s:0.75,T8s:0.75,T7s:0.75,98s:0.75,97s:0.75,96s:0.5,87s:0.75,86s:0.5,85s:0.5,76s:0.75,75s:0.5,65s:0.75,64s:0.5,54s:0.75,53s:0.5,43s:0.5";

const defaultOopRange =
  "QQ:0.5,JJ:0.75,TT,99,88,77,66,55,44,33,22,AKo:0.25,AQs,AQo:0.75,AJs,AJo:0.75,ATs,ATo:0.75,A9s,A8s,A7s,A6s,A5s,A4s,A3s,A2s,KQ,KJ,KTs,KTo:0.5,K9s,K8s,K7s,K6s,K5s,K4s:0.5,K3s:0.5,K2s:0.5,QJ,QTs,Q9s,Q8s,Q7s,JTs,JTo:0.5,J9s,J8s,T9s,T8s,T7s,98s,97s,96s,87s,86s,76s,75s,65s,64s,54s,53s,43s";

export const defaultSolverSettings: SolverSettings = {
  ip_range: defaultIpRange,
  oop_range: defaultOopRange,
  bet_sizes: [0.33, 0.75],
  raise_sizes: [2.5, 3.0],
  all_in_enabled: true,
  allin_threshold: null,
  accuracy: 0.01,
  max_iteration: 100,
  threads: 4,
  dump_rounds: 1,
};

export const solverSettingsPresets: SolverSettingsPreset[] = [
  {
    id: "btn-bb-srp-default",
    name: "BTN vs BB SRP",
    description: "Базовые диапазоны и два размера c-bet.",
    settings: defaultSolverSettings,
  },
  {
    id: "tight-tournament",
    name: "Tight tournament",
    description: "Более узкий IP range и компактное дерево.",
    settings: {
      ...defaultSolverSettings,
      ip_range: "AA,KK,QQ,JJ,TT,99,88,77,AK,AQs,AQo,AJs,KQs,KJs,QJs,JTs,T9s,98s",
      oop_range: "QQ,JJ,TT,99,88,77,66,55,AQs,AQo,AJs,ATs,KQs,KJs,QJs,JTs,T9s,98s,87s",
      bet_sizes: [0.33, 0.6],
      raise_sizes: [2.5],
    },
  },
  {
    id: "wide-chip-ev",
    name: "Loose chipEV",
    description: "Шире диапазоны и больше давления крупным бетом.",
    settings: {
      ...defaultSolverSettings,
      bet_sizes: [0.25, 0.75, 1.25],
      raise_sizes: [2.5, 4.0],
    },
  },
];

const headsUpPlayers = [
  { seat: 0, stack: 32, is_active: true, position: "BTN" },
  { seat: 1, stack: 28, is_active: true, position: "BB" },
  { seat: 2, stack: 0, is_active: false, position: "UTG" },
  { seat: 3, stack: 0, is_active: false, position: "HJ" },
  { seat: 4, stack: 0, is_active: false, position: "CO" },
  { seat: 5, stack: 0, is_active: false, position: "SB" },
];

export const presets: SituationPreset[] = [
  {
    id: "hu-flop-cbet",
    name: "HU c-bet на флопе",
    description: "Баттон с инициативой на сухом Q-high флопе.",
    situation: {
      hero_cards: ["As", "Qs"],
      board_cards: ["Qh", "7s", "3d"],
      players: headsUpPlayers,
      hero_seat: 0,
      acting_seat: 0,
      button_seat: 0,
      small_blind: 0.5,
      big_blind: 1,
      ante: 0,
      pot_size: 6.5,
      current_bet: 0,
      street: "flop",
      action_history: [{ player_seat: 1, street: "flop", action_type: "check", amount: 0 }],
    },
  },
  {
    id: "btn-vs-bb-srp",
    name: "BTN против BB SRP",
    description: "Single raised pot, баттон действует после чека BB.",
    situation: {
      hero_cards: ["Kh", "Jh"],
      board_cards: ["Ks", "8c", "4d"],
      players: headsUpPlayers,
      hero_seat: 0,
      acting_seat: 0,
      button_seat: 0,
      small_blind: 0.5,
      big_blind: 1,
      ante: 0.125,
      pot_size: 5.75,
      current_bet: 0,
      street: "flop",
      action_history: [{ player_seat: 1, street: "flop", action_type: "check", amount: 0 }],
    },
  },
  {
    id: "bb-facing-cbet",
    name: "BB против c-bet",
    description: "Большой блайнд против продолженной ставки в полбанка.",
    situation: {
      hero_cards: ["9s", "8s"],
      board_cards: ["Ts", "7d", "2c"],
      players: headsUpPlayers.map((player) =>
        player.seat === 1 ? { ...player, stack: 26.5 } : { ...player, stack: 31 },
      ),
      hero_seat: 1,
      acting_seat: 1,
      button_seat: 0,
      small_blind: 0.5,
      big_blind: 1,
      ante: 0,
      pot_size: 9.75,
      current_bet: 3.25,
      street: "flop",
      action_history: [{ player_seat: 0, street: "flop", action_type: "bet", amount: 3.25 }],
    },
  },
  {
    id: "preflop-open",
    name: "Префлоп open",
    description: "Турнирный 6-max open-спот с cutoff.",
    situation: {
      hero_cards: ["Ad", "Jd"],
      board_cards: [],
      players: [
        { seat: 0, stack: 42, is_active: true, position: "BTN" },
        { seat: 1, stack: 36, is_active: true, position: "SB" },
        { seat: 2, stack: 29, is_active: true, position: "BB" },
        { seat: 3, stack: 18, is_active: true, position: "UTG" },
        { seat: 4, stack: 24, is_active: true, position: "HJ" },
        { seat: 5, stack: 31, is_active: true, position: "CO" },
      ],
      hero_seat: 5,
      acting_seat: 5,
      button_seat: 0,
      small_blind: 0.5,
      big_blind: 1,
      ante: 0.125,
      pot_size: 2.25,
      current_bet: 0,
      street: "preflop",
      action_history: [],
    },
  },
];
