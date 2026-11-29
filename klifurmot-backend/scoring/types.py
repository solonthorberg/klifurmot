from typing import NamedTuple, TypedDict

from scoring.models import ClimberRoundScore


class Climb(TypedDict):
    id: int
    climber_id: int
    climber_name: str | None
    route_id: int
    route_number: int
    attempts_top: int | None
    attempts_zone: int | None
    top_reached: bool | None
    zone_reached: bool | None


class StartlistEntry(TypedDict):
    id: int
    climber_id: int
    user_account_id: int | None
    climber_name: str | None
    start_order: int | None
    gender: str | None
    rank: int | None


class BoulderAttemptRecord(TypedDict):
    attempts_top: int
    attempts_zone: int
    top_reached: bool
    zone_reached: bool


class BoulderScore(TypedDict):
    rank: int
    climber_id: int
    climber_name: str | None
    tops: int | None
    zones: int | None
    attempts_tops: int | None
    attempts_zones: int | None
    total_score: float


class AdvanceClimbersResult(TypedDict):
    advanced: int
    next_round_id: int
    next_round_name: str


class RankedClimberResult(NamedTuple):
    climber_id: int
    score: ClimberRoundScore
    rank: int
