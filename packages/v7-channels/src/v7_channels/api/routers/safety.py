"""Safety router — /v1/safety/*。直接调 v7-services.safety.moderator.PIIFilter + InjectionDetector。"""

from __future__ import annotations

from fastapi import APIRouter

from v7_channels.api.deps import CurrentUserDep
from v7_channels.api.schemas import ApiResponse, SafetyCheckRequest, SafetyCheckResponse

router = APIRouter(prefix="/v1/safety", tags=["safety"])


@router.post("/check", response_model=ApiResponse[SafetyCheckResponse])
async def check(
    req: SafetyCheckRequest, _: CurrentUserDep
) -> ApiResponse[SafetyCheckResponse]:
    """真实调 v7-services.safety.PIIFilter + InjectionDetector。"""
    from v7_services.safety import InjectionDetector, PIIFilter

    pii_filter = PIIFilter()
    injection = InjectionDetector()
    pii_matches = pii_filter.detect(req.content)
    injection_detected = injection.detect(req.content)
    pii_detected = len(pii_matches) > 0
    if injection_detected:
        decision = "block"
    elif pii_detected:
        decision = "redact"
    else:
        decision = "allow"
    return ApiResponse(
        data=SafetyCheckResponse(
            pii_detected=pii_detected,
            pii_patterns=pii_matches,
            injection_detected=injection_detected,
            injection_patterns=["matched"] if injection_detected else [],
            decision=decision,
        )
    )


@router.get("/violations/recent", response_model=ApiResponse[list])
async def recent_violations(_) -> ApiResponse[list]:
    from v7_shared.app_state import get_app_state
    return ApiResponse(data=get_app_state().safety_violations)
