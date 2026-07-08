import json
from pathlib import Path
from threading import RLock
from typing import NamedTuple

from app.models.simulator import ScenarioDefinition


class ScenarioCache(NamedTuple):
    path: Path | None
    mtime_ns: int | None
    scenarios: tuple[ScenarioDefinition, ...]


_CACHE = ScenarioCache(path=None, mtime_ns=None, scenarios=())
_CACHE_LOCK = RLock()


def load_scenarios(data_dir: Path) -> list[ScenarioDefinition]:
    global _CACHE

    path = data_dir / "enterprise_scenarios.json"

    if not path.exists():
        return []

    mtime_ns = path.stat().st_mtime_ns

    with _CACHE_LOCK:
        if _CACHE.path == path and _CACHE.mtime_ns == mtime_ns:
            return list(_CACHE.scenarios)

        with path.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)

        scenarios = tuple(
            ScenarioDefinition.model_validate(item)
            for item in raw.get("scenarios", [])
        )

        _CACHE = ScenarioCache(
            path=path,
            mtime_ns=mtime_ns,
            scenarios=scenarios,
        )

        return list(scenarios)


def get_scenario(data_dir: Path, scenario_id: str) -> ScenarioDefinition | None:
    for scenario in load_scenarios(data_dir):
        if scenario.scenario_id == scenario_id:
            return scenario
    return None
