"""v7 API routers 集合。"""

# 直接 import 子模块(避免自递归 import)
from v7_channels.api.routers import (
    admin,
    auth,
    belief,
    constraint,
    cost,
    goals,
    hook,
    memory,
    multiagent,
    safety,
    skill,
    slo,
    sse,
    terminology,
    ws,
)

# 显式 export router 属性
from v7_channels.api.routers.admin import router as admin_router
from v7_channels.api.routers.auth import router as auth_router
from v7_channels.api.routers.belief import router as belief_router
from v7_channels.api.routers.constraint import router as constraint_router
from v7_channels.api.routers.cost import router as cost_router
from v7_channels.api.routers.goals import router as goals_router
from v7_channels.api.routers.hook import router as hook_router
from v7_channels.api.routers.memory import router as memory_router
from v7_channels.api.routers.multiagent import router as multiagent_router
from v7_channels.api.routers.safety import router as safety_router
from v7_channels.api.routers.skill import router as skill_router
from v7_channels.api.routers.slo import router as slo_router
from v7_channels.api.routers.sse import router as sse_router
from v7_channels.api.routers.terminology import router as terminology_router
from v7_channels.api.routers.ws import router as ws_router

__all__ = [
    "admin", "auth", "belief", "constraint", "cost", "goals", "hook",
    "memory", "multiagent", "safety", "skill", "slo", "sse",
    "terminology", "ws",
    "admin_router", "auth_router", "belief_router", "constraint_router",
    "cost_router", "goals_router", "hook_router", "memory_router",
    "multiagent_router", "safety_router", "skill_router", "slo_router",
    "sse_router", "terminology_router", "ws_router",
]
