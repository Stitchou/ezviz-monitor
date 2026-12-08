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
    'last_poll': ('Dernière lecture du cloud', SensorDeviceClass.TIMESTAMP, None, None, None),
    'report_age': ('Âge du relevé à la dernière lecture', None, 'h', None, 'mdi:clock-outline'),
    'freshness': ('Fraîcheur du relevé', None, None, None, 'mdi:clock-check-outline'),
    'history_basis': ('Base temporelle de l’historique', None, None, None, 'mdi:calendar-clock'),
    'battery_delta_24h': ('Variation batterie 24 h', None, 'pt', None, 'mdi:delta'),
    'battery_delta_7d': ('Variation batterie 7 jours', None, 'pt', None, 'mdi:delta'),
    'last_charging': ('Dernière recharge observée', SensorDeviceClass.TIMESTAMP, None, None, None),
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
