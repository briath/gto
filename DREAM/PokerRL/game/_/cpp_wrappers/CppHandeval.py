# Copyright (c) 2019 Eric Steinberger


import ctypes
import itertools
import os
from os.path import join as ospj

import numpy as np

from PokerRL._.CppWrapper import CppWrapper
from PokerRL.game._.rl_env.game_rules import HoldemRules


class CppHandeval(CppWrapper):

    def __init__(self):
        super().__init__(path_to_dll=ospj(os.path.dirname(os.path.realpath(__file__)),
                                          "lib_hand_eval." + self.CPP_LIB_FILE_ENDING))
        self._has_modern_holdem = hasattr(self._clib, "get_hand_rank_holdem")
        self._has_fhp3 = hasattr(self._clib, "get_hand_rank_fhp3")
        self._has_modern_batch = hasattr(self._clib, "get_hand_rank_all_hands_on_given_boards_holdem")
        self._has_legacy_holdem = hasattr(self._clib, "get_hand_rank_52_holdem")
        self._has_legacy_batch = hasattr(self._clib, "get_hand_rank_all_hands_on_given_boards_52_holdem")

        if self._has_modern_holdem:
            self._clib.get_hand_rank_holdem.argtypes = [
                self.ARR_2D_ARG_TYPE,
                self.ARR_2D_ARG_TYPE
            ]
            self._clib.get_hand_rank_holdem.restype = ctypes.c_int32

        if self._has_fhp3:
            self._clib.get_hand_rank_fhp3.argtypes = [
                self.ARR_2D_ARG_TYPE,
                self.ARR_2D_ARG_TYPE
            ]
            self._clib.get_hand_rank_fhp3.restype = ctypes.c_int32

        if self._has_modern_batch:
            self._clib.get_hand_rank_all_hands_on_given_boards_holdem.argtypes = [
                self.ARR_2D_ARG_TYPE,
                self.ARR_2D_ARG_TYPE,
                ctypes.c_int32,
                self.ARR_2D_ARG_TYPE,
                self.ARR_2D_ARG_TYPE
            ]
            self._clib.get_hand_rank_all_hands_on_given_boards_holdem.restype = None

        if self._has_legacy_holdem:
            self._clib.get_hand_rank_52_holdem.argtypes = [
                self.ARR_2D_ARG_TYPE,
                self.ARR_2D_ARG_TYPE
            ]
            self._clib.get_hand_rank_52_holdem.restype = ctypes.c_int32

        if self._has_legacy_batch:
            self._clib.get_hand_rank_all_hands_on_given_boards_52_holdem.argtypes = [
                self.ARR_2D_ARG_TYPE,
                self.ARR_2D_ARG_TYPE,
                ctypes.c_int32,
                self.ARR_2D_ARG_TYPE,
                self.ARR_2D_ARG_TYPE
            ]
            self._clib.get_hand_rank_all_hands_on_given_boards_52_holdem.restype = None

    def get_hand_rank_holdem(self, hand_2d, board_2d):
        """
        Args:
            hand_2d (np.ndarray(shape=[2,2], dtype=int8)):      [rank, suit], [rank, suit]]
            board_2d (np.ndarray(shape=[5,2], dtype=int8)):     [rank, suit], [rank, suit], ...]

        Returns:
            int: integer representing strength of the strongest 5card hand in the 7 cards. higher is better.
        """
        if self._has_modern_holdem:
            return self._clib.get_hand_rank_holdem(self.np_2d_arr_to_c(hand_2d), self.np_2d_arr_to_c(board_2d))
        if self._has_legacy_holdem and board_2d.shape[0] == 5:
            return self._clib.get_hand_rank_52_holdem(self.np_2d_arr_to_c(hand_2d), self.np_2d_arr_to_c(board_2d))
        return self._python_best_rank(hand_2d=hand_2d, board_2d=board_2d)

    def get_hand_rank_fhp3(self, hand_2d, board_2d):
        """
        Args:
            hand_2d (np.ndarray(shape=[2,2], dtype=int8)):      [rank, suit], [rank, suit]]
            board_2d (np.ndarray(shape=[3,2], dtype=int8)):     [rank, suit], [rank, suit], ...]

        Returns:
            int: integer representing strength of the strong 5card hand according to standard Texas Hold'em rules.
        """
        if self._has_fhp3:
            return self._clib.get_hand_rank_fhp3(self.np_2d_arr_to_c(hand_2d), self.np_2d_arr_to_c(board_2d))
        return self._python_best_rank(hand_2d=hand_2d, board_2d=board_2d)

    def get_hand_rank_all_hands_on_given_boards_holdem(self, boards_1d, lut_holder):
        """
        Args:
            boards_1d (np.ndarray(shape=[N, 5], dtype=int8)):   [[c1, c2, c3, c4, c5], [c1, c2, .., c5], ...}

        Returns:
            np.ndarray(shape=[N, RANGE_SIZE], dtype=int32):     hand_rank for each possible hand; -1 for
                                                                blocked on each of the given boards

        """
        assert len(boards_1d.shape) == 2
        assert boards_1d.shape[1] == 5
        hand_ranks = np.full(shape=(boards_1d.shape[0], HoldemRules.RANGE_SIZE), fill_value=-1, dtype=np.int32)
        if self._has_modern_batch:
            self._clib.get_hand_rank_all_hands_on_given_boards_holdem(
                self.np_2d_arr_to_c(hand_ranks),  # int32**
                self.np_2d_arr_to_c(boards_1d),  # int8**
                boards_1d.shape[0],  # int (number of boards)
                self.np_2d_arr_to_c(lut_holder.LUT_IDX_2_HOLE_CARDS),  # int8**
                self.np_2d_arr_to_c(lut_holder.LUT_1DCARD_2_2DCARD)  # int8**
            )
            return hand_ranks

        if self._has_legacy_batch:
            self._clib.get_hand_rank_all_hands_on_given_boards_52_holdem(
                self.np_2d_arr_to_c(hand_ranks),  # int32**
                self.np_2d_arr_to_c(boards_1d),  # int8**
                boards_1d.shape[0],  # int (number of boards)
                self.np_2d_arr_to_c(lut_holder.LUT_IDX_2_HOLE_CARDS),  # int8**
                self.np_2d_arr_to_c(lut_holder.LUT_1DCARD_2_2DCARD)  # int8**
            )
            return hand_ranks

        for b_idx, board_1d in enumerate(boards_1d):
            board_2d = lut_holder.get_2d_cards(board_1d)
            blocked = set(int(c) for c in board_1d)
            for range_idx, hand_1d in enumerate(lut_holder.LUT_IDX_2_HOLE_CARDS):
                if int(hand_1d[0]) in blocked or int(hand_1d[1]) in blocked:
                    continue
                hand_2d = lut_holder.get_2d_cards(hand_1d)
                hand_ranks[b_idx, range_idx] = self._python_best_rank(hand_2d=hand_2d, board_2d=board_2d)
        return hand_ranks

    @classmethod
    def _python_best_rank(cls, hand_2d, board_2d):
        cards = [tuple(map(int, c)) for c in np.concatenate((hand_2d, board_2d), axis=0)]
        return max(cls._rank_5cards(combo) for combo in itertools.combinations(cards, 5))

    @staticmethod
    def _encode(category, kickers):
        value = category
        for kicker in kickers:
            value = value * 13 + kicker
        for _ in range(5 - len(kickers)):
            value *= 13
        return int(value)

    @classmethod
    def _rank_5cards(cls, cards):
        ranks = sorted((c[0] for c in cards), reverse=True)
        suits = [c[1] for c in cards]
        counts = {r: ranks.count(r) for r in set(ranks)}
        count_rank_pairs = sorted(((cnt, rank) for rank, cnt in counts.items()), reverse=True)

        unique = sorted(set(ranks), reverse=True)
        straight_high = None
        if len(unique) == 5:
            if unique[0] - unique[-1] == 4:
                straight_high = unique[0]
            elif unique == [12, 3, 2, 1, 0]:
                straight_high = 3

        is_flush = len(set(suits)) == 1
        if is_flush and straight_high is not None:
            return cls._encode(8, [straight_high])

        if count_rank_pairs[0][0] == 4:
            quad = count_rank_pairs[0][1]
            kicker = max(r for r in ranks if r != quad)
            return cls._encode(7, [quad, kicker])

        if count_rank_pairs[0][0] == 3 and count_rank_pairs[1][0] == 2:
            return cls._encode(6, [count_rank_pairs[0][1], count_rank_pairs[1][1]])

        if is_flush:
            return cls._encode(5, ranks)

        if straight_high is not None:
            return cls._encode(4, [straight_high])

        if count_rank_pairs[0][0] == 3:
            trips = count_rank_pairs[0][1]
            kickers = sorted((r for r in ranks if r != trips), reverse=True)
            return cls._encode(3, [trips] + kickers)

        if count_rank_pairs[0][0] == 2 and count_rank_pairs[1][0] == 2:
            pairs = sorted([count_rank_pairs[0][1], count_rank_pairs[1][1]], reverse=True)
            kicker = max(r for r in ranks if r not in pairs)
            return cls._encode(2, pairs + [kicker])

        if count_rank_pairs[0][0] == 2:
            pair = count_rank_pairs[0][1]
            kickers = sorted((r for r in ranks if r != pair), reverse=True)
            return cls._encode(1, [pair] + kickers)

        return cls._encode(0, ranks)
