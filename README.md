# <img src="custom_components/firetv_rest_remote/brand/icon.png" width="64" align="right"> Fire TV REST Remote

Home Assistant custom integration that controls an Amazon Fire TV over the
network — fast key injection, no IR.

Built for [Melodious](https://github.com/schlambos/harmony-hub-control):
Melodious controls Android TVs via Google's Android TV Remote protocol, which
Fire OS doesn't ship — and its Bluetooth-keyboard fallback is noticeably
laggy on a Fire TV. This integration gives Home Assistant a ~15 ms remote
instead; Melodious' HA-device sync maps the button entities onto Harmony hub
keys and activities.

## Architecture

Fire TVs (e.g. the Omni series, Fire OS 9) ship **no usable remote
control API**: neither Google's Android TV Remote protocol (`:6466`) nor
Amazon's own remote-app service (`:8080`; the `com.amazon.storm.lightning` /
whisperplay server isn't even on the system image). Plain ADB works but costs
**~1 s per keypress** (every `input keyevent` spawns a Java process on a weak
CPU).

More precisely: the REST API Amazon's *Fire TV remote app* uses (`:8009` DIAL
+ PIN-paired `:8080` HTTPS) is served by the `com.amazon.dialservice` and
`com.amazon.whisperplay` packages. On TV-based Fire OS devices those binaries
are stripped from the system image entirely — `pm` answers
`NameNotFoundException` — and on sticks they are a standard casualty of
debloat scripts (`pm disable`). Either way nothing ever binds `:8009`/`:8080`,
so there is no REST endpoint to talk to, and no amount of rebooting changes
that.

So this project runs a tiny daemon **on the stick itself**: a 3 KB dex jar
(`device/inject.jar`, source `device/InjectServer.java`) executed once via adb
as the shell user. It listens on TCP `:16999` and injects keys directly through
`InputManager.injectInputEvent` — **~10–30 ms per press**.

Technique borrowed from [scrcpy](https://github.com/Genymobile/scrcpy): a
shell-uid `app_process` disables hidden-API enforcement via
`VMRuntime.setHiddenApiExemptions("L")` and calls the hidden inject API by
reflection. Unlike scrcpy, this uses a line-based TCP protocol, so no
`adb forward` is needed at runtime.

```
remote press → Harmony hub → HA (this integration) → TCP :16999 → inject daemon → UI
```

## Device setup

The integration ships `inject.jar` inside the package and can install + start
it itself over adb (`adb-shell`). One-time manual steps on the stick:

1. **Enable Developer Options** — on Fire OS 7+ they are hidden:
   `Settings → My Fire TV → About`, highlight the device name and press
   **Select** ~7 times until "You are already a developer" appears.
2. **Enable ADB debugging** — `Settings → My Fire TV → Developer Options →
   ADB debugging` → **On** (Fire OS also exposes it as "ADB over network";
   both lead to `:5555`). It survives reboots.
3. **Authorize Home Assistant once** — the first time the integration connects,
   the TV shows an "Allow USB debugging?" prompt with a fingerprint — check
   *Always allow from this computer* and confirm with the TV's remote (or the
   Amazon Fire TV remote app). Until then the integration logs a warning and
   can't start the daemon.

After that the watchdog is automatic: whenever `:16999` is dead (stick
reboot, crash) the next command (or the setup probe) pushes the jar and
relaunches it — self-healing in seconds. Nothing on an unrooted Fire TV can
truly autostart a shell-uid process, which is why this lives here and not on
the stick.

`device/install-daemon.ps1` remains as a manual path via the `.132` jump host
(whose adb is already authorized).

## Install (HACS)

1. Make this repository public (HACS cannot fetch private repos).
2. In HACS → Integrations → three-dot menu → **Custom repositories**, add
   `https://github.com/mohnen/ha-firetv-rest-remote` with category
   **Integration**.
3. Install **Fire TV REST Remote** and restart Home Assistant.
4. Settings → Devices & services → **Add integration** → "Fire TV REST Remote",
   enter the Fire TV's IP.

## Usage

The integration provides a **`button` entity per key** (`button.fire_tv_d_pad_up`,
`button.fire_tv_back`, …) — press them directly from dashboards, scripts, or
bridge them to Harmony via Melodious' HA-device sync — plus a `remote` entity:

```yaml
- action: remote.send_command
  target:
    entity_id: remote.fire_tv_remote
  data:
    command:
      - dpad_up
      - select
```

Key commands: `dpad_up/down/left/right`, `select`, `back`, `home`, `menu`,
`settings`, `power`, `sleep`, `volume_up/down`, `mute`, `play_pause`, `stop`,
`next`, `previous`, `rewind`, `fast_forward`, `channel_up/down`, `search`,
`pairing` (Fire OS remote-pairing screen), `input` (input menu),
`hdmi_1`–`hdmi_4` (Android keycodes in `api.py`).

`remote.turn_on` sends `power`, `remote.turn_off` sends `sleep`.

## Tested on

- **Amazon Fire TV Omni series** (Fire OS 9) — full key set including
  `hdmi_1`–`hdmi_3`. Note that Fire OS remaps several keycodes versus AOSP:
  HDMI inputs are **243–245** (not `TV_INPUT_HDMI_*` = 242+) and keycode
  **165** (`KEYCODE_INFO` upstream) opens the *remote pairing* screen — hence
  `pairing` instead of `info`. On other models verify with
  `adb shell input keyevent`.

## Development

```bash
uv sync
uv run ruff check custom_components
```

### Deploying to Home Assistant (private repo)

`deploy.ps1` pushes `custom_components/firetv_rest_remote` to HA over SMB via
the `192.168.178.132` jump host — see its header for the env vars it takes.
Restart HA after deploying; Python changes need a full restart.

### Rebuilding the daemon jar

Needs a JDK + `r8` (`com.android.tools:r8`):

```powershell
javac InjectServer.java
java -cp r8.jar com.android.tools.r8.D8 --min-api 28 --output inject.jar `
    InjectServer.class 'InjectServer$Handler.class'
```

---

Created with [Devin](https://devin.ai)
