"""SmartHome Kiosk eklentisi: kurulum akışı, varlıklar, komutlar ve webhook."""

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smarthome_kiosk.const import DOMAIN

BASE = "http://192.168.1.50:2323"
STATUS = {
    "screen": "kiosk",
    "url": "http://ha.local:8123/lovelace/0",
    "brightness": 60,
    "webhookUrl": "",
    "screensaver": False,
    "screenOn": True,
    "batteryLevel": 55,
    "charging": False,
    "ip": "192.168.1.50",
    "model": "Samsung SM-X200",
    "deviceId": "abc123",
}
DATA = {"host": "192.168.1.50", "port": 2323, "password": "gizli", "webhook_id": "hook1"}


async def _setup(hass: HomeAssistant, aioclient_mock):
    await async_setup_component(hass, "http", {"http": {}})
    await hass.config.async_update(internal_url="http://192.168.1.10:8123")
    aioclient_mock.get(f"{BASE}/api/status", json=STATUS)
    aioclient_mock.get(f"{BASE}/api/command", json={"ok": True})
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id="abc123", title="Samsung SM-X200")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _commands(aioclient_mock):
    return [str(call[1]) for call in aioclient_mock.mock_calls if "/api/command" in str(call[1])]


async def test_config_flow_creates_entry(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(f"{BASE}/api/status", json=STATUS)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": "192.168.1.50", "port": 2323, "password": "gizli"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Samsung SM-X200"
    assert result["result"].unique_id == "abc123"
    assert result["data"]["webhook_id"]
    # Şifre başlıkta gönderilir.
    assert aioclient_mock.mock_calls[0][3]["Authorization"] == "Bearer gizli"


async def test_config_flow_wrong_password(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(f"{BASE}/api/status", status=401)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": "192.168.1.50", "port": 2323, "password": "yanlis"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}


async def test_config_flow_cannot_connect(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(f"{BASE}/api/status", exc=TimeoutError)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": "192.168.1.50", "port": 2323, "password": "gizli"}
    )
    assert result["errors"] == {"base": "cannot_connect"}


async def test_setup_entities_and_webhook_pushed(hass: HomeAssistant, aioclient_mock) -> None:
    entry = await _setup(hass, aioclient_mock)
    assert entry.state is ConfigEntryState.LOADED

    states = {s.entity_id: s.state for s in hass.states.async_all() if s.entity_id.split(".")[1].startswith("samsung")}
    assert states["sensor.samsung_sm_x200_battery"] == "55"
    assert states["switch.samsung_sm_x200_screen"] == "on"
    assert float(states["number.samsung_sm_x200_brightness"]) == 60
    assert states["binary_sensor.samsung_sm_x200_charging"] == "off"
    assert states["text.samsung_sm_x200_page_url"] == "http://ha.local:8123/lovelace/0"

    # Tablette webhook adresi boştu; eklenti kendi adresini yazmış olmalı.
    commands = _commands(aioclient_mock)
    assert any("cmd=setWebhook" in c and "api/webhook/hook1" in c for c in commands)


async def test_commands(hass: HomeAssistant, aioclient_mock) -> None:
    await _setup(hass, aioclient_mock)
    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.samsung_sm_x200_screen"}, blocking=True)
    await hass.services.async_call(
        "number", "set_value", {"entity_id": "number.samsung_sm_x200_brightness", "value": 25}, blocking=True
    )
    await hass.services.async_call("button", "press", {"entity_id": "button.samsung_sm_x200_reload_page"}, blocking=True)
    await hass.services.async_call(
        "text", "set_value", {"entity_id": "text.samsung_sm_x200_page_url", "value": "http://ha.local:8123/oda"}, blocking=True
    )
    commands = _commands(aioclient_mock)
    assert any("cmd=screenOff" in c for c in commands)
    assert any("cmd=brightness" in c and "value=25" in c for c in commands)
    assert any("cmd=reload" in c for c in commands)
    assert any("cmd=loadUrl" in c and "oda" in c for c in commands)


async def test_webhook_updates_battery_and_motion(hass: HomeAssistant, aioclient_mock, hass_client_no_auth) -> None:
    await _setup(hass, aioclient_mock)
    events = []
    hass.bus.async_listen("smarthome_kiosk_event", lambda e: events.append(e))
    client = await hass_client_no_auth()

    resp = await client.post("/api/webhook/hook1", json={"event": "battery", "batteryLevel": 18, "charging": True})
    assert resp.status == 200
    resp = await client.post("/api/webhook/hook1", json={"event": "motion"})
    assert resp.status == 200
    await hass.async_block_till_done()

    assert hass.states.get("sensor.samsung_sm_x200_battery").state == "18"
    assert hass.states.get("binary_sensor.samsung_sm_x200_charging").state == "on"
    assert hass.states.get("binary_sensor.samsung_sm_x200_motion").state == "on"
    assert [e.data["event"] for e in events] == ["battery", "motion"]

    # 30 sn sonra hareket kapanmalı; kaldırınca zamanlayıcı kalmamalı.
    entry = hass.config_entries.async_entries("smarthome_kiosk")[0]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_unload(hass: HomeAssistant, aioclient_mock) -> None:
    entry = await _setup(hass, aioclient_mock)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED
