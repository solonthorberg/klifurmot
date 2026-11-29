from typing import TypedDict


class RouteInfo(TypedDict):
    number: int
    tops: int
    zones: int


class RoundDataRoute(TypedDict):
    round_name: str
    routes: list[RouteInfo]


class CompetitionRoute(TypedDict):
    category: str
    rounds: list[RoundDataRoute]


class AthleteInfo(TypedDict):
    start_order: int | None
    full_name: str | None
    category_name: str | None


class RoundDataStartlist(TypedDict):
    round_name: str
    athletes: list[AthleteInfo]


class CompetitionStartlist(TypedDict):
    category: str
    rounds: list[RoundDataRoute]


class RouteScore(TypedDict):
    route_number: int
    attempted: bool
    top_reached: bool
    zone_reached: bool
    attempts_top: int
    attempts_zone: int


class ClimberResult(TypedDict):
    rank: int
    full_name: str
    tops: int | None
    attempts_top: int | None
    zones: int | None
    attempts_zone: int | None
    total_score: float
    routes: list[RouteScore]


class RoundResult(TypedDict):
    round_name: str
    results: list[ClimberResult]


class CompetitionResult(TypedDict):
    category: str
    rounds: list[RoundResult]


class CompetitionAthlete(TypedDict):
    id: int
    full_name: str | None
    age: int | None
    category_name: str
    gender: str | None
    nationality: str | None


class CompetitionAthletesResult(TypedDict):
    competition: str
    categories: dict[str, list[CompetitionAthlete]]
