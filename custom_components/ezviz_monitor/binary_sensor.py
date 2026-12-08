from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from .entity import EzvizEntity, discover


class EzvizCharging(EzvizEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.BATTERY_CHARGING

    def __init__(self, coordinator, serial):
        super().__init__(coordinator, serial, 'charging', 'Recharge au dernier relevé', 'binary_sensor')

    @property
    def is_on(self):
        return self.value


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    discover(coordinator, entry, async_add_entities, lambda serial: [EzvizCharging(coordinator, serial)])
