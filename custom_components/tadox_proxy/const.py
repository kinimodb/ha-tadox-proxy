"""Constants for the Tado X Proxy integration."""

from __future__ import annotations

from homeassistant.components.climate import (
    PRESET_AWAY,
    PRESET_BOOST,
    PRESET_COMFORT,
    PRESET_ECO,
)

DOMAIN = "tadox_proxy"

CONF_SOURCE_ENTITY_ID = "source_entity_id"
CONF_NAME = "name"
CONF_EXTERNAL_TEMPERATURE_ENTITY_ID = "external_temperature_entity_id"

# Preset configuration keys (stored in options)
CONF_COMFORT_TARGET = "comfort_target"
CONF_ECO_TARGET = "eco_target"
CONF_BOOST_TARGET = "boost_target"
CONF_BOOST_DURATION = "boost_duration"
CONF_AWAY_TARGET = "away_target"
CONF_FROST_PROTECTION_TARGET = "frost_protection_target"

# Optional behaviour flags (stored in options)
CONF_FOLLOW_TADO_INPUT = "follow_tado_input"

# Window sensor (binary_sensor) – optional external trigger
CONF_WINDOW_SENSOR_ID = "window_sensor_id"
CONF_WINDOW_DELAY_S = "window_delay_s"
CONF_WINDOW_CLOSE_DELAY_S = "window_close_delay_s"
# What an open window does to the TRV – one of the WINDOW_ACTIONS in
# climate_controllers (frost_protection / off).
CONF_WINDOW_ACTION = "window_action"

# Presence sensor (binary_sensor) – optional external trigger
CONF_PRESENCE_SENSOR_ID = "presence_sensor_id"
CONF_PRESENCE_AWAY_DELAY_S = "presence_away_delay_s"
CONF_PRESENCE_HOME_DELAY_S = "presence_home_delay_s"

# Manual mode (stored in options).
CONF_MANUAL_MODE_ACTION = "manual_mode_action"
CONF_MANUAL_MODE_DURATION_MIN = "manual_mode_duration_min"

# Custom preset name (not a HA built-in)
PRESET_FROST_PROTECTION = "frost_protection"

# Behavioural thresholds (stored in options, override BehaviourConfig defaults)
CONF_FOLLOW_THRESHOLD_C = "follow_threshold_c"
CONF_FOLLOW_GRACE_S = "follow_grace_s"
CONF_URGENT_DECREASE_THRESHOLD_C = "urgent_decrease_threshold_c"

# Sensor resilience
CONF_SENSOR_GRACE_S = "sensor_grace_s"
# What happens once the room sensor's grace period has expired – one of the
# CONTROL_* modes in climate_controllers (hold / backup_sensor / trv).
CONF_SENSOR_LOSS_ACTION = "sensor_loss_action"
CONF_BACKUP_TEMPERATURE_ENTITY_ID = "backup_temperature_entity_id"

# Overlay refresh (for cloud-API integrations with timer-based overlays)
CONF_OVERLAY_REFRESH_S = "overlay_refresh_s"

# Needs-heat sensor: on above the first gap (error_c), off at the second one
CONF_NEEDS_HEAT_ON_C = "needs_heat_on_c"
CONF_NEEDS_HEAT_OFF_C = "needs_heat_off_c"

# Automatic boost: on/off (written by its switch entity), start and stop gap
# below the target of the user choice, and the lockout after a boost (options
# dialog).  Its longest run is CONF_BOOST_DURATION.
CONF_AUTO_BOOST_ENABLED = "auto_boost_enabled"
CONF_AUTO_BOOST_START_C = "auto_boost_start_c"
CONF_AUTO_BOOST_STOP_C = "auto_boost_stop_c"
CONF_AUTO_BOOST_LOCKOUT_MIN = "auto_boost_lockout_min"

# PI controller tuning keys (stored in options)
CONF_CORRECTION_KP = "correction_kp"
CONF_CORRECTION_KI = "correction_ki"

# Adaptive gain scheduling
CONF_GAIN_SCHEDULING = "gain_scheduling_enabled"
CONF_GAIN_FINE_MULTIPLIER = "gain_fine_multiplier"
CONF_GAIN_STARTUP_MULTIPLIER = "gain_startup_multiplier"
CONF_GAIN_STARTUP_THRESHOLD_C = "gain_startup_threshold_c"
CONF_GAIN_FINE_THRESHOLD_C = "gain_fine_threshold_c"
CONF_MIN_COMMAND_INTERVAL_S = "min_command_interval_s"
CONF_MIN_CHANGE_THRESHOLD_C = "min_change_threshold_c"
CONF_INTEGRAL_DEADBAND_C = "integral_deadband_c"
# Leak time of the integral near the target, in minutes (0 = off)
CONF_INTEGRAL_LEAK_MIN = "integral_leak_min"

# Options the climate entity applies live via its update listener: those
# written at runtime by the number/switch entities, the needs-heat thresholds
# from the options dialog, which only change what the needs-heat sensor
# shows, and the automatic boost options, which PresetLayers takes over
# live.  They must NOT trigger a full integration reload: that would end a
# running boost, restart or cut short a running delay of the window or
# nobody-home layer, and reset the PI integral (a layer that holds the room
# keeps holding it).  A change to any other option reloads (__init__.py).
LIVE_OPTION_KEYS = frozenset({
    CONF_COMFORT_TARGET,
    CONF_ECO_TARGET,
    CONF_BOOST_TARGET,
    CONF_AWAY_TARGET,
    CONF_FROST_PROTECTION_TARGET,
    CONF_FOLLOW_TADO_INPUT,
    CONF_NEEDS_HEAT_ON_C,
    CONF_NEEDS_HEAT_OFF_C,
    CONF_AUTO_BOOST_ENABLED,
    CONF_AUTO_BOOST_START_C,
    CONF_AUTO_BOOST_STOP_C,
    CONF_AUTO_BOOST_LOCKOUT_MIN,
})

# The climate state attributes read back on restart are defined in
# preset_layers, which owns that state.


# Ordered list of presets shown in the UI.
# PRESET_NONE ("Manuell") activates when the user moves the temperature
# slider directly instead of selecting a named preset.
PRESET_LIST = [
    PRESET_COMFORT,
    PRESET_ECO,
    PRESET_BOOST,
    PRESET_AWAY,
    PRESET_FROST_PROTECTION,
]
