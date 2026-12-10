"""adb watchdog: pushes and (re)launches the inject daemon over adb-shell.

The daemon (device/inject.jar) needs shell uid, so nothing on the stick can
autostart it — instead this component watches the TCP port and relaunches the
jar over adb whenever the port is dead (e.g. after a stick reboot). adb over
network (:5555) survives reboots on Fire OS, so the TV only shows its
'Allow USB debugging' prompt once, for the HA host's key.
"""

from __future__ import annotations

import asyncio
import base64
import logging
import time
from pathlib import Path

from adb_shell.adb_device_async import AdbDeviceTcpAsync
from adb_shell.auth.sign_pythonrsa import PythonRSASigner
from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

ADB_PORT = 5555
JAR_NAME = "inject.jar"
REMOTE_JAR = "/data/local/tmp/" + JAR_NAME
REMOTE_LOG = "/data/local/tmp/inject.log"
LAUNCH_CMD = (
    "nohup sh -c 'CLASSPATH=/data/local/tmp/inject.jar "
    "app_process /data/local/tmp InjectServer {port}' "
    f"> {REMOTE_LOG} 2>&1 &"
)

RELAUNCH_MIN_INTERVAL = 60  # seconds between daemon relaunch attempts


class AdbDaemon:
    """Keeps the inject daemon alive on the Fire TV."""

    def __init__(self, hass: HomeAssistant, host: str, port: int) -> None:
        """Initialise the watchdog."""
        self._hass = hass
        self._host = host
        self._port = port
        self._device = AdbDeviceTcpAsync(
            host, ADB_PORT, default_transport_timeout_s=9.0
        )
        self._signer: PythonRSASigner | None = None
        self._lock = asyncio.Lock()
        self._last_attempt = 0.0

    async def _ensure_signer(self) -> None:
        """Generate or load this HA host's adb key pair."""
        if self._signer is not None:
            return

        def _load_keys() -> tuple[str, str]:
            base = self._hass.config.path(
                ".storage", "firetv_rest_remote_adbkey"
            )
            if not Path(base).exists():
                from adb_shell.auth.keygen import keygen

                Path(base).parent.mkdir(parents=True, exist_ok=True)
                keygen(base)
            return Path(base).read_text(), Path(base + ".pub").read_text()

        priv, pub = await self._hass.async_add_executor_job(_load_keys)
        self._signer = PythonRSASigner(pub, priv)

    async def async_ensure_daemon(self) -> bool:
        """Push + start the daemon over adb. Rate-limited."""
        if time.monotonic() - self._last_attempt < RELAUNCH_MIN_INTERVAL:
            return False
        self._last_attempt = time.monotonic()
        async with self._lock:
            try:
                await self._ensure_signer()
                if not await self._device.connect(
                    rsa_keys=[self._signer], auth_timeout_s=20.0
                ):
                    _LOGGER.warning(
                        "ADB on %s needs the 'Allow USB debugging' prompt "
                        "accepted on the TV once",
                        self._host,
                    )
                    return False
                jar = Path(__file__).parent / JAR_NAME
                b64 = base64.b64encode(jar.read_bytes()).decode()
                await self._device.shell(
                    f"echo {b64} | base64 -d > {REMOTE_JAR}"
                )
                await self._device.shell(LAUNCH_CMD.format(port=self._port))
                _LOGGER.info("inject daemon (re)launched on %s", self._host)
                return True
            except Exception as err:
                _LOGGER.warning(
                    "ADB daemon relaunch on %s failed: %s", self._host, err
                )
                return False
            finally:
                await self._device.close()
