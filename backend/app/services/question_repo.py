from __future__ import annotations

from pathlib import Path

from app.schemas import ImportResult, Question
from app.services.json_storage import atomic_write_json, read_json


class QuestionRepo:
    def __init__(self, file_path: Path) -> None:
        self.file_path = file_path

    def list_questions(self) -> list[Question]:
        raw = read_json(self.file_path, [])
        if not isinstance(raw, list):
            raw = []
        items: list[Question] = []
        for row in raw:
            try:
                items.append(Question.model_validate(row))
            except Exception:
                continue
        return sorted(items, key=lambda q: q.id)

    def save_questions(self, questions: list[Question]) -> None:
        atomic_write_json(self.file_path, [item.model_dump() for item in questions])

    def upsert(self, question: Question) -> Question:
        questions = self.list_questions()
        index = next((i for i, q in enumerate(questions) if q.id == question.id), None)
        if index is None:
            questions.append(question)
        else:
            questions[index] = question
        self.save_questions(questions)
        return question

    def delete(self, question_id: str) -> bool:
        questions = self.list_questions()
        filtered = [item for item in questions if item.id != question_id]
        if len(filtered) == len(questions):
            return False
        self.save_questions(filtered)
        return True

    def import_questions(self, incoming: list[Question], merge: bool = True) -> ImportResult:
        if not merge:
            unique_map = {item.id: item for item in incoming}
            final_items = list(unique_map.values())
            self.save_questions(final_items)
            return ImportResult(inserted=len(final_items), total=len(final_items))

        questions = self.list_questions()
        pool = {item.id: item for item in questions}
        inserted = 0
        for item in incoming:
            if item.id not in pool:
                inserted += 1
            pool[item.id] = item

        final_items = list(pool.values())
        self.save_questions(final_items)
        return ImportResult(inserted=inserted, total=len(final_items))