from app.repositories.health import HealthRepository


class HealthService:
    def __init__(self, health_repository: HealthRepository):
        self.health_repository = health_repository

    async def check_database(self) -> None:
        await self.health_repository.check_database()
