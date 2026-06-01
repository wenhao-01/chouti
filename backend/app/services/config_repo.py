from __future__ import annotations

from pathlib import Path

from app.schemas import DrawConfig, DrawState
from app.services.json_storage import atomic_write_json, read_json


class ConfigRepo:
    def __init__(self, config_path: Path, session_path: Path) -> None:
        self.config_path = config_path
        self.session_path = session_path

    def read_config(self) -> DrawConfig:
        raw = read_json(self.config_path, DrawConfig().model_dump())
        return DrawConfig.model_validate(raw)

    def write_config(self, config: DrawConfig) -> DrawConfig:
        atomic_write_json(self.config_path, config.model_dump())
        return config

    def read_state(self) -> DrawState:
        raw = read_json(self.session_path, DrawState().model_dump())
        return DrawState.model_validate(raw)

    def write_state(self, state: DrawState) -> DrawState:
        atomic_write_json(self.session_path, state.model_dump())
        return state

    def reset_state(self) -> DrawState:
        state = DrawState(drawnQuestionIds=[], lastDrawnId=None, finished=False)
        self.write_state(state)
        return state