from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.schemas import (
    DrawConfig,
    DrawNextResponse,
    DrawSnapshotResponse,
    DrawState,
    ImportQuestionsRequest,
    Question,
    QuestionListResponse,
)
from app.services.config_repo import ConfigRepo
from app.services.draw_service import DrawService
from app.services.question_repo import QuestionRepo

if getattr(sys, "frozen", False):
    RUNTIME_DIR = Path(sys.executable).resolve().parent
    DATA_DIR = RUNTIME_DIR / "data"
    WEB_DIR = RUNTIME_DIR / "web"
else:
    PROJECT_ROOT = Path(__file__).resolve().parents[2]
    BACKEND_DIR = PROJECT_ROOT / "backend"
    DATA_DIR = BACKEND_DIR / "data"
    WEB_DIR = PROJECT_ROOT / "frontend" / "dist"

DATA_DIR.mkdir(parents=True, exist_ok=True)
QUESTIONS_PATH = DATA_DIR / "questions.json"
CONFIG_PATH = DATA_DIR / "config.json"
SESSION_PATH = DATA_DIR / "session.json"

question_repo = QuestionRepo(QUESTIONS_PATH)
config_repo = ConfigRepo(CONFIG_PATH, SESSION_PATH)
draw_service = DrawService(question_repo, config_repo)

app = FastAPI(title="Quiz Draw System API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/questions", response_model=QuestionListResponse)
def list_questions() -> QuestionListResponse:
    return QuestionListResponse(items=question_repo.list_questions())


@app.post("/api/questions", response_model=Question)
def create_or_update_question(payload: Question) -> Question:
    return question_repo.upsert(payload)


@app.put("/api/questions/{question_id}", response_model=Question)
def update_question(question_id: str, payload: Question) -> Question:
    if question_id != payload.id:
        raise HTTPException(status_code=400, detail="question_id 与 payload.id 不一致")
    return question_repo.upsert(payload)


@app.delete("/api/questions/{question_id}")
def delete_question(question_id: str) -> dict[str, bool]:
    deleted = question_repo.delete(question_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="题目不存在")
    return {"deleted": True}


@app.post("/api/questions/import")
def import_questions(payload: ImportQuestionsRequest):
    result = question_repo.import_questions(payload.questions, merge=payload.merge)
    return result


@app.post("/api/questions/import-file")
async def import_questions_file(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".json"):
        raise HTTPException(status_code=400, detail="目前只支持 JSON 文件导入")

    content = await file.read()
    try:
        import json

        rows = json.loads(content.decode("utf-8"))
        if not isinstance(rows, list):
            raise ValueError("JSON 根节点必须为数组")
        questions = [Question.model_validate(row) for row in rows]
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"导入文件格式错误: {exc}") from exc

    result = question_repo.import_questions(questions, merge=True)
    return result


@app.get("/api/config", response_model=DrawConfig)
def get_config() -> DrawConfig:
    return config_repo.read_config()


@app.put("/api/config", response_model=DrawConfig)
def put_config(payload: DrawConfig) -> DrawConfig:
    return config_repo.write_config(payload)


@app.post("/api/draw/start", response_model=DrawState)
def draw_start() -> DrawState:
    return draw_service.start_session()


@app.post("/api/draw/next", response_model=DrawNextResponse)
def draw_next() -> DrawNextResponse:
    return draw_service.next_question()


@app.post("/api/draw/finish/{question_id}", response_model=DrawState)
def draw_finish(question_id: str) -> DrawState:
    return draw_service.finish_question(question_id)


@app.get("/api/draw/state", response_model=DrawSnapshotResponse)
def draw_state() -> DrawSnapshotResponse:
    config = config_repo.read_config()
    state = config_repo.read_state()
    questions = question_repo.list_questions()

    selected_pool = set(config.selectedQuestionIds)
    use_all = len(selected_pool) == 0
    drawn_pool = set(state.drawnQuestionIds)

    available_count = len(
        [
            item
            for item in questions
            if item.enabled
            and item.id not in drawn_pool
            and (use_all or item.id in selected_pool)
        ]
    )

    return DrawSnapshotResponse(
        config=config,
        state=state,
        totalCount=len(questions),
        availableCount=available_count,
    )


if WEB_DIR.exists() and (WEB_DIR / "index.html").exists():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
