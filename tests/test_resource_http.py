"""Request resources through HTTP"""
from typing import List, Optional

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from bali import Bali, Resource
from bali.decorators import action
from bali.schemas import ListRequest

GREETERS = [{'id': i, 'content': f'greeter {i}'} for i in range(3)]


class Greeter(BaseModel):
    id: int
    content: str


class SearchRequest(BaseModel):
    name: Optional[str] = None
    ids: List[int]


class GreeterResource(Resource):
    schema = Greeter
    filters = [{'name': Optional[str]}]

    @action()
    def list(self, schema_in: ListRequest = None):
        return [{**i, 'content': schema_in.filters.get('name') or ''} for i in GREETERS]

    @action()
    def search(self, schema_in: SearchRequest):
        return schema_in


class AsyncGreeterResource(Resource):
    schema = Greeter
    filters = [{'name': str | None}]

    @action()
    async def list(self, schema_in: ListRequest = None):
        return [{**i, 'content': schema_in.filters.get('name') or ''} for i in GREETERS]


@pytest.fixture
def client():
    Bali.__clear__()
    app = Bali()
    app.register([GreeterResource, AsyncGreeterResource])
    yield TestClient(app)
    Bali.__clear__()


@pytest.mark.parametrize('endpoint', ['/greeters', '/async-greeters'])
def test_list(client, endpoint):
    response = client.get(endpoint)
    assert response.status_code == 200
    assert response.json()['total'] == 3

    response = client.get(endpoint, params={'name': 'bali', 'limit': 1})
    assert response.status_code == 200
    assert response.json()['items'] == [{'id': 0, 'content': 'bali'}]


def test_custom_get_action(client):
    response = client.get('/greeters/search?name=bali&ids=1&ids=2')
    assert response.status_code == 200
    assert response.json() == {'name': 'bali', 'ids': [1, 2]}
    assert client.get('/greeters/search').status_code == 422
