"""Discover sprite packages here; adding a folder does not change the engine."""
from importlib import import_module
from pkgutil import iter_modules


def discover():
    found = []
    for module in iter_modules(__path__):
        if module.ispkg:
            package = import_module(f'{__name__}.{module.name}')
            if hasattr(package, 'CHARACTER'):
                found.append(package.CHARACTER)
    return sorted(found, key=lambda character: character.id)


REGISTRY = discover()
