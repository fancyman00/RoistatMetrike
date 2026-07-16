from contextlib import asynccontextmanager

from fastapi import FastAPI
import uvicorn

from api.endpoints.file import router as file_router
from database.session import create_tables
from services.scheduler import get_scheduler
from tasks.analytics import task


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_tables()
    scheduler = get_scheduler()
    await task()
    scheduler.add_job(task, "cron", hour='0-11')
    scheduler.start()
    yield
    print("FastAPI завершил работу.")


def get_app() -> FastAPI:
    app = FastAPI(lifespan=lifespan)
    app.include_router(file_router)
    return app


app = get_app()

if __name__ == "__main__":
    uvicorn.run(app=get_app())