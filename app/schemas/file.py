from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class FileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start_date: Optional[date] = Field(
        None,
        title="Data fetch date start filter",
        description="Data fetch date start filter",
        examples=["2022-10-11"],
    )
    end_date: Optional[date] = Field(
        None,
        title="Data fetch date end filter",
        description="Data fetch date end filter",
        examples=["2025-10-11"],
    )
    limit: Optional[int] = Field(
        None,
        title="Data fetch records count limit",
        description="Data fetch records count limit",
        examples=[10000],
    )
    offset: Optional[int] = Field(
        None,
        title="Data fetch offset",
        description="Data fetch offset",
        examples=[10000],
    )
    project: Optional[int] = Field(
        None,
        title="Roistat Project",
        description="Roistat Project",
        examples=[116104],
    )
    @model_validator(mode="before")
    def validate_fields(cls, values):
        # Парсинг и проверка формата
        date_format = "%Y-%m-%d"
        start_date_str = values.get("start_date")
        end_date_str = values.get("end_date")
        parsed_start_date = None
        if start_date_str is not None:
            try:
                parsed_date = datetime.strptime(start_date_str, date_format)
                values["start_date"] = parsed_date
            except ValueError:
                raise ValueError('date must be in format "%Y-%m-%d"')

        if end_date_str is not None:
            try:
                parsed_end_date = datetime.strptime(end_date_str, date_format)
                values["end_date"] = parsed_end_date
            except ValueError:
                raise ValueError('end_date must be in format "%Y-%m-%d"')

            if parsed_start_date is not None and parsed_end_date < parsed_start_date:
                raise ValueError("end_date must be greater than or equal to date")

        return values
