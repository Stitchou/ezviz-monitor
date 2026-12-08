"""One cloud inventory acquisition per update interval, all devices together."""
import asyncio
from datetime import datetime, timedelta, timezone
import logging
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from pyezvizapi.exceptions import EzvizAuthTokenExpired, EzvizAuthVerificationCode
from .api import new_client, poll
from .history import enrich_inventory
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
        self.history_store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.history")
        self.history = None
        self.history_dirty = False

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
            if self.history is None:
                stored = await self.history_store.async_load()
                self.history = stored if isinstance(stored, dict) else {}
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
            enriched = enrich_inventory(data, self.history, datetime.now(timezone.utc))
            self.history_dirty = True
            try:
                await self.history_store.async_save(self.history)
                self.history_dirty = False
            except Exception as exc:
                # Keep the samples in memory and retry on the next successful poll.
                _LOGGER.warning('Historique EZVIZ non sauvegardé (%s)', type(exc).__name__)
            return enriched

    async def async_close(self):
        self.stopping = True
        async with self.lock:
            if self.history_dirty and self.history is not None:
                try:
                    await self.history_store.async_save(self.history)
                    self.history_dirty = False
                except Exception as exc:
                    _LOGGER.warning('Historique EZVIZ non sauvegardé (%s)', type(exc).__name__)
            if self.client is not None:
                await self.hass.async_add_executor_job(self.client.close_session)
                self.client = None
