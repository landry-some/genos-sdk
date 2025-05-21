from pydantic import BaseModel, SecretStr, field_serializer


class AppInfo(BaseModel):
    auth_appid: str
    auth_secret: SecretStr
    
    @field_serializer('auth_secret')
    def dump_secret(self, v):
        return v.get_secret_value()

class ServiceHeader(BaseModel):
    app_info: AppInfo
    user_id: str
    token: SecretStr
    
    @field_serializer('token')
    def dump_secret(self, v):
        return v.get_secret_value()

    def to_service_header(self) -> dict[str, str]:
        return {
            "Authorization": f"Intuit_IAM_Authentication intuit_token_type=IAM-Ticket,\
            intuit_appid={self.app_info.auth_appid}, \
            intuit_app_secret={self.app_info.auth_secret.get_secret_value()}, \
            intuit_userid={self.user_id}, \
            intuit_token={self.token.get_secret_value()}",
            "Content-Type": "application/json",
        }

