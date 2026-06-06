import importlib
import inspect
import pkgutil
import re

from noise.Noise import Noise, IdentityNoise


def _camel_to_snake(name: str) -> str:
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()


def _discover() -> dict[str, tuple[type, str]]:
    result = {}
    for module_info in pkgutil.iter_modules(__path__):
        if module_info.name == 'Noise':
            continue
        mod = importlib.import_module(f"noise.{module_info.name}")
        for _, cls in inspect.getmembers(mod, inspect.isclass):
            if issubclass(cls, Noise) and cls is not Noise and cls.__module__ == mod.__name__:
                params = list(inspect.signature(cls.__init__).parameters.keys())
                noise_param = params[1] if len(params) > 1 else None
                result[_camel_to_snake(cls.__name__)] = (cls, noise_param)
                break
    return result


NOISE_CLASSES: dict[str, tuple[type, str]] = _discover()


def reload_noise_classes() -> None:
    NOISE_CLASSES.clear()
    NOISE_CLASSES.update(_discover())


def make_noise(noise_type: str, value: float) -> Noise:
    if noise_type not in NOISE_CLASSES:
        raise ValueError(f"Unknown noise type '{noise_type}'. Available: {list(NOISE_CLASSES)}")
    cls, param = NOISE_CLASSES[noise_type]
    return cls(**{param: value})
