from app.users.models import User
from app.users.oauth_provider import OAuthProvider
from app.users.service import UserService


class OAuthService:
    def __init__(self, provider: OAuthProvider, user_service: UserService):
        self.provider = provider
        self.user_service = user_service

    @property
    def redirect_uri(self) -> str:
        return self.provider.redirect_uri

    def get_authorization_url(self, state: str) -> str:
        return self.provider.get_authorization_url(state)

    async def login_with_code(self, code: str) -> User:
        access_token = await self.provider.exchange_code(code)
        profile = await self.provider.get_profile(access_token)
        return await self.user_service.login_with_oauth(profile)
