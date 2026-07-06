from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from datetime import datetime, timezone

app = FastAPI()

flights_db = [
    {
        "id": 1,
        "flight_number": "VN-213",
        "destination": "Da Nang",
        "available_seats": 45,
        "status": "scheduled",
        "created_at": "2026-07-01T06:00:00Z"
    },
    {
        "id": 2,
        "flight_number": "VJ-122",
        "destination": "Phu Quoc",
        "available_seats": 12,
        "status": "scheduled",
        "created_at": "2026-07-01T07:30:00Z"
    }
]


class FlightCreate(BaseModel):
    flight_number: str = Field(..., min_length=5, max_length=10, strip_whitespace=True)
    destination: str = Field(..., min_length=1, strip_whitespace=True)
    available_seats: int = Field(..., ge=1)


def current_time():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def response(status_code, message, data, error, path):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": current_time(),
        "path": path
    }


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    detail = exc.detail

    if isinstance(detail, dict):
        message = detail.get("message")
        error = detail.get("error")
    else:
        message = str(detail)
        error = None

    return JSONResponse(
        status_code=exc.status_code,
        content=response(
            exc.status_code,
            message,
            None,
            error,
            request.url.path
        )
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=response(
            422,
            "Dữ liệu đầu vào không hợp lệ!",
            None,
            exc.errors(),
            request.url.path
        )
    )


@app.get("/flights")
async def get_flights(request: Request, status: str | None = None):
    if status:
        data = [flight for flight in flights_db if flight["status"] == status]
    else:
        data = flights_db

    return response(
        200,
        "Lấy danh sách chuyến bay thành công!",
        data,
        None,
        request.url.path
    )


@app.post("/flights", status_code=status.HTTP_201_CREATED)
async def create_flight(request: Request, flight: FlightCreate):
    for item in flights_db:
        if item["flight_number"] == flight.flight_number:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Lỗi: Số hiệu chuyến bay này đã tồn tại trên hệ thống điều hành!",
                    "error": "ERR-AIR-01: Flight number conflict in current active schedule database."
                }
            )

    new_flight = {
        "id": max([item["id"] for item in flights_db], default=0) + 1,
        "flight_number": flight.flight_number,
        "destination": flight.destination,
        "available_seats": flight.available_seats,
        "status": "scheduled",
        "created_at": current_time()
    }

    flights_db.append(new_flight)

    return response(
        201,
        "Khởi tạo chuyến bay mới thành công!",
        new_flight,
        None,
        request.url.path
    )


@app.delete("/flights/{flight_id}")
async def delete_flight(request: Request, flight_id: int):
    for index, flight in enumerate(flights_db):
        if flight["id"] == flight_id:
            flights_db.pop(index)
            return response(
                200,
                "Hủy chuyến bay thành công!",
                None,
                None,
                request.url.path
            )

    raise HTTPException(
        status_code=404,
        detail={
            "message": "Lỗi: Không tìm thấy mã chuyến bay yêu cầu để hủy!",
            "error": "ERR-AIR-02: Target flight ID is missing from system scope."
        }
    )