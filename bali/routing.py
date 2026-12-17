import functools
import inspect
from typing import List

from fastapi import APIRouter as FastAPIRouter

from bali.core import db
from .application import GzipRoute
from .exceptions import DBSetupException


class APIRoute(GzipRoute):
    def __init__(self, path, endpoint, **kwargs):
        # inject sqlalchemy scope session remove to endpoint
        #
        # The endpoint must be wrapped before route initialized, FastAPI builds
        # `dependant` from the endpoint again when the router is included
        if not inspect.iscoroutinefunction(endpoint):
            endpoint = self._inject_scoped_session_clear(endpoint)
        super().__init__(path, endpoint, **kwargs)

    @staticmethod
    def _inject_scoped_session_clear(endpoint: callable):
        @functools.wraps(endpoint)
        def injected_endpoint(*args, **kwargs):
            try:
                return endpoint(*args, **kwargs)
            finally:
                try:
                    db.s.remove()
                except DBSetupException:
                    pass

        return injected_endpoint


class APIRouter(FastAPIRouter):
    def add_api_route(self, *args, **kwargs):
        kwargs.update(route_class_override=APIRoute)
        return super().add_api_route(*args, **kwargs)

    def get(self, path, *args, **kwargs):
        self.remove_api_route(path, ['GET'])
        return super().get(path, *args, **kwargs)

    def post(self, path, *args, **kwargs):
        self.remove_api_route(path, ['POST'])
        return super().post(path, *args, **kwargs)

    def patch(self, path, *args, **kwargs):
        self.remove_api_route(path, ['PATCH'])
        return super().patch(path, *args, **kwargs)

    def delete(self, path, *args, **kwargs):
        self.remove_api_route(path, ['DELETE'])
        return super().delete(path, *args, **kwargs)

    def remove_api_route(self, path: str, methods: List[str]):
        methods = set(methods)

        for r in list(self.routes):
            # included routers have no `path`
            if getattr(r, 'path', None) == f'{self.prefix}{path}' and r.methods == methods:
                self.routes.remove(r)

