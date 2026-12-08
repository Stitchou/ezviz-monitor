"""One cloud inventory acquisition per update interval, all devices together."""
import asyncio
from datetime import timedelta
import logging
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from pyezvizapi.exceptions import EzvizAuthTokenExpired, EzvizAuthVerificationCode
from .api import new_client, poll
from .const import CONF_INTERVAL, CONF_TOKEN, DEFAULT_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class EzvizCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(hass, _LOGGER, name=DOMAIN, config_entry=entry,
                         update_interval=timedelta(minutes=entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)),
                         always_update=False)
        self.entry = entry
        self.client = None
        self.lock = asyncio.Lock()
        self.stopping = False

    def _fetch(self):
        if self.client is None:
            self.client = new_client(token=self.entry.data[CONF_TOKEN])
            try:
                self.client.login()
            except Exception:
                self.client.close_session()
                self.client = None
                raise
        data = poll(self.client)
        return data, self.client.export_token()

    async def _async_update_data(self):
        async with self.lock:
            if self.stopping:
                raise UpdateFailed('Intégration en cours de déchargement')
            try:
                job = self.hass.async_add_executor_job(self._fetch)
                try:
                    data, token = await asyncio.shield(job)
                except asyncio.CancelledError:
                    # Wait for the worker before releasing the lock or closing its session.
                    try:
                        await job
                    except Exception:
                        pass
                    raise
            except (EzvizAuthTokenExpired, EzvizAuthVerificationCode) as exc:
                raise ConfigEntryAuthFailed('Session EZVIZ expirée') from exc
            except Exception as exc:
                raise UpdateFailed(f'Consultation EZVIZ échouée ({type(exc).__name__})') from None
            if token != self.entry.data.get(CONF_TOKEN):
                self.hass.config_entries.async_update_entry(self.entry, data={**self.entry.data, CONF_TOKEN: token})
            return data

    async def async_close(self):
        self.stopping = True
        async with self.lock:
            if self.client is not None:
                await self.hass.async_add_executor_job(self.client.close_session)
                self.client = None
