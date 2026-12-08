"""Pure parsing of raw EZVIZ inventory; no network, no HA dependency."""
from datetime import datetime
import json
import re
import unicodedata


def nodes(value, depth=0):
    if depth > 25:
        return
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from nodes(child, depth + 1)
    elif isinstance(value, list):
        for child in value:
            yield from nodes(child, depth + 1)
    elif isinstance(value, str) and value.lstrip().startswith(('{', '[')):
        try:
            yield from nodes(json.loads(value), depth + 1)
        except (ValueError, RecursionError):
            pass


def first(parts, *keys):
    for key in keys:
        for part in parts:
            for k, v in part.items():
                if k.casefold() == key.casefold() and v is not None and v != '':
                    return v
    return None


def integer(value, low, high):
    if isinstance(value, bool):
        return None
    try:
        n = float(value)
        return int(n) if n.is_integer() and low <= n <= high else None
    except (ValueError, TypeError, OverflowError):
        return None


def timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        result = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return result if result.utcoffset() is not None else None
    except ValueError:
        return None


def slug(value):
    normalized = unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '_', normalized).strip('_')


def parse_inventory(raw):
    if not isinstance(raw, dict):
        raise ValueError('Inventaire EZVIZ invalide')
    result = {}
    for serial, device in raw.items():
        if not isinstance(device, dict):
            continue
        parts = list(nodes(device))
        info = device.get('deviceInfos')
        info = info if isinstance(info, dict) else {}
        name = str(info.get('name') or first(parts, 'deviceName', 'name') or 'EZVIZ')
        model = first([info], 'deviceModel', 'model', 'deviceType')
        rows = first(parts, 'BatteryDetails')
        if isinstance(rows, str):
            try:
                rows = json.loads(rows)
            except ValueError:
                rows = None
        if isinstance(rows, dict):
            rows = [rows]
        batteries = [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []
        # Do not silently attribute a secondary battery's timestamp to the main battery.
        main = batteries[0] if len(batteries) == 1 else {}
        level = integer(first(parts, 'powerRemaining'), 0, 100)
        detail_level = integer(main.get('remain'), 0, 100)
        if level is None:
            level = detail_level
        status = integer(first(parts, 'powerStatus'), 0, 4)
        if status is None:
            status = integer(main.get('status'), 0, 4)
        if level is None and status is None and not batteries:
            continue
        consistent = (detail_level is not None and detail_level == level and
                      (main.get('status') is None or integer(main.get('status'), 0, 4) == status))
        stamp = timestamp(main.get('reportTime')) if consistent else None
        source = integer(main.get('chargingType'), 0, 1)
        # EZVIZ inventory exposes WIFI.signal alongside WIFI.ssid.
        # Do not scan generic 'signal' across unrelated sections.
        wifi_section = device.get('WIFI')
        wifi_section = wifi_section if isinstance(wifi_section, dict) else {}
        wifi = integer(wifi_section.get('signal'), 0, 100)
        if wifi is None:
            wifi = integer(first(parts, 'wifiSignal', 'wiFiSignal', 'wifiStrength'), -120, 100)
        ssid = wifi_section.get('ssid') or first(parts, 'wifiSsid', 'ssid')
        ident = slug(name)
        if ident == 'visio_entree' or 'ep3x' in ident or 'ep3x' in str(model).lower():
            prefix, model = 'ezviz_ep3x_pro', 'EP3x Pro'
        elif ident == 'sd7' or 'sd7' in str(model).lower():
            prefix, model = 'ezviz_sd7', 'SD7'
        else:
            prefix = 'ezviz_' + (ident or slug(str(serial)) or 'device')
        result[str(serial)] = {
            'name': name, 'model': model, 'prefix': prefix, 'battery': level,
            'charge_state': {0:'not_charging',1:'charging',2:'full',3:'no_battery',4:'fault'}.get(status),
            'charging': status == 1 if status in (0, 1, 2) else None,
            'source': {0:'power_adapter',1:'solar'}.get(source),
            'report_time': stamp, 'wifi_signal': wifi,
            'wifi_ssid': ssid if isinstance(ssid, str) else None,
        }
    return result
