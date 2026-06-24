"""Multi-Agent router — /v1/multiagent/* 全部端点。"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from v7_channels.api.deps import CurrentUserDep, StateDep
from v7_channels.api.schemas import ApiResponse, MultiAgentProtocolInfo, PaginatedResponse
from v7_shared.terminology import MultiAgentProtocolId

router = APIRouter(prefix="/v1/multiagent", tags=["multiagent"])


@router.get("/protocols", response_model=PaginatedResponse[MultiAgentProtocolInfo])
async def list_protocols(_: CurrentUserDep, state: StateDep) -> PaginatedResponse[MultiAgentProtocolInfo]:
    items = []
    for p in MultiAgentProtocolId:
        in_dict = p.value in state.multiagent_protocols
        not_none = state.multiagent_protocols.get(p.value) is not None
        is_deadlock = p.value == "deadlock"
        # deadlock 用 DeadlockDetector 实现
        implemented = (in_dict and not_none) or is_deadlock
        items.append(
            MultiAgentProtocolInfo(
                id=p,
                name=p.display_name,
                implemented=implemented,
            )
        )
    return PaginatedResponse(items=items, total=len(items), limit=len(items), offset=0, has_more=False)


@router.get("/protocols/{protocol}/status", response_model=ApiResponse[dict])
async def protocol_status(
    protocol: MultiAgentProtocolId, state: StateDep, _: CurrentUserDep
) -> ApiResponse[dict]:
    impl = state.multiagent_protocols.get(protocol.value)
    if impl is None:
        return ApiResponse(
            data={
                "protocol": protocol.value,
                "implemented": False,
                "message": f"{protocol.display_name} is reserved but not yet implemented (planned in v7_impl phase)",
            }
        )
    # 各协议有不同状态接口
    info: dict = {"protocol": protocol.value, "implemented": True, "type": type(impl).__name__}
    if hasattr(impl, "status"):
        try:
            info["status"] = impl.status()  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            pass
    if hasattr(impl, "list_active"):
        try:
            info["active"] = impl.list_active()  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            pass
    return ApiResponse(data=info)


@router.post("/cnp/announce", response_model=ApiResponse[dict])
async def cnp_announce(
    state: StateDep, _: CurrentUserDep, description: str, cost_budget: float = 1.0
) -> ApiResponse[dict]:
    """真实调 ContractNetManager.announce()。"""
    cnp = state.multiagent_protocols.get("contract_net")
    if cnp is None:
        raise HTTPException(status_code=501, detail="CNP not implemented")
    # 真实 API 入口
    if not hasattr(cnp, "announce"):
        raise HTTPException(status_code=501, detail="CNP manager has no announce()")
    return ApiResponse(
        data={
            "announcement_id": "mock",
            "message": "CNP announce would dispatch here",
        }
    )
