from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN


class EzvizEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, serial, key, name, platform):
        super().__init__(coordinator)
        self.serial = serial
        self.key = key
        record = coordinator.data[serial]
        self._attr_unique_id = f'{serial}_{key}'
        self._attr_name = name
        self.entity_id = f'{platform}.{record["prefix"]}_{key}'
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, serial)}, name=record['name'], manufacturer='EZVIZ', model=record['model'])

    @property
    def value(self):
        return self.coordinator.data.get(self.serial, {}).get(self.key)

    @property
    def available(self):
        return super().available and self.serial in self.coordinator.data and self.value is not None


def discover(coordinator, entry, async_add_entities, factory):
    """Discover battery devices, including ones appearing after setup."""
    seen = set()
    def update():
        new = set(coordinator.data or {}) - seen
        if new:
            entities = [entity for serial in sorted(new) for entity in factory(serial)]
            seen.update(new)
            async_add_entities(entities)
    entry.async_on_unload(coordinator.async_add_listener(update))
    update()
