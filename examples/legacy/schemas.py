from pydantic import BaseModel
from bali.schemas import model_to_schema

from models import Item


class ItemModel(BaseModel):
    id: int
    name: str


ItemModel = model_to_schema(Item)
