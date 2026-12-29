# Life Receit for Home Assistant

Custom integration to print text on a [Life Receit](firmware/README.md) printer (ESP32-C3 + 58 mm ESC/POS thermal printer). Text is wrapped to the paper width (32 columns by default) before it is sent.

## Repository layout

- `custom_components/life_receit/`: the Home Assistant integration (installed through HACS).
- `blueprints/automation/life_receit/`: automation blueprints (imported from the README buttons).
- `firmware/`: ESP32-C3 PlatformIO firmware for the printer, with wiring and build instructions in [firmware/README.md](firmware/README.md).

<!-- ha-marketplace:exclude-start -->
## Install with the Marketplace or HACS

Home Assistant 2026.11 and newer ship HACS as the built-in [Marketplace](https://hacs.xyz/docs/marketplace/) ([docs](https://next.home-assistant.io/integrations/marketplace/)). It uses the same repositories and `hacs.json`.

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=marcboivin&repository=thermal-life-reciept&category=integration)

Click the button above (your instance must be set on [my.home-assistant.io](https://my.home-assistant.io)), or do it manually.

**Home Assistant 2026.11 or newer (Marketplace replaces HACS):**

1. **Settings, Marketplace**, then **Add from link** (connect GitHub if asked).
2. Enter `marcboivin/thermal-life-reciept`, type **Integration**, then **Add**.
3. Open **Life Receit**, select **Install**.

Do not add this repository under **Settings, Apps**. That is only for add-on (app) repositories.

**Home Assistant 2026.10 or older (HACS):**

1. HACS, then the menu (three dots), then **Custom repositories**.
2. Add this repository's GitHub URL, category **Integration**.
3. Download **Life Receit**, then restart Home Assistant.

**Then, on both:** **Settings, Devices & services, Add integration, Life Receit.** Enter the printer host (`receipt.local` or its IP) and the API key from the printer's `/admin` page.

Requires Home Assistant 2024.12 or newer. The printer must be reachable over HTTP (port 80) from Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Usage

### Action `life_receit.print`

```yaml
action: life_receit.print
data:
  title: "TODO"            # optional
  message: |
    Buy milk
    Call the plumber
  columns: 32              # optional, overrides the paper width
```

### Notify entity

Each printer also creates a `notify` entity, so it works with `notify.send_message` and anything that sends notifications:

```yaml
action: notify.send_message
target:
  entity_id: notify.life_receit
data:
  title: "Door"
  message: "Front door left open at {{ now().strftime('%H:%M') }}"
```

### Automation example

```yaml
automation:
  - alias: Print the morning summary
    triggers:
      - trigger: time
        at: "07:30:00"
    actions:
      - action: life_receit.print
        data:
          title: "Good morning"
          message: "{{ states('weather.home') }}, {{ state_attr('weather.home', 'temperature') }} degrees"
```

## Blueprints

HACS does not install blueprints, so import them with the buttons below (or **Settings, Automations & scenes, Blueprints, Import blueprint** with the URL). Each one asks you to pick the Life Receit notify entity.

| Blueprint | What it does | Import |
|---|---|---|
| Print on entity state change | Prints when an entity changes state, optionally only to a given state (door open, motion on...) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fmarcboivin%2Fthermal-life-reciept%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Flife_receit%2Fentity_state_change.yaml) |
| Print when a value crosses a threshold | Prints once when a numeric sensor goes above or below a value | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fmarcboivin%2Fthermal-life-reciept%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Flife_receit%2Fnumeric_threshold.yaml) |
| Scheduled print | Prints a templated message at a set time on chosen days | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fmarcboivin%2Fthermal-life-reciept%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Flife_receit%2Fscheduled_print.yaml) |

Titles and messages are templates; the state-change and threshold blueprints can use the `trigger` variable (for example `{{ trigger.to_state.name }}`).

## Options

**Configure** on the integration sets the paper width in characters (16 to 64, default 32).

## Notes

- Long text is split into several prints (the firmware accepts 2000 characters per request).
- French accents are printed through code page 850; other special characters print as `?`.
- If the printer is offline the action fails with an error in the log. Use an automation with a retry or `continue_on_error` if you need that behaviour.
- Tests for the wrapping helpers: `python -m pytest tests`.
