from pydantic import BaseModel, Field


class CalibrationCompleteRequest(BaseModel):
    measured_volume_ml: float = Field(gt=0)