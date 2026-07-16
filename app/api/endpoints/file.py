from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from models.analytics import Record
from schemas.file import FileRequest
from tools.excel import generate_excel_to_stream
from tools.responses import excel_streaming_response
from database.session import get_session

router = APIRouter(prefix="/files", tags=["Files"])


@router.get("/generate-excel/")
async def generate_excel(
    payload: FileRequest = Query(...), database_session=Depends(get_session)
) -> StreamingResponse:
    data = {
        "Проект": [],
        "Дата заявки": [],
        "Дата обновления": [],
        "Страница входа": [],
        "Страница заказа (по цели)": [],
        "Запрос": [],
        "Город": [],
        "Стадия в Б24": [],
        "Имя": [],
        "Ссылка Б24": [],
        "Сумма по договору": [],
    }
    records = await Record.get_by(database_session, **payload.model_dump())
    for record in records:
        data["Проект"].append(record.project_name)
        data["Дата заявки"].append(record.creation_date)
        data["Дата обновления"].append(record.update_date)
        data["Страница входа"].append(record.enter_page)
        data["Страница заказа (по цели)"].append(record.order_page_metrika)
        data["Запрос"].append(record.request)
        data["Город"].append(record.city)
        data["Стадия в Б24"].append(record.status)
        data["Имя"].append(record.client_name)
        data["Ссылка Б24"].append(record.url)
        data["Сумма по договору"].append(record.price)

    return excel_streaming_response(
        generate_excel_to_stream(data=data), filename="data"
    )
