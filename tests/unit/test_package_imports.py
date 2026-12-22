from importlib import import_module


def test_foundation_packages_import() -> None:
    for name in (
        "pharmaq",
        "pharmaq.domain",
        "pharmaq.application",
        "pharmaq.application.ports",
        "pharmaq.adapters",
    ):
        assert import_module(name).__name__ == name
