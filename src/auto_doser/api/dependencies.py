from typing import Annotated

from fastapi import Depends, Request

from auto_doser.application.execution_coordinator import ExecutionCoordinator
from auto_doser.application.pump_service import PumpService
from auto_doser.application.schedule_service import ScheduleService
from auto_doser.application.scheduler import Scheduler


def get_coordinator(
    request: Request,
) -> ExecutionCoordinator:
    return request.app.state.coordinator

def get_pump_service(
        request: Request,
) -> PumpService:
    return request.app.state.pump_service

def get_schedule_service(
        request: Request
) -> ScheduleService:
    return request.app.state.schedule_service

def get_scheduler(
        request: Request
) -> Scheduler:
    return request.app.state.scheduler

CoordinatorDependency = Annotated[
    ExecutionCoordinator,
    Depends(get_coordinator),
]

PumpServiceDependency = Annotated[
    PumpService,
    Depends(get_pump_service),
]

ScheduleServiceDependency = Annotated[
    ScheduleService,
    Depends(get_schedule_service),
]

SchedulerDependency = Annotated[
    Scheduler,
    Depends(get_scheduler),
]
