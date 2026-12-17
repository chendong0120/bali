from typing import Any, Dict, Optional

from pydantic import ValidationInfo, field_validator
from pydantic_settings import BaseSettings

from bali.core import initialize


class Settings(BaseSettings):
    SERVER_NAME: str = 'legacy'

    DATABASE_SERVER: str = '127.0.0.1'
    DATABASE_USER: str = 'root'
    DATABASE_PASSWORD: str = ''
    DATABASE_NAME: str = 'bali_test'
    SQLALCHEMY_DATABASE_URI: Optional[str] = None

    @field_validator("SQLALCHEMY_DATABASE_URI", mode="before")
    @classmethod
    def assemble_db_connection(cls, v: Optional[str], info: ValidationInfo) -> Any:
        if isinstance(v, str):
            return v
        return 'mysql+pymysql://{}:{}@{}/{}'.format(
            info.data.get("DATABASE_USER"), info.data.get("DATABASE_PASSWORD"),
            info.data.get("DATABASE_SERVER"), info.data.get("DATABASE_NAME")
        )

    CACHE_ADDRESS: str = '127.0.0.1'
    CACHE_PASSWORD: str = '123456'

    AMQP_SERVER_ADDRESS: str = 'amqp://127.0.0.1:5672'

    AMQP_CONFIGS: Dict[str, Dict[str, str]] = {
        'default': {
            'AMQP_SERVER_ADDRESS': AMQP_SERVER_ADDRESS,
            'EXCHANGE_TYPE': 'fanout',
        }
    }


settings = Settings()

initialize(settings)
