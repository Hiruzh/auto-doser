from typing import Annotated

from fastapi import Depends, Request

from auto_doser.application.execution_coordinator import ExecutionCoordinator
from auto_doser.application.pump_service import PumpService


def get_coordinator(
    request: Request,
) -> ExecutionCoordinator:
    return request.app.state.coordinator

def get_pump_service(
        request: Request,
) -> PumpService:
    return request.app.state.pump_service

CoordinatorDependency = Annotated[
    ExecutionCoordinator,
    Depends(get_coordinator),
]

PumpServiceDependency = Annotated[
    PumpService,
    Depends(get_pump_service),
]

