"""Skill router — /v1/skill/*。直接调 v7-services.skills.SkillRegistry。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException

from v7_channels.api.deps import CurrentUserDep, StateDep, require_permission
from v7_channels.api.schemas import (
    ApiResponse,
    PaginatedResponse,
    SkillRegisterRequest,
    SkillResponse,
)
from v7_services.skills import Skill

router = APIRouter(prefix="/v1/skill", tags=["skill"])


def _to_response(s: Skill) -> SkillResponse:
    return SkillResponse(
        name=s.name,
        description=s.description,
        version=s.version,
        when_to_use=list(s.when_to_use),
        tags=list(s.tags),
        dependencies=list(s.dependencies),
    )


@router.get("", response_model=PaginatedResponse[SkillResponse])
async def list_skills(
    state: StateDep, _: CurrentUserDep, keyword: str = "", limit: int = 100, offset: int = 0
) -> PaginatedResponse[SkillResponse]:
    skills = state.skill_registry.search(keyword) if keyword else state.skill_registry.list_skills()
    sliced = skills[offset : offset + limit]
    return PaginatedResponse(
        items=[_to_response(s) for s in sliced],
        total=len(skills),
        limit=limit,
        offset=offset,
        has_more=offset + len(sliced) < len(skills),
    )


@router.get("/{name}", response_model=ApiResponse[SkillResponse])
async def get_skill(name: str, state: StateDep, _: CurrentUserDep) -> ApiResponse[SkillResponse]:
    s = state.skill_registry.get(name)
    if s is None:
        raise HTTPException(status_code=404, detail=f"Skill {name!r} not found")
    return ApiResponse(data=_to_response(s))


@router.post("", response_model=ApiResponse[SkillResponse], status_code=201)
async def register_skill(
    req: SkillRegisterRequest,
    state: StateDep,
    user: Annotated[object, require_permission("write:skill")],
) -> ApiResponse[SkillResponse]:
    skill = Skill(
        name=req.name,
        description=req.description,
        instructions=req.instructions,
        when_to_use=req.when_to_use,
        tags=req.tags,
        dependencies=req.dependencies,
    )
    state.skill_registry.register(skill)
    state.audit("skill.register", {"name": req.name, "actor": user.user_id})  # type: ignore[attr-defined]
    return ApiResponse(data=_to_response(skill))
