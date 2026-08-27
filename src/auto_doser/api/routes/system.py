from fastapi import APIRouter, Depends

from auto_doser.api.dependencies import get_coordinator
from auto_doser.application.execution_coordinator import ExecutionCoordinator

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
    coordinator: ExecutionCoordinator = Depends(get_coordinator),
) -> dict[str, str]:


    return {
        "state": coordinator.state.name,
    }

@router.post("/emergency-stop")
async def emergency_stop(
    coordinator: ExecutionCoordinator = Depends(get_coordinator),
    ) -> dict[str, str]:
    await coordinator.emergency_stop()

    return get_status(coordinator)

@router.post("/reset")
async def reset(
    coordinator: ExecutionCoordinator = Depends(get_coordinator),
        ) -> dict[str, str]:
    coordinator.reset()
    
    return get_status(coordinator)
