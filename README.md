# Fire TV REST Remote

Home Assistant custom integration that controls an Amazon Fire TV over the
network — fast key injection, no IR.

## Architecture

Fire TVs (at least the Stick Lite, `anna`, Fire OS 9) ship **no usable remote
control API**: neither Google's Android TV Remote protocol (`:6466`) nor
Amazon's own remote-app service (`:8080`; the `com.amazon.storm.lightning` /
whisperplay server isn't even on the system image). Plain ADB works but costs
**~1 s per keypress** (every `input keyevent` spawns a Java process on a weak
CPU).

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

## Device setup (once per boot)

With adb access to the stick (`.132` in this network is already authorized):

```powershell
.\device\install-daemon.ps1 -FireTvHost 192.168.178.17
```

pushes `inject.jar` and starts the daemon. The daemon dies when the stick
reboots — re-run the script (autostart on-device is a TODO; Fire OS has no
init.d and the jar needs shell uid).

## Install (HACS)

1. Make this repository public (HACS cannot fetch private repos).
2. In HACS → Integrations → three-dot menu → **Custom repositories**, add
   `https://github.com/mohnen/ha-firetv-rest-remote` with category
   **Integration**.
3. Install **Fire TV REST Remote** and restart Home Assistant.
4. Settings → Devices & services → **Add integration** → "Fire TV REST Remote",
   enter the Fire TV's IP.

## Usage

The integration provides a `remote` entity:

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
`info` (Android keycodes in `api.py`).

`remote.turn_on` sends `power`, `remote.turn_off` sends `sleep`.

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
