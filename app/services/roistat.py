import asyncio
import logging
from datetime import datetime, date
from typing import Union

from config import get_config
from tools.http import make_request

settings = get_config()
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def update_params(visit_id: int, value: str, project):
    await make_request(
        url=f"{settings.ROISTAT_API_URL}/project/site/visit/params/update?project={project}",
        method="POST",
        headers={
            "Api-key": settings.ROISTAT_API_KEY,
            "Content-Type": "application/json",
        },
        json={"visit": visit_id, "roistat_param1": value},
    )


async def get_roistat_list_orders(limit, offset, date_from, date_to, project):
    try:
        _, data = await make_request(
            url=settings.roistat_list_orders_url(project=project),
            method="POST",
            headers={
                "Api-key": settings.ROISTAT_API_KEY,
                "Content-Type": "application/json",
            },
            json={
                "period": {
                    "from": date_from,
                    "to": date_to,
                },
                "next_dimensions": [],
                "metrics": [{"metric": "leads", "attribution": "default"}],
                "date_filter_type": "",
                "attribution_model_id": "default",
                "settings": {"is_use_all_multichannel_visits": False},
                "limit": limit,
                "offset": offset,
                "sort": ["order_creation_date", "desc"],
            },
        )
        if data["status"] == "success":
            return data
        elif data["status"] == "error":
            error_message = data["description"]
            logger.error(f"Error fetching orders: {error_message}")
            raise Exception(error_message)

    except Exception as e:
        logger.exception(
            f"Error in get_roistat_orders (limit: {limit}, offset: {offset}): {e}"
        )
        raise


async def get_all_roistat_list_orders(
    date_start: Union[datetime, date], date_end: Union[datetime, date], project: int
):
    date_from = date_start.strftime("%Y-%m-%dT%H:%M:%S%z")
    date_to = date_end.strftime("%Y-%m-%dT%H:%M:%S%z")
    total = 0
    offset = 0
    limit = 10000
    roistat_orders = []

    initial_response = await get_roistat_list_orders(
        limit=limit,
        offset=offset,
        date_from=date_from,
        date_to=date_to,
        project=project,
    )
    total = initial_response["total"]
    roistat_orders.extend(initial_response["orders"])

    offset += limit

    while offset < total:
        if offset + limit > total:
            limit = total - offset
        response = await get_roistat_list_orders(
            limit=limit,
            offset=offset,
            date_from=date_from,
            date_to=date_to,
            project=project,
        )
        roistat_orders.extend(response["orders"])
        offset += limit

        if offset < total:
            await asyncio.sleep(60)  # Задержка перед следующим запросом

    dict = {}
    for order in roistat_orders:
        if "visit" in order and "visit_fields" in order["visit"] and "yandex_metrica_clientid" in order["visit"]["visit_fields"]:
            metrika_id = order.get("visit", {}).get("visit_fields", {}).get("yandex_metrica_clientid", None)
            if metrika_id:
                dict[metrika_id] = order
    return dict


async def get_roistat_projects():
    try:
        _, data = await make_request(
            url="https://cloud.roistat.com/api/v1/user/projects",
            method="GET",
            headers={
                "Api-key": settings.ROISTAT_API_KEY,
                "Content-Type": "application/json",
            },
        )
        if data["status"] == "success" and "projects" in data:
            return [project["id"] for project in data["projects"]]
        elif data["status"] == "error":
            error_message = data["description"]
            logger.error(f"Error fetching orders: {error_message}")
            raise Exception(error_message)
    except Exception as e:
        logger.exception(f"Error in get_roistat_projects")
        raise


async def get_roistat_orders(limit, offset, filters, project):
    """Получение заказов Roistat с учётом ограничений по запросам и логированием ошибок."""
    try:
        response, data = await make_request(
            url=settings.roistat_deal_url(project),
            method="POST",
            headers={
                "Api-key": settings.ROISTAT_API_KEY,
                "Content-Type": "application/json",
            },
            json={
                "filters": {"and": filters},
                "extend": ["visit"],
                "limit": limit,
                "offset": offset,
            },
        )
        if data["status"] == "success":
            return data
        elif data["status"] == "error":
            error_message = data["description"]
            logger.error(f"Error fetching orders: {error_message}")
            raise Exception(error_message)

    except Exception as e:
        logger.exception(
            f"Error in get_roistat_orders (limit: {limit}, offset: {offset}): {e}"
        )
        raise  # Возвращаем исключение для обработки в вызывающей функции


async def get_all_roistat_orders(
    date_start: Union[datetime, date], date_end: Union[datetime, date], project: int
):
    """Получение всех заказов Roistat с учетом временных ограничений по запросам."""
    filters = [
        {
            "and": [
                ["creation_date", ">=", date_start.strftime("%Y-%m-%dT%H:%M:%S%z")],
                ["creation_date", "<=", date_end.strftime("%Y-%m-%dT%H:%M:%S%z")],
            ]
        },
        {
            "and": [
                ["update_date", ">=", date_start.strftime("%Y-%m-%dT%H:%M:%S%z")],
                ["update_date", "<=", date_end.strftime("%Y-%m-%dT%H:%M:%S%z")],
            ]
        },
    ]
    filters = [
        ["creation_date", ">=", date_start.strftime("%Y-%m-%dT%H:%M:%S%z")],
        ["creation_date", "<=", date_end.strftime("%Y-%m-%dT%H:%M:%S%z")],
    ]
    print(filters)
    total = 0
    offset = 0
    limit = 10000
    roistat_orders = {}

    initial_response = await get_roistat_orders(
        limit=limit, offset=offset, filters=filters, project=project
    )
    total = initial_response["total"]
    logger.info(f"{total}")
    for item in initial_response["data"]:
        if (
            "visit" in item
            and isinstance(item["visit"], dict)
            and "metrika_client_id" in item["visit"]
        ):
            metrika_client_id = item["visit"].get("metrika_client_id", None)
            if metrika_client_id:
                roistat_orders[metrika_client_id] = item
    offset += limit

    while offset < total:
        if offset + limit > total:
            limit = total - offset
        response = await get_roistat_orders(limit=limit, offset=offset, filters=filters)
        for item in response["data"]:
            if (
                "visit" in item
                and isinstance(item["visit"], dict)
                and "metrika_client_id" in item["visit"]
            ):
                metrika_client_id = item["visit"].get("metrika_client_id", None)
                if metrika_client_id:
                    roistat_orders[metrika_client_id] = item
        offset += limit

        if offset < total:
            await asyncio.sleep(60)  # Задержка перед следующим запросом

    return roistat_orders


async def get_roistat_order_info(order_id: int, project: int):
    """Получение информации о заказе Roistat."""
    try:
        response, data = await make_request(
            url=f"{settings.ROISTAT_API_URL}/project/orders/{order_id}/info?project={project}",
            method="GET",
            headers={
                "Api-key": settings.ROISTAT_API_KEY,
                "Content-Type": "application/json",
            },
        )
        if data["status"] == "success":
            return data
        elif data["status"] == "error":
            error_message = data["description"]
            logger.error(
                f"Error fetching order info for ID {order_id}: {error_message}"
            )
            raise Exception(error_message)

    except Exception as e:
        logger.exception(f"Error in get_roistat_order_info (order_id: {order_id}): {e}")
        raise  # Возвращаем исключение для обработки в вызывающей функции
