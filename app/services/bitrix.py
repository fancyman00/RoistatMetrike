import json
from tools.http import make_request
from config import settings

async def update_fields(id: int, fields: dict):
    await make_request(
        url=settings.BITRIX_PARAMS_UPDATE_URL,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        data=json.dumps({"id": id, "fields": fields})
    )
