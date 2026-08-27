from fastapi import APIRouter

from auto_doser.api.dependencies import CoordinatorDependency, PumpServiceDependency, ScheduleServiceDependency, SchedulerDependency
from auto_doser.api.schemas.pump import ManualDoseRequest, PumpCreate, PumpResponse, PumpUpdate
from auto_doser.api.schemas.schedule import ScheduleResponse, ScheduleUpdate
from auto_doser.application.dosing import DoseRequest
from auto_doser.domain.pump import Pump
from auto_doser.domain.schedule import DoseSchedule
from auto_doser.exceptions import ScheduleNotFoundError

router = APIRouter(
    prefix="/api/v1/pumps",
    tags=["pumps"],
)


@router.get("")
def get_pumps(
    service: PumpServiceDependency,
) -> list[PumpResponse]:
    return [
        create_response_from_pump(pump)
        for pump in service.get_all()
    ]


@router.get("/{pump_id}")
def get_pump(
    pump_id: int,
    service: PumpServiceDependency,
) -> PumpResponse:
    return create_response_from_pump(service.get_pump(pump_id))

@router.post("")
def create_pump(
    request: PumpCreate,
    service: PumpServiceDependency,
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
    service: PumpServiceDependency,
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
    service: PumpServiceDependency,
) -> None:
    service.delete_pump(pump_id)
    

@router.post("/{pump_id}/dose", status_code=202)
async def dose(
    pump_id: int,
    request: ManualDoseRequest,
    coordinator: CoordinatorDependency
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


@router.get("/{pump_id}/schedule")
def get_schedule(
    pump_id: int,
    service: ScheduleServiceDependency,
) -> ScheduleResponse:

    schedule = service.get_for_pump(pump_id)

    if schedule is not None:
        return create_schedule_response_from_dose_schedule(schedule)
    else:
        raise ScheduleNotFoundError(f"Could not find schedule for pump {pump_id}")

@router.put("/{pump_id}/schedule")
def set_schedule(
    pump_id: int,
    request: ScheduleUpdate,
    service: ScheduleServiceDependency,
    scheduler: SchedulerDependency,
) -> ScheduleResponse:

    schedule = DoseSchedule(
        pump_id=pump_id,
        daily_volume_ml=request.daily_volume_ml,
        doses_per_day=request.doses_per_day,
        start_time=request.start_time,
        is_active=request.is_active,
    )

    
    dose_schedule = service.set_for_pump(schedule)
    scheduler.schedules_changed()
    return create_schedule_response_from_dose_schedule(
        dose_schedule
    )

@router.delete("/{pump_id}/schedule")
def delete_schedule(
    pump_id: int,
    service: ScheduleServiceDependency,
    scheduler: SchedulerDependency,
) -> None:
    service.delete_for_pump(pump_id)
    scheduler.schedules_changed()

def create_schedule_response_from_dose_schedule(dose_schedule: DoseSchedule) -> ScheduleResponse:
    return ScheduleResponse(
        daily_volume_ml=dose_schedule.daily_volume_ml,
        doses_per_day=dose_schedule.doses_per_day,
        start_time=dose_schedule.start_time,
        is_active=dose_schedule.is_active,
    )



