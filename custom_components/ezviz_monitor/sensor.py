from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.const import PERCENTAGE
from .entity import EzvizEntity, discover

SPECS = {
    'battery': ('Batterie', SensorDeviceClass.BATTERY, PERCENTAGE, SensorStateClass.MEASUREMENT, None),
    'charge_state': ('État de charge', None, None, None, 'mdi:battery-charging'),
    'source': ('Source déclarée', None, None, None, 'mdi:power-plug'),
    'report_time': ('Dernier relevé batterie', SensorDeviceClass.TIMESTAMP, None, None, None),
    'wifi_signal': ('Signal Wi-Fi brut', None, None, None, 'mdi:wifi'),
    'wifi_ssid': ('Réseau Wi-Fi', None, None, None, 'mdi:router-wireless'),
}


class EzvizSensor(EzvizEntity, SensorEntity):
    def __init__(self, coordinator, serial, key):
        name, device_class, unit, state_class, icon = SPECS[key]
        super().__init__(coordinator, serial, key, name, 'sensor')
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = unit
        self._attr_state_class = state_class
        self._attr_icon = icon

    @property
    def native_value(self):
        return self.value


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    discover(coordinator, entry, async_add_entities,
             lambda serial: [EzvizSensor(coordinator, serial, key) for key in SPECS])
