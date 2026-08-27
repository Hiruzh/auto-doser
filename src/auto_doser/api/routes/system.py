from fastapi import APIRouter

from auto_doser.api.dependencies import CoordinatorDependency

router = APIRouter(
    prefix="/api/v1",
    tags=["system"],
)


@router.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
    }

@router.get("/status")
def get_status(
    coordinator: CoordinatorDependency,
) -> dict[str, str]:


    return {
        "state": coordinator.state.name,
    }

@router.post("/emergency-stop")
async def emergency_stop(
    coordinator: CoordinatorDependency,
    ) -> dict[str, str]:
    await coordinator.emergency_stop()

    return get_status(coordinator)

@router.post("/reset")
async def reset(
    coordinator: CoordinatorDependency,
        ) -> dict[str, str]:
    coordinator.reset()
    
    return get_status(coordinator)
