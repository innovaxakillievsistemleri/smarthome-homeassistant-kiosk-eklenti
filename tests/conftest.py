import sys

import pytest

if sys.platform == "win32":
    # Windows'ta asyncio döngüsü kendi içinde soket açar; HA test eklentisinin soket engeli burada kapatılır.
    # Linux'ta (HA'nın kendi ortamı) engel olduğu gibi çalışır.
    import pytest_socket

    pytest_socket.disable_socket = lambda *args, **kwargs: None
    pytest_socket.socket_allow_hosts = lambda *args, **kwargs: None


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield
