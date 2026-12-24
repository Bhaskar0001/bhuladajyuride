from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    def __init__(self, code: str, status_code: int = 400, message: str | None = None) -> None:
        self.code = code
        self.status_code = status_code
        self.message = message or ERROR_MESSAGES.get(code, ERROR_MESSAGES["UNKNOWN_ERROR"])
        super().__init__(self.message)


# Stable machine codes mapped to plain English fallback messages (clients localize via i18n)
ERROR_MESSAGES: dict[str, str] = {
    "NO_DRIVER_AVAILABLE": "No vehicle confirmed. Schedule for later or call us.",
    "SEAT_ALREADY_TAKEN": "Those seats were just booked. Choose again.",
    "INVALID_TRANSITION": "This booking changed just now. Please refresh.",
    "DRIVER_NOT_ELIGIBLE": (
        "All required documents must be approved and valid before going online."
    ),
    "OTP_INVALID": "That code did not match. Please ask the passenger again.",
    "OTP_LOCKED": "Too many tries. Wait a few minutes or call support.",
    "FEATURE_DISABLED": "This option is not available right now.",
    "ACTIVE_BOOKING_EXISTS": "Finish or cancel your active booking first.",
    "UNKNOWN_ERROR": "This did not work. Try again or call support.",
}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.code, "message": exc.message},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, _exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={"code": "UNKNOWN_ERROR", "message": ERROR_MESSAGES["UNKNOWN_ERROR"]},
        )
