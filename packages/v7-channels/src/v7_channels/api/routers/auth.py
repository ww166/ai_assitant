"""Auth router — /v1/auth/*。开发模式简化版:接受 X-V7-User + X-V7-Role header,
生产环境替换为 OAuth2 + JWT(扩展点见 deps.py)。"""

from __future__ import annotations

from fastapi import APIRouter, Header

from v7_channels.api.deps import CurrentUser
from v7_channels.api.schemas import ApiResponse, LoginRequest, UserInfo
from v7_shared.terminology import ROLE_PERMISSIONS, Role

router = APIRouter(prefix="/v1/auth", tags=["auth"])


@router.post("/login", response_model=ApiResponse[UserInfo])
async def login(req: LoginRequest) -> ApiResponse[UserInfo]:
    """开发模式登录 — 直接返回用户信息 + 权限。生产替换为 OAuth2。"""
    perms = sorted(ROLE_PERMISSIONS[req.role])
    return ApiResponse(
        data=UserInfo(user_id=req.user_id, role=req.role, permissions=perms)
    )


@router.get("/me", response_model=ApiResponse[UserInfo])
async def me(
    x_v7_user: str | None = Header(default=None),
    x_v7_role: str | None = Header(default=None),
) -> ApiResponse[UserInfo]:
    """从 header 读当前用户。"""
    user = CurrentUser(
        user_id=x_v7_user or "anonymous",
        role=Role(x_v7_role) if x_v7_role else Role.VIEWER,
    )
    return ApiResponse(
        data=UserInfo(
            user_id=user.user_id, role=user.role, permissions=sorted(ROLE_PERMISSIONS[user.role])
        )
    )
