from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from auto_doser.exceptions import (
    PumpAlreadyExistsError,
    PumpNotFoundError,
    ScheduleAlreadyExistsError,
    ScheduleNotFoundError,
)


def register_exception_handlers(app: FastAPI) -> None:

    @app.exception_handler(PumpNotFoundError)
    async def pump_not_found(
        request: Request,
        error: PumpNotFoundError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={
                "detail": str(error),
            },
        )

    @app.exception_handler(ScheduleNotFoundError)
    async def schedule_not_found(
        request: Request,
        error: ScheduleNotFoundError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={
                "detail": str(error),
            },
        )

    @app.exception_handler(PumpAlreadyExistsError)
    async def pump_already_exists(
        request: Request,
        error: PumpAlreadyExistsError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=409,
            content={
                "detail": str(error),
            },
        )

    @app.exception_handler(ScheduleAlreadyExistsError)
    async def schedule_already_exists(
        request: Request,
        error: ScheduleAlreadyExistsError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=409,
            content={
                "detail": str(error),
            },
        )