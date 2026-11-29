from typing import Literal, TypedDict

from django.utils.timezone import datetime

from accounts.models import CompetitionRole
from judges.models import JudgeLink


class SendJudgeInvitationResult(TypedDict):
    judge_link: JudgeLink
    type: str
    created: bool
    role_assigned: CompetitionRole | None


class ValidateInvitationResult(TypedDict):
    competition: str
    invited_email: str | None
    invited_name: str | None


class ClaimInvitationTrueResult(TypedDict):
    authenticated: Literal[True]
    competition_id: int


class ClaimInvitationFalseResult(TypedDict):
    authenticated: Literal[False]
    requires_auth: bool
    invitation_valid: bool
    competition_title: str
    invited_name: str | None


class CompetitionInvitationsResult(TypedDict):
    id: int
    type: str
    invited_email: str | None
    invited_name: str | None
    status: str
    expires_at: datetime | None
    claimed_at: datetime | None
    created_at: datetime | None
    token: str


class CreateJudgeLinkResult(TypedDict):
    judge_link: JudgeLink
    created: bool
    role_assigned: CompetitionRole | None


class JudgeLinkValidateResult(TypedDict):
    competition: str
    judge_link: JudgeLink


class CompetitionJudgeLinkResult(TypedDict):
    id: int
    type: str
    user_id: int
    user_email: str | None
    user_name: str | None
    status: str
    expires_at: datetime | None
    created_at: datetime | None
    token: str


class PotentialJudgesResult(TypedDict):
    id: int
    full_name: str
    email: str
    username: str
