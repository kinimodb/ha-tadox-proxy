"""Config and Options flows for Tado X Proxy."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector

from .climate_controllers import (
    CONTROL_BACKUP_SENSOR,
    DEFAULT_MANUAL_MODE_ACTION,
    DEFAULT_SENSOR_LOSS_ACTION,
    DEFAULT_WINDOW_ACTION,
    MANUAL_MODE_ACTIONS,
    NEW_ENTRY_SENSOR_LOSS_ACTION,
    SENSOR_LOSS_ACTIONS,
    WINDOW_ACTIONS,
)
from .const import (
    CONF_AUTO_BOOST_LOCKOUT_MIN,
    CONF_AUTO_BOOST_START_C,
    CONF_AUTO_BOOST_STOP_C,
    CONF_BACKUP_TEMPERATURE_ENTITY_ID,
    CONF_BOOST_DURATION,
    CONF_CORRECTION_KI,
    CONF_CORRECTION_KP,
    CONF_EXTERNAL_TEMPERATURE_ENTITY_ID,
    CONF_FOLLOW_GRACE_S,
    CONF_FOLLOW_THRESHOLD_C,
    CONF_GAIN_FINE_MULTIPLIER,
    CONF_GAIN_FINE_THRESHOLD_C,
    CONF_GAIN_SCHEDULING,
    CONF_GAIN_STARTUP_MULTIPLIER,
    CONF_GAIN_STARTUP_THRESHOLD_C,
    CONF_INTEGRAL_DEADBAND_C,
    CONF_INTEGRAL_LEAK_MIN,
    CONF_MANUAL_MODE_ACTION,
    CONF_MANUAL_MODE_DURATION_MIN,
    CONF_MIN_CHANGE_THRESHOLD_C,
    CONF_MIN_COMMAND_INTERVAL_S,
    CONF_NAME,
    CONF_NEEDS_HEAT_OFF_C,
    CONF_NEEDS_HEAT_ON_C,
    CONF_OVERLAY_REFRESH_S,
    CONF_PRESENCE_AWAY_DELAY_S,
    CONF_PRESENCE_HOME_DELAY_S,
    CONF_PRESENCE_SENSOR_ID,
    CONF_SENSOR_GRACE_S,
    CONF_SENSOR_LOSS_ACTION,
    CONF_SOURCE_ENTITY_ID,
    CONF_URGENT_DECREASE_THRESHOLD_C,
    CONF_WINDOW_ACTION,
    CONF_WINDOW_CLOSE_DELAY_S,
    CONF_WINDOW_DELAY_S,
    CONF_WINDOW_SENSOR_ID,
    DOMAIN,
)
from .parameters import (
    DEFAULT_AUTO_BOOST_LOCKOUT_MIN,
    DEFAULT_AUTO_BOOST_START_C,
    DEFAULT_AUTO_BOOST_STOP_C,
    DEFAULT_MANUAL_MODE_DURATION_MIN,
    DEFAULT_NEEDS_HEAT_OFF_C,
    DEFAULT_NEEDS_HEAT_ON_C,
    DEFAULT_OVERLAY_REFRESH_S,
    DEFAULT_PRESENCE_AWAY_DELAY_S,
    DEFAULT_PRESENCE_HOME_DELAY_S,
    DEFAULT_SENSOR_GRACE_S,
    DEFAULT_WINDOW_CLOSE_DELAY_S,
    DEFAULT_WINDOW_DELAY_S,
    BehaviourConfig,
    RegulationConfig,
)
from .regulation import gain_thresholds_usable


class TadoxProxyConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """UI setup for the integration (initial setup)."""

    VERSION = 1
    # Raise it with every change to stored options or data that older entries
    # need, and add the step to async_migrate_entry (__init__.py).  A step
    # never changes a value someone has stored.
    # 1.2: v1.6.0; the step only raises the version (#124).
    MINOR_VERSION = 2

    async def async_step_user(self, user_input=None):
        errors: dict[str, str] = {}

        if user_input is not None:
            source_entity_id = user_input[CONF_SOURCE_ENTITY_ID]
            ext_temp_entity_id = user_input[CONF_EXTERNAL_TEMPERATURE_ENTITY_ID]
            name = (user_input.get(CONF_NAME) or "").strip() or "Tado X Proxy"

            # EntitySelector already validates entity existence on the frontend.
            # Redundant backend registry checks caused false negatives in the
            # HA Companion App where a WebView bug can delay selector init.
            await self.async_set_unique_id(source_entity_id)
            self._abort_if_unique_id_configured()

            return self.async_create_entry(
                title=name,
                data={
                    CONF_SOURCE_ENTITY_ID: source_entity_id,
                    CONF_NAME: name,
                    CONF_EXTERNAL_TEMPERATURE_ENTITY_ID: ext_temp_entity_id,
                    CONF_SENSOR_LOSS_ACTION: NEW_ENTRY_SENSOR_LOSS_ACTION,
                },
            )

        schema = vol.Schema(
            {
                vol.Required(CONF_SOURCE_ENTITY_ID): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="climate")
                ),
                vol.Required(CONF_EXTERNAL_TEMPERATURE_ENTITY_ID): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="sensor", device_class="temperature")
                ),
                vol.Required(CONF_NAME, default="Tado X Proxy"): str,
            }
        )

        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        return TadoxProxyOptionsFlow()


def _validate_sensor_loss(options: dict) -> dict[str, str]:
    """Return form errors for the backup room sensor."""
    if options.get(CONF_SENSOR_LOSS_ACTION) != CONTROL_BACKUP_SENSOR:
        return {}
    backup = options.get(CONF_BACKUP_TEMPERATURE_ENTITY_ID)
    if not backup:
        return {CONF_BACKUP_TEMPERATURE_ENTITY_ID: "backup_sensor_required"}
    if backup == options.get(CONF_EXTERNAL_TEMPERATURE_ENTITY_ID):
        return {CONF_BACKUP_TEMPERATURE_ENTITY_ID: "backup_sensor_same"}
    return {}


def _validate_needs_heat(options: dict) -> dict[str, str]:
    """Return form errors for the needs-heat thresholds.

    Switching on must take a larger gap than switching off, otherwise there
    is no hysteresis.  Reported as a base error: the fields sit in a section.
    """
    on_c = options.get(CONF_NEEDS_HEAT_ON_C, DEFAULT_NEEDS_HEAT_ON_C)
    off_c = options.get(CONF_NEEDS_HEAT_OFF_C, DEFAULT_NEEDS_HEAT_OFF_C)
    if on_c <= off_c:
        return {"base": "needs_heat_thresholds"}
    return {}


def _validate_auto_boost(options: dict) -> dict[str, str]:
    """Return form errors for the automatic boost thresholds.

    A boost must start at a larger gap than the one it ends at, otherwise it
    would end in the cycle after it started.  Checked whether or not the
    automatic boost is on: its switch sits outside the dialog and can turn it
    on later.  Reported as a base error: the fields sit in a section.
    """
    start_c = options.get(CONF_AUTO_BOOST_START_C, DEFAULT_AUTO_BOOST_START_C)
    stop_c = options.get(CONF_AUTO_BOOST_STOP_C, DEFAULT_AUTO_BOOST_STOP_C)
    if start_c <= stop_c:
        return {"base": "auto_boost_thresholds"}
    return {}


def _validate_gain_thresholds(options: dict) -> dict[str, str]:
    """Return form errors for the gain scheduling thresholds.

    Checked only while gain scheduling is on: switched off, the thresholds
    do nothing and must not keep the dialog from saving.  Reported as a base
    error: the fields sit in a section.
    """
    defaults = RegulationConfig()
    if not options.get(CONF_GAIN_SCHEDULING, defaults.gain_scheduling_enabled):
        return {}
    fine_c = options.get(CONF_GAIN_FINE_THRESHOLD_C, defaults.gain_fine_threshold_c)
    startup_c = options.get(CONF_GAIN_STARTUP_THRESHOLD_C, defaults.gain_startup_threshold_c)
    if not gain_thresholds_usable(fine_c, startup_c):
        return {"base": "gain_thresholds"}
    return {}


class TadoxProxyOptionsFlow(config_entries.OptionsFlow):
    """Per-entry options (gear icon) for tuning, presets & sensor selection."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            # Flatten section data (sections return nested dicts) into
            # a single flat dict for storage in config_entry.options.
            flat: dict = {}
            for key, value in user_input.items():
                if isinstance(value, dict):
                    flat.update(value)
                else:
                    flat[key] = value

            # Strip empty optional sensor values so they're stored as absent
            cleaned = {k: v for k, v in flat.items() if v not in (None, "")}
            # Preserve existing options not shown in this form (e.g. preset
            # temperatures set via Number entities, the follow_tado_input and
            # auto_boost_enabled flags of the switches).
            merged = dict(self.config_entry.options)
            # Remove optional sensor keys that were cleared by the user
            for key in (
                CONF_WINDOW_SENSOR_ID,
                CONF_PRESENCE_SENSOR_ID,
                CONF_BACKUP_TEMPERATURE_ENTITY_ID,
            ):
                if key not in cleaned:
                    merged.pop(key, None)
            merged.update(cleaned)
            errors = {
                **_validate_sensor_loss(merged),
                **_validate_gain_thresholds(merged),
                **_validate_needs_heat(merged),
                **_validate_auto_boost(merged),
            }
            if not errors:
                # A reload, when one is needed, is triggered by the
                # update_listener in __init__.py AFTER HA has persisted the
                # new options, avoiding stale data.  Options in
                # LIVE_OPTION_KEYS (const.py) apply without one.
                return self.async_create_entry(title="", data=merged)
            # Show the form again with the values just entered.
            return self.async_show_form(
                step_id="init", data_schema=self._options_schema(merged), errors=errors
            )

        return self.async_show_form(
            step_id="init", data_schema=self._options_schema(self.config_entry.options)
        )

    def _options_schema(self, opts) -> vol.Schema:
        """Build the options form, prefilled from *opts* (over data and defaults)."""
        data = self.config_entry.data
        defaults = RegulationConfig()
        beh_defaults = BehaviourConfig()

        current_ext_temp = opts.get(
            CONF_EXTERNAL_TEMPERATURE_ENTITY_ID,
            data.get(CONF_EXTERNAL_TEMPERATURE_ENTITY_ID),
        )

        # --- Build window sensor section schema ---
        window_schema_dict: dict = {
            vol.Optional(CONF_WINDOW_SENSOR_ID): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="binary_sensor")
            ),
            vol.Required(
                CONF_WINDOW_ACTION,
                default=opts.get(CONF_WINDOW_ACTION, DEFAULT_WINDOW_ACTION),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(WINDOW_ACTIONS),
                    translation_key=CONF_WINDOW_ACTION,
                )
            ),
            vol.Required(
                CONF_WINDOW_DELAY_S,
                default=opts.get(CONF_WINDOW_DELAY_S, DEFAULT_WINDOW_DELAY_S),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=3600, step=1,
                    mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="s",
                )
            ),
            vol.Required(
                CONF_WINDOW_CLOSE_DELAY_S,
                default=opts.get(CONF_WINDOW_CLOSE_DELAY_S, DEFAULT_WINDOW_CLOSE_DELAY_S),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=600, step=1,
                    mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="s",
                )
            ),
        }
        window_section_schema = vol.Schema(window_schema_dict)

        # Inject suggested value for optional entity selector only if set
        window_sensor = opts.get(CONF_WINDOW_SENSOR_ID)
        if window_sensor:
            window_section_schema = self.add_suggested_values_to_schema(
                window_section_schema, {CONF_WINDOW_SENSOR_ID: window_sensor}
            )

        # --- Build presence sensor section schema ---
        presence_schema_dict: dict = {
            vol.Optional(CONF_PRESENCE_SENSOR_ID): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="binary_sensor")
            ),
            vol.Required(
                CONF_PRESENCE_AWAY_DELAY_S,
                default=opts.get(CONF_PRESENCE_AWAY_DELAY_S, DEFAULT_PRESENCE_AWAY_DELAY_S),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=7200, step=1,
                    mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="s",
                )
            ),
            vol.Required(
                CONF_PRESENCE_HOME_DELAY_S,
                default=opts.get(CONF_PRESENCE_HOME_DELAY_S, DEFAULT_PRESENCE_HOME_DELAY_S),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=600, step=1,
                    mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="s",
                )
            ),
        }
        presence_section_schema = vol.Schema(presence_schema_dict)

        presence_sensor = opts.get(CONF_PRESENCE_SENSOR_ID)
        if presence_sensor:
            presence_section_schema = self.add_suggested_values_to_schema(
                presence_section_schema, {CONF_PRESENCE_SENSOR_ID: presence_sensor}
            )

        manual_section_schema = vol.Schema(
            {
                vol.Required(
                    CONF_MANUAL_MODE_ACTION,
                    default=opts.get(CONF_MANUAL_MODE_ACTION, DEFAULT_MANUAL_MODE_ACTION),
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=list(MANUAL_MODE_ACTIONS),
                        translation_key=CONF_MANUAL_MODE_ACTION,
                    )
                ),
                vol.Required(
                    CONF_MANUAL_MODE_DURATION_MIN,
                    default=opts.get(
                        CONF_MANUAL_MODE_DURATION_MIN, DEFAULT_MANUAL_MODE_DURATION_MIN
                    ),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1, max=1440, step=1,
                        mode=selector.NumberSelectorMode.BOX,
                        unit_of_measurement="min",
                    )
                ),
            }
        )

        # --- Main options schema with sections ---
        options_schema = vol.Schema(
            {
                # Top-level: external sensor + boost duration
                vol.Required(
                    CONF_EXTERNAL_TEMPERATURE_ENTITY_ID,
                    default=current_ext_temp,
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="sensor", device_class="temperature")
                ),
                vol.Required(
                    CONF_SENSOR_LOSS_ACTION,
                    default=opts.get(
                        CONF_SENSOR_LOSS_ACTION,
                        data.get(CONF_SENSOR_LOSS_ACTION, DEFAULT_SENSOR_LOSS_ACTION),
                    ),
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=list(SENSOR_LOSS_ACTIONS),
                        translation_key=CONF_SENSOR_LOSS_ACTION,
                    )
                ),
                vol.Optional(CONF_BACKUP_TEMPERATURE_ENTITY_ID): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="sensor", device_class="temperature")
                ),
                vol.Required(
                    CONF_BOOST_DURATION,
                    default=opts.get(CONF_BOOST_DURATION, defaults.presets.boost_duration_min),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1, max=120, step=1,
                        mode=selector.NumberSelectorMode.BOX,
                        unit_of_measurement="min",
                    )
                ),

                # Section: Window sensor
                vol.Required("window_sensor"): section(
                    window_section_schema,
                    {"collapsed": True},
                ),

                # Section: Presence sensor
                vol.Required("presence_sensor"): section(
                    presence_section_schema,
                    {"collapsed": True},
                ),

                # Section: Needs-heat sensor (a boiler that runs on demand)
                vol.Required("needs_heat"): section(
                    vol.Schema(
                        {
                            vol.Required(
                                CONF_NEEDS_HEAT_ON_C,
                                default=opts.get(CONF_NEEDS_HEAT_ON_C, DEFAULT_NEEDS_HEAT_ON_C),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0.0, max=2.0, step=0.1,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="°C",
                                )
                            ),
                            vol.Required(
                                CONF_NEEDS_HEAT_OFF_C,
                                default=opts.get(CONF_NEEDS_HEAT_OFF_C, DEFAULT_NEEDS_HEAT_OFF_C),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=-1.0, max=1.0, step=0.1,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="°C",
                                )
                            ),
                        }
                    ),
                    {"collapsed": True},
                ),

                # Section: Automatic boost.  Switched on and off by its switch
                # entity; its longest run is the boost duration.
                vol.Required("auto_boost"): section(
                    vol.Schema(
                        {
                            vol.Required(
                                CONF_AUTO_BOOST_START_C,
                                default=opts.get(
                                    CONF_AUTO_BOOST_START_C, DEFAULT_AUTO_BOOST_START_C
                                ),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0.3, max=3.0, step=0.1,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="°C",
                                )
                            ),
                            vol.Required(
                                CONF_AUTO_BOOST_STOP_C,
                                default=opts.get(CONF_AUTO_BOOST_STOP_C, DEFAULT_AUTO_BOOST_STOP_C),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0.0, max=2.0, step=0.1,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="°C",
                                )
                            ),
                            vol.Required(
                                CONF_AUTO_BOOST_LOCKOUT_MIN,
                                default=opts.get(
                                    CONF_AUTO_BOOST_LOCKOUT_MIN, DEFAULT_AUTO_BOOST_LOCKOUT_MIN
                                ),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0, max=1440, step=1,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="min",
                                )
                            ),
                        }
                    ),
                    {"collapsed": True},
                ),

                # Section: Manual mode (timer and what happens after it)
                vol.Required("manual_mode"): section(
                    manual_section_schema,
                    {"collapsed": True},
                ),

                # Section: PI Controller
                vol.Required("pi_controller"): section(
                    vol.Schema(
                        {
                            vol.Required(
                                CONF_CORRECTION_KP,
                                default=opts.get(CONF_CORRECTION_KP, defaults.tuning.kp),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0.0, max=5.0, step=0.1,
                                    mode=selector.NumberSelectorMode.BOX,
                                )
                            ),
                            vol.Required(
                                CONF_CORRECTION_KI,
                                default=opts.get(CONF_CORRECTION_KI, defaults.tuning.ki),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0.0, max=0.1, step=0.001,
                                    mode=selector.NumberSelectorMode.BOX,
                                )
                            ),
                            vol.Required(
                                CONF_INTEGRAL_DEADBAND_C,
                                default=opts.get(CONF_INTEGRAL_DEADBAND_C, defaults.integral_deadband_c),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0.1, max=1.0, step=0.1,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="°C",
                                )
                            ),
                            vol.Required(
                                CONF_INTEGRAL_LEAK_MIN,
                                default=opts.get(CONF_INTEGRAL_LEAK_MIN, defaults.integral_leak_min),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0, max=240, step=1,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="min",
                                )
                            ),
                        }
                    ),
                    {"collapsed": True},
                ),

                # Section: Gain Scheduling
                vol.Required("gain_scheduling"): section(
                    vol.Schema(
                        {
                            vol.Required(
                                CONF_GAIN_SCHEDULING,
                                default=opts.get(CONF_GAIN_SCHEDULING, defaults.gain_scheduling_enabled),
                            ): selector.BooleanSelector(),
                            vol.Required(
                                CONF_GAIN_FINE_MULTIPLIER,
                                default=opts.get(CONF_GAIN_FINE_MULTIPLIER, defaults.gain_fine_multiplier),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0.3, max=1.5, step=0.1,
                                    mode=selector.NumberSelectorMode.BOX,
                                )
                            ),
                            vol.Required(
                                CONF_GAIN_STARTUP_MULTIPLIER,
                                default=opts.get(CONF_GAIN_STARTUP_MULTIPLIER, defaults.gain_startup_multiplier),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=1.0, max=3.0, step=0.1,
                                    mode=selector.NumberSelectorMode.BOX,
                                )
                            ),
                            vol.Required(
                                CONF_GAIN_STARTUP_THRESHOLD_C,
                                default=opts.get(CONF_GAIN_STARTUP_THRESHOLD_C, defaults.gain_startup_threshold_c),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0.5, max=5.0, step=0.1,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="°C",
                                )
                            ),
                            vol.Required(
                                CONF_GAIN_FINE_THRESHOLD_C,
                                default=opts.get(CONF_GAIN_FINE_THRESHOLD_C, defaults.gain_fine_threshold_c),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0.1, max=2.0, step=0.1,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="°C",
                                )
                            ),
                        }
                    ),
                    {"collapsed": True},
                ),

                # Section: TRV Communication
                vol.Required("trv_communication"): section(
                    vol.Schema(
                        {
                            vol.Required(
                                CONF_MIN_COMMAND_INTERVAL_S,
                                default=opts.get(CONF_MIN_COMMAND_INTERVAL_S, defaults.min_command_interval_s),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=60, max=600, step=30,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="s",
                                )
                            ),
                            vol.Required(
                                CONF_MIN_CHANGE_THRESHOLD_C,
                                default=opts.get(CONF_MIN_CHANGE_THRESHOLD_C, defaults.min_change_threshold_c),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0.1, max=1.0, step=0.1,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="°C",
                                )
                            ),
                            vol.Required(
                                CONF_OVERLAY_REFRESH_S,
                                default=opts.get(CONF_OVERLAY_REFRESH_S, DEFAULT_OVERLAY_REFRESH_S),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0, max=3600, step=60,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="s",
                                )
                            ),
                        }
                    ),
                    {"collapsed": True},
                ),

                # Section: Behaviour thresholds
                vol.Required("behaviour"): section(
                    vol.Schema(
                        {
                            vol.Required(
                                CONF_SENSOR_GRACE_S,
                                default=opts.get(CONF_SENSOR_GRACE_S, DEFAULT_SENSOR_GRACE_S),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0, max=1800, step=30,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="s",
                                )
                            ),
                            vol.Required(
                                CONF_FOLLOW_THRESHOLD_C,
                                default=opts.get(CONF_FOLLOW_THRESHOLD_C, beh_defaults.follow_threshold_c),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0.1, max=2.0, step=0.1,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="°C",
                                )
                            ),
                            vol.Required(
                                CONF_FOLLOW_GRACE_S,
                                default=opts.get(CONF_FOLLOW_GRACE_S, beh_defaults.follow_grace_s),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=5, max=120, step=5,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="s",
                                )
                            ),
                            vol.Required(
                                CONF_URGENT_DECREASE_THRESHOLD_C,
                                default=opts.get(CONF_URGENT_DECREASE_THRESHOLD_C, beh_defaults.urgent_decrease_threshold_c),
                            ): selector.NumberSelector(
                                selector.NumberSelectorConfig(
                                    min=0.5, max=3.0, step=0.1,
                                    mode=selector.NumberSelectorMode.BOX,
                                    unit_of_measurement="°C",
                                )
                            ),
                        }
                    ),
                    {"collapsed": True},
                ),
            }
        )

        backup_sensor = opts.get(CONF_BACKUP_TEMPERATURE_ENTITY_ID)
        if backup_sensor:
            options_schema = self.add_suggested_values_to_schema(
                options_schema, {CONF_BACKUP_TEMPERATURE_ENTITY_ID: backup_sensor}
            )
        return options_schema
