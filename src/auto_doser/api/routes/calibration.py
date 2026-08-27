from fastapi import APIRouter

from auto_doser.api.dependencies import CoordinatorDependency
from auto_doser.api.schemas.calibration import CalibrationCompleteRequest
from auto_doser.application.execution_coordinator import CalibrationRequest

router = APIRouter(
    prefix="/api/v1/calibration",
    tags=["calibration"],
)



@router.post("/start/{pump_id}", status_code=202)
async def start_calibration(
    pump_id: int,
    coordinator: CoordinatorDependency
    ) -> None:
        await coordinator.start_calibration_request(CalibrationRequest(
             pump_id=pump_id,
        ))

@router.post("/stop")
def stop_calibration(
    coordinator: CoordinatorDependency
    ) -> None:
        coordinator.stop_calibration()

@router.post("/complete")
def complete_calibration(
    request: CalibrationCompleteRequest,
    coordinator: CoordinatorDependency
) -> None:
     coordinator.complete_calibration(request.measured_volume_ml)