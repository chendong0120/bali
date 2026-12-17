import asyncio
import math
import re
from datetime import datetime, date
from decimal import Decimal
from enum import Enum

from google.protobuf import json_format
from google.protobuf.descriptor import FieldDescriptor

from .dateparse import *
from .timezone import StrTzInfoType, make_aware


# Only extended ISO 8601 format is recognized, `fromisoformat` also accepts
# compact format (like `20240101`) since Python 3.11
ISO_DATE_PATTERN = re.compile(r'\d{4}-\d{2}-\d{2}')


class ProtobufParser(json_format._Parser):  # noqa
    def _ConvertValueMessage(self, value, message, path):
        """Convert a JSON representation into Value message."""
        if isinstance(value, (str, int, float)):
            # included `str`/`int` mixed enums
            super()._ConvertValueMessage(value, message, path)
        elif isinstance(value, Enum):
            message.string_value = value.name
        elif isinstance(value, date):
            # `datetime` is subclass of `date`
            message.string_value = value.isoformat()
        elif isinstance(value, Decimal):
            message.string_value = str(value)
        else:
            super()._ConvertValueMessage(value, message, path)


class ProtobufPrinter(json_format._Printer):  # noqa
    def __init__(self, *args, float_precision=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.float_format = f'.{float_precision}g' if float_precision else None

    def _FieldToJsonObject(self, field, value):
        """Converts field value according to Proto3 JSON Specification."""
        if field.type == FieldDescriptor.TYPE_STRING:
            if not ISO_DATE_PATTERN.match(value):
                return value
            try:
                return date.fromisoformat(value)
            except ValueError:
                try:
                    return datetime.fromisoformat(value)
                except ValueError:
                    return value

        if field.type in (
            FieldDescriptor.TYPE_FLOAT, FieldDescriptor.TYPE_DOUBLE
        ) and math.isfinite(value):
            if self.float_format:
                return float(format(value, self.float_format))
            return int(value) if value == int(value) else value

        return super()._FieldToJsonObject(field, value)


def MessageToDict(  # noqa
        message,
        including_default_value_fields=False,
        preserving_proto_field_name=False,
        use_integers_for_enums=False,
        descriptor_pool=None,
        float_precision=None,
):
    printer = ProtobufPrinter(
        preserving_proto_field_name=preserving_proto_field_name,
        use_integers_for_enums=use_integers_for_enums,
        descriptor_pool=descriptor_pool,
        always_print_fields_with_no_presence=including_default_value_fields,
        float_precision=float_precision,
    )
    return printer._MessageToJsonObject(message)  # noqa


def ParseDict(  # noqa
    js_dict,
    message,
    ignore_unknown_fields=False,
    descriptor_pool=None,
):
    parser = ProtobufParser(
        ignore_unknown_fields, descriptor_pool, max_recursion_depth=100
    )
    parser.ConvertMessage(js_dict, message, '')

    return message


def get_beginning_datetime(
    *,
    year: int,
    month: int = 1,
    day: int = 1,
    timezone: StrTzInfoType = None,
    is_dst: bool = False,
) -> datetime:
    _datetime = datetime(year, month, day)
    return make_aware(_datetime, timezone=timezone, is_dst=is_dst)


def sync_exec(coro):
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        # Event loop is no longer created implicitly since Python 3.14
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)
