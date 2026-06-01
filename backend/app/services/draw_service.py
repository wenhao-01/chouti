from __future__ import annotations

import random

from app.schemas import DrawNextResponse, DrawState, Question
from app.services.config_repo import ConfigRepo
from app.services.question_repo import QuestionRepo


class DrawService:
    def __init__(self, question_repo: QuestionRepo, config_repo: ConfigRepo) -> None:
        self.question_repo = question_repo
        self.config_repo = config_repo

    def start_session(self) -> DrawState:
        return self.config_repo.reset_state()

    def finish_question(self, question_id: str) -> DrawState:
        state = self.config_repo.read_state()
        state.drawnQuestionIds = list(dict.fromkeys(state.drawnQuestionIds))

        if question_id:
            if question_id not in state.drawnQuestionIds:
                state.drawnQuestionIds.append(question_id)
            state.lastDrawnId = question_id

        self._sync_finished_flag(state)
        return self.config_repo.write_state(state)

    def next_question(self) -> DrawNextResponse:
        questions = self.question_repo.list_questions()
        config = self.config_repo.read_config()
        state = self.config_repo.read_state()
        state.drawnQuestionIds = list(dict.fromkeys(state.drawnQuestionIds))

        candidates = self._build_candidates(questions, config.selectedQuestionIds, state.drawnQuestionIds)
        if not candidates:
            state.finished = True
            self.config_repo.write_state(state)
            return DrawNextResponse(question=None, remainingCount=0, finished=True)

        selected = self._pick_weighted(candidates)
        if selected.id not in state.drawnQuestionIds:
            state.drawnQuestionIds.append(selected.id)
        state.lastDrawnId = selected.id

        question_for_display = selected.model_copy(deep=True)
        if config.optionShuffle and question_for_display.options:
            question_for_display.options = random.sample(question_for_display.options, len(question_for_display.options))

        remaining = len(self._build_candidates(questions, config.selectedQuestionIds, state.drawnQuestionIds))
        state.finished = remaining == 0
        self.config_repo.write_state(state)

        return DrawNextResponse(
            question=question_for_display,
            remainingCount=remaining,
            finished=state.finished,
        )

    def _build_candidates(
        self,
        questions: list[Question],
        selected_ids: list[str],
        drawn_ids: list[str],
    ) -> list[Question]:
        selected_pool = set(selected_ids)
        drawn_pool = set(drawn_ids)
        use_all = len(selected_pool) == 0

        return [
            item
            for item in questions
            if item.enabled
            and item.id not in drawn_pool
            and (use_all or item.id in selected_pool)
        ]

    def _pick_weighted(self, candidates: list[Question]) -> Question:
        weights = [max(0.0, float(item.weight)) for item in candidates]
        if sum(weights) <= 0:
            weights = [1.0 for _ in candidates]
        return random.choices(candidates, weights=weights, k=1)[0]

    def _sync_finished_flag(self, state: DrawState) -> None:
        questions = self.question_repo.list_questions()
        config = self.config_repo.read_config()
        remain = self._build_candidates(questions, config.selectedQuestionIds, state.drawnQuestionIds)
        state.finished = len(remain) == 0