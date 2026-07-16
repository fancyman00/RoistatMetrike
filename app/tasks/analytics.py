import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, List

from config import get_config
from database.session import AsyncSessionFactory
from models.analytics import Record
from schemas.metrika import Event, Visit
from services.bitrix import update_fields
from services.metrika import (
    get_metrika_events,
    get_metrika_visits,
)
from services.roistat import (
    get_all_roistat_list_orders,
    get_roistat_order_info,
    update_params,
)
from tools.format import (
    metrika_datetime_to_roistat_datetime,
    roistat_str_to_datetime,
)

settings = get_config()
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger()


async def get_last_date():
    async with AsyncSessionFactory() as session:
        request = await Record.get_last(session)
        datetime_filter = (
            request.update_date or request.creation_date if request else None
        )
        if datetime_filter:
            datetime_filter = datetime_filter.date()
    return datetime_filter


async def add_records(
    roistat_orders,
    metrika_visits: List[Visit],
    metrika_events: Dict[str, Event],
    project: int,
    goals: list,
) -> None:
    async with AsyncSessionFactory() as session:
        try:
            count = 0
            count_goals = 0
            count_orders = 0
            print(f"Визитов метрики: {len(metrika_visits)}")
            print(f"Сделок ройстата: {len(roistat_orders.keys())}")
            for visit in metrika_visits:
                try:
                    order = roistat_orders.get(str(visit.client_id), None)
                    if order:
                        count_orders += 1
                    for watch in visit.watch_ids:
                        event = metrika_events.get(str(watch), None)
                        if (
                            event
                            and len(event.goals_id) > 0
                            and set(event.goals_id).intersection(set(goals))
                        ):
                            count_goals += 1
                            if order:
                                count += 1
                                full_order_info = await get_roistat_order_info(
                                    order["id"], project
                                )
                                record = Record(
                                    enter_page=visit.start_url,
                                    order_page_roistat="",
                                    order_page_metrika=event.url,
                                    status=full_order_info["order"]["status_name"],
                                    order_id=order["id"],
                                    client_id=order["client_id"],
                                    request=visit.search_phrase,
                                    client_name=full_order_info["order"]["client_name"],
                                    url=order["url"],
                                    creation_date=roistat_str_to_datetime(
                                        order["creation_date"]
                                    ),
                                    update_date=roistat_str_to_datetime(
                                        order["update_date"]
                                    ),
                                    city=order["visit"]["city"],
                                    project_name=order.get("fields_data", {}).get(
                                        "Проект", None
                                    ),
                                    price=full_order_info["order"].get("price", None),
                                    project=project
                                )
                                try:
                                    await asyncio.gather(
                                        update_fields(
                                            id=order["id"],
                                            fields={
                                                "UF_CRM_SEARCH_PHRASE": visit.search_phrase,
                                                "UF_CRM_ORDER_PAGE": event.url,
                                                "UF_CRM_ENTER_PAGE": visit.start_url,
                                            },
                                        ),
                                        update_params(
                                            visit_id=order["visit"]["id"],
                                            value=visit.search_phrase,
                                            project=project,
                                        ),
                                    )
                                except Exception as e:
                                    logger.info(str(e))
                            else:
                                record = Record(
                                    enter_page=visit.start_url,
                                    order_page_roistat="",
                                    order_page_metrika=event.url,
                                    status="",
                                    order_id=event.watch_id,
                                    client_id="",
                                    request=visit.search_phrase,
                                    client_name="",
                                    url="",
                                    creation_date=roistat_str_to_datetime(
                                        metrika_datetime_to_roistat_datetime(event.datetime)
                                    ),
                                    update_date=roistat_str_to_datetime(
                                        metrika_datetime_to_roistat_datetime(event.datetime)
                                    ),
                                    city=visit.city,
                                    project_name="",
                                    price="",
                                    project=project
                                )
                            await record.save_or_update(session, order_id=record.order_id)
                            break
                except Exception as e:
                    logger.error(str(e))
            await session.commit()
            logger.info(
                f"Визит + Цель + Ройстат - {count}  Визит + Цель - {count_goals} Визит + Ройстат - {count_orders}"
            )
        except Exception as e:
            raise e


async def task() -> None:
    """
    Логи метрики фетчатся только по дате, и при этом она не может быть сегодняшним днем.
    При ошибке задача будет повторно выполнена указанное количество раз.
    """
    # counters_info = settings.metrika_counters
    # counters = list(counters_info.keys())
    # if len(counters) == 0:
    #     logging.info("Не удалось получить счетчики!")
    #     return
    # projects = await get_roistat_projects()
    # projects.remove(272658)

    date_end = datetime.now(tz=timezone.utc).date() - timedelta(days=1)
    date_start = await get_last_date() or date_end - timedelta(days=90)
    # date_end = datetime(2024, 11, 1).date()
    # date_start = datetime(2024, 1, 1).date()
    # date_end = date_start + timedelta(days=360)
    # goals = []
    # for counter in counters:
    # goals.extend(await get_metrika_goals(counter))

    config = await get_config()

    # while date_end < datetime.now(tz=timezone.utc).date():
    for project, value in config.items():
        try:
            counters = value.get("counters")
            goals = value.get("goals")
            project = int(project)
            logger.info(
                f"Начата задача с датами: {
                    date_start} - {date_end}, счетчики: {counters}, проект: {project}, цели: {goals}"
            )
            count = len(counters)
            roistat_orders = await get_all_roistat_list_orders(
                date_start=date_start,
                date_end=date_end,
                project=project,
            )
            index = 0
            metrika_visits = []
            while index < count:
                start = index
                end = start + 5 if start + 5 < count else count
                metrika_visits.extend(
                    await get_metrika_visits(
                        date_start=date_start - timedelta(days=15),
                        date_end=date_end,
                        counters=counters[index:end],
                    )
                )
                index += 5

            index = 0
            metrika_events = {}
            while index < count:
                start = index
                end = start + 5 if start + 5 < count else count
                metrika_events.update(
                    await get_metrika_events(
                        date_start=date_start,
                        date_end=date_end,
                        counters=counters[index:end],
                    )
                )
                index += 5

            logger.info("Логи метрики и сделки успешно получены")
            await add_records(
                roistat_orders=roistat_orders,
                metrika_visits=metrika_visits,
                metrika_events=metrika_events,
                project=project,
                goals=goals,
            )
            logger.info("Данные успешно добавлены в базу")
        except Exception as e:
            logger.error(f"Ошибка при получении логов Проект: {project} | Счетчики: {counters} | Цели: {goals}")
            logger.error(str(e))
        # date_start = date_start + timedelta(days=360)
        # date_end = date_end + timedelta(days=360)
        # if date_end >= datetime.now(tz=timezone.utc).date():
        #     date_end = datetime.now(tz=timezone.utc).date() - timedelta(days=1)

async def get_config() -> Dict[str, Dict]:
    with open("config.json", "r") as f:
        data = json.load(f)
        return data
    return {}
