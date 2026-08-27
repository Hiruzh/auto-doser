from fastapi import APIRouter, Depends

from auto_doser.api.dependencies import get_coordinator, get_pump_service
from auto_doser.api.schemas.pump import ManualDoseRequest, PumpCreate, PumpResponse, PumpUpdate
from auto_doser.application.dosing import DoseRequest
from auto_doser.application.execution_coordinator import ExecutionCoordinator
from auto_doser.application.pump_service import PumpService
from auto_doser.domain.pump import Pump

router = APIRouter(
    prefix="/api/v1/pumps",
    tags=["pumps"],
)


@router.get("")
def get_pumps(
    service: PumpService = Depends(get_pump_service),
) -> list[PumpResponse]:
    return [
        create_response_from_pump(pump)
        for pump in service.get_all()
    ]


@router.get("/{pump_id}")
def get_pump(
    pump_id: int,
    service: PumpService = Depends(get_pump_service),
) -> PumpResponse:
    return create_response_from_pump(service.get_pump(pump_id))

@router.post("")
def create_pump(
    request: PumpCreate,
    service: PumpService = Depends(get_pump_service),
) -> PumpResponse:
    pump = Pump(
        id=None,
        name=request.name,
        gpio_pin=request.gpio_pin,
        pwm_duty_cycle=request.pwm_duty_cycle,
        calibration_ml_per_second=None,
        is_active=True,
    )

    saved_pump = service.add_pump(pump)

    return create_response_from_pump(saved_pump)
    

@router.put("/{pump_id}")
def update_pump(
    request: PumpUpdate,
    pump_id: int,
    service: PumpService = Depends(get_pump_service),
) -> PumpResponse:
    old_pump = service.get_pump(pump_id)
    pump = Pump(
        name=request.name,
        gpio_pin=request.gpio_pin,
        pwm_duty_cycle=request.pwm_duty_cycle,
        calibration_ml_per_second=old_pump.calibration_ml_per_second,
        is_active=request.is_active,
        id=old_pump.id
    )
    return create_response_from_pump(service.update_pump(pump))

@router.delete("/{pump_id}")
def delete_pump(
    pump_id: int,
    service: PumpService = Depends(get_pump_service),
) -> None:
    service.delete_pump(pump_id)
    

@router.post("/{pump_id}/dose", status_code=202)
async def dose(
    pump_id: int,
    request: ManualDoseRequest,
    coordinator: ExecutionCoordinator = Depends(get_coordinator)
    ) -> dict[str,str]:
    await coordinator.submit_dose(
        DoseRequest(
            pump_id=pump_id,
            volume_ml=request.volume_ml,
        )
    )
    return{
        "status":"queued"
    }
    

def create_response_from_pump(pump: Pump) -> PumpResponse:
    if pump.id is None:
        raise ValueError("Pump must have id")
    return PumpResponse(
        id=pump.id,
        name=pump.name,
        gpio_pin=pump.gpio_pin,
        pwm_duty_cycle=pump.pwm_duty_cycle,
        calibration_ml_per_second=pump.calibration_ml_per_second,
        is_active=pump.is_active,
    )



