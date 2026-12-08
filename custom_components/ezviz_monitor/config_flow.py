"""Configuration, MFA and reauthentication; passwords are not stored in entry data."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_USERNAME, CONF_PASSWORD
from homeassistant.helpers import selector
from pyezvizapi.exceptions import EzvizAuthVerificationCode, EzvizAuthTokenExpired
from .api import new_client, poll
from .const import DOMAIN, CONF_TOKEN, CONF_INTERVAL, DEFAULT_INTERVAL


class EzvizMonitorConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1
    _client = None
    _account = None
    _reauth = False

    async def _close(self):
        if self._client is not None:
            await self.hass.async_add_executor_job(self._client.close_session)
            self._client = None

    async def async_step_reauth(self, entry_data):
        self._reauth = True
        return await self.async_step_user()

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            self._account = user_input[CONF_USERNAME].strip()
            await self.async_set_unique_id(self._account.casefold())
            if self._reauth:
                if self._get_reauth_entry().unique_id != self.unique_id:
                    return self.async_abort(reason='wrong_account')
            else:
                self._abort_if_unique_id_configured()
            await self._close()
            try:
                self._client = await self.hass.async_add_executor_job(new_client, self._account, user_input[CONF_PASSWORD])
                await self.hass.async_add_executor_job(self._client.login)
                return await self._finish()
            except EzvizAuthVerificationCode as exc:
                if getattr(exc, 'code_sent', True):
                    return await self.async_step_mfa()
                errors['base'] = 'mfa_unavailable'
            except EzvizAuthTokenExpired:
                errors['base'] = 'invalid_auth'
            except Exception:
                errors['base'] = 'cannot_connect'
            await self._close()
        return self.async_show_form(step_id='user', data_schema=vol.Schema({
            vol.Required(CONF_USERNAME, default=self._account or ''): str,
            vol.Required(CONF_PASSWORD): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
        }), errors=errors)

    async def async_step_mfa(self, user_input=None):
        errors = {}
        if self._client is None:
            return await self.async_step_user()
        if user_input is not None:
            try:
                await self.hass.async_add_executor_job(lambda: self._client.login(sms_code=user_input['code'].strip()))
                return await self._finish()
            except Exception:
                if self._client is None:
                    return await self.async_step_user()
                errors['base'] = 'invalid_code'
        return self.async_show_form(step_id='mfa', data_schema=vol.Schema({vol.Required('code'): str}), errors=errors)

    async def _finish(self):
        try:
            devices = await self.hass.async_add_executor_job(poll, self._client)
            token = await self.hass.async_add_executor_job(self._client.export_token)
        finally:
            await self._close()
        if not devices:
            return self.async_abort(reason='no_devices')
        data = {CONF_USERNAME: self._account, CONF_TOKEN: token}
        if self._reauth:
            return self.async_update_reload_and_abort(self._get_reauth_entry(), data_updates=data)
        return self.async_create_entry(title='EZVIZ Monitor', data=data)

    @staticmethod
    def async_get_options_flow(config_entry):
        return EzvizOptionsFlow()


class EzvizOptionsFlow(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title='', data=user_input)
        return self.async_show_form(step_id='init', data_schema=vol.Schema({
            vol.Required(CONF_INTERVAL, default=self.config_entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)): vol.All(vol.Coerce(int), vol.Range(min=5, max=1440)),
        }))
