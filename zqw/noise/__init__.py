import importlib
import inspect
import pkgutil

from noise.Noise import Noise, IdentityNoise


def _discover() -> dict[str, type]:
    result = {}
    for module_info in pkgutil.iter_modules(__path__):
        if module_info.name == 'Noise':
            continue
        mod = importlib.import_module(f"noise.{module_info.name}")
        for _, cls in inspect.getmembers(mod, inspect.isclass):
            if issubclass(cls, Noise) and cls is not Noise and cls.__module__ == mod.__name__:
                result[cls.__name__] = cls
                break
    return result


NOISE_CLASSES: dict[str, type] = _discover()


def reload_noise_classes() -> None:
    NOISE_CLASSES.clear()
    NOISE_CLASSES.update(_discover())
