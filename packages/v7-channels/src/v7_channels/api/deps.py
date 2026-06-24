"""v7 API 依赖注入。

所有 router 用 ``Depends(get_app_state)`` / ``Depends(current_user)`` 拿共享
资源,绝不直接 import 单例。
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status

from v7_shared.app_state import AppState, get_app_state
from v7_shared.terminology import Role, has_permission


async def get_state_dep() -> AppState:
    """FastAPI dependency: 拿 AppState 单例。"""
    return get_app_state()


StateDep = Annotated[AppState, Depends(get_state_dep)]


class CurrentUser:
    """当前用户(router 用 ``current_user: CurrentUser = Depends(...)`` 拿)。"""

    def __init__(self, user_id: str, role: Role) -> None:
        self.user_id = user_id
        self.role = role

    def __repr__(self) -> str:
        return f"CurrentUser(user_id={self.user_id!r}, role={self.role.value!r})"

    def can(self, action: str) -> bool:
        return has_permission(self.role, action)


# 简易 auth:生产替换为 OAuth2 / JWT
# header 形式: ``X-V7-User: alice``, ``X-V7-Role: editor|admin|viewer``
# 缺省:``anonymous`` 角色 ``viewer``(只读)
async def get_current_user(
    x_v7_user: Annotated[str | None, Header()] = None,
    x_v7_role: Annotated[str | None, Header()] = None,
) -> CurrentUser:
    user_id = x_v7_user or "anonymous"
    try:
        role = Role(x_v7_role) if x_v7_role else Role.VIEWER
    except ValueError:
        role = Role.VIEWER
    return CurrentUser(user_id=user_id, role=role)


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]


def require_permission(action: str):
    """生成一个 dependency: 检查当前 user 是否有指定 action 权限。"""
    from fastapi import Depends

    async def _check(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
        if not user.can(action):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role {user.role.value!r} lacks permission {action!r}",
            )
        return user

    return Depends(_check)
