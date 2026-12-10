# Fire TV REST Remote

Home Assistant custom integration that controls an Amazon Fire TV through the
remote-app REST API (HTTPS on port 8080) — no ADB or developer mode needed.

## Install (HACS)

1. Make this repository public (HACS cannot fetch private repos).
2. In HACS → Integrations → three-dot menu → **Custom repositories**, add
   `https://github.com/mohnen/ha-firetv-rest-remote` with category
   **Integration**.
3. Install **Fire TV REST Remote** and restart Home Assistant.
4. Settings → Devices & services → **Add integration** → "Fire TV REST Remote".

## Pairing

The first time you add the integration, the TV shows a 4-digit PIN. Enter it in
the config flow; the exchanged client token is stored in the config entry.

## Usage

The integration provides a `remote` entity.

```yaml
# Example: send keys
- action: remote.send_command
  target:
    entity_id: remote.fire_tv_remote
  data:
    command:
      - dpad_up
      - select

# Example: type text into the focused field / launch an app
- action: remote.send_command
  target:
    entity_id: remote.fire_tv_remote
  data:
    command:
      - "text:search terms"
      - "app:com.netflix.ninja"
```

Key commands: `dpad_up`, `dpad_down`, `dpad_left`, `dpad_right`, `select`,
`back`, `home`, `menu`, `sleep`, `power`.
Media commands: `media:play` (play/pause toggle), `media:scan_forward`,
`media:scan_backward`.
Prefixes: `text:<string>`, `app:<packageName>`.

`remote.turn_on` wakes the device via its DIAL service; `remote.turn_off`
sends `sleep`.

## Development

```bash
uv sync           # installs homeassistant + ruff dev deps
uv run ruff check custom_components
```

### Deploying to Home Assistant (private repo)

`deploy.ps1` pushes `custom_components/firetv_rest_remote` to HA over SMB via
the `192.168.178.132` jump host:

```powershell
$env:JUMP_USER="Markus"; $env:JUMP_PASS="…"
$env:HA_SMB_USER="homeassistant"; $env:HA_SMB_PASS="…"
.\deploy.ps1            # copy only
.\deploy.ps1 -Restart   # copy + restart HA (needs $env:HA_TOKEN)
```

Then restart Home Assistant (Settings → System → Restart) — Python changes
are not picked up by reloading the config entry.

