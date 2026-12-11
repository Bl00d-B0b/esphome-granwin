import esphome.codegen as cg
from esphome.components import number
import esphome.config_validation as cv
from esphome.const import (
    CONF_MAX_VALUE,
    CONF_MIN_VALUE,
    CONF_NUMBER_DATAPOINT,
    CONF_STEP,
)
from esphome.types import ConfigType

from .. import CONF_GRANWIN_ID, CONF_SIGNED, Granwin, granwin_ns, register_granwin_child

DEPENDENCIES = ["granwin"]

GranwinNumber = granwin_ns.class_("GranwinNumber", number.Number)


def validate_min_max(config: ConfigType) -> ConfigType:
    if config[CONF_MAX_VALUE] <= config[CONF_MIN_VALUE]:
        raise cv.Invalid("max_value must be greater than min_value")
    if config[CONF_MIN_VALUE] < 0 and not config[CONF_SIGNED]:
        raise cv.Invalid("a negative min_value needs signed: true")
    return config


CONFIG_SCHEMA = cv.All(
    number.number_schema(GranwinNumber).extend(
        {
            cv.GenerateID(CONF_GRANWIN_ID): cv.use_id(Granwin),
            cv.Required(CONF_NUMBER_DATAPOINT): cv.uint8_t,
            cv.Required(CONF_MIN_VALUE): cv.int_,
            cv.Required(CONF_MAX_VALUE): cv.int_,
            cv.Optional(CONF_SIGNED, default=False): cv.boolean,
            cv.Optional(CONF_STEP, default=1): cv.int_range(min=1),
        }
    ),
    validate_min_max,
)


async def to_code(config: ConfigType) -> None:
    var = await number.new_number(
        config,
        min_value=config[CONF_MIN_VALUE],
        max_value=config[CONF_MAX_VALUE],
        step=config[CONF_STEP],
    )
    await register_granwin_child(var, config, config[CONF_NUMBER_DATAPOINT])
    if config[CONF_SIGNED]:
        cg.add(var.set_signed(True))
