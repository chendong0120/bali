from typing import Dict, Any

from pydantic import BaseModel, field_validator


class Event(BaseModel):
    __amqp_name__ = 'default'

    type: str
    payload: Dict[str, Any] = {}

    @field_validator('payload', mode='before')
    @classmethod
    def empty_payload(cls, value):
        # An empty string is treated as no payload
        return {} if value == '' else value

    def dict(self, **kwargs):
        # Customization point of the dispatched message body
        return self.model_dump(**kwargs)

    @property
    def amqp_name(self):
        return self.__amqp_name__
