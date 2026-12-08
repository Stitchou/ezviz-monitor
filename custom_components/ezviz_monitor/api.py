"""Synchronous API operations; called exclusively in HA's executor."""
from copy import deepcopy
from pyezvizapi.client import EzvizClient
from .const import HOST
from .parser import parse_inventory


def new_client(account=None, password=None, token=None):
    return EzvizClient(account=account, password=password, url=HOST, token=deepcopy(token))


def poll(client):
    return parse_inventory(client.get_device_infos())
