"""Connecting to Temporal."""

from temporalio.client import Client
from temporalio.envconfig import ClientConfig

# The address of the local development server started with `temporal server start-dev`.
LOCAL_TEMPORAL = "localhost:7233"


async def connect_to_temporal() -> Client:
    # Settings such as TEMPORAL_ADDRESS can override the local default.
    settings = ClientConfig.load_client_connect_config()
    settings.setdefault("target_host", LOCAL_TEMPORAL)
    return await Client.connect(**settings)
