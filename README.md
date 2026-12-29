# Life Receit for Home Assistant

Custom integration to print text on a [Life Receit](firmware/README.md) printer (ESP32-C3 + 58 mm ESC/POS thermal printer). Text is wrapped to the paper width (32 columns by default) before it is sent.

## Repository layout

- `custom_components/life_receit/`: the Home Assistant integration (installed through HACS).
- `firmware/`: ESP32-C3 PlatformIO firmware for the printer, with wiring and build instructions in [firmware/README.md](firmware/README.md).

## Install with HACS

1. HACS, then the menu (three dots), then **Custom repositories**.
2. Add this repository's GitHub URL, category **Integration**.
3. Download **Life Receit**, then restart Home Assistant.
4. **Settings, Devices & services, Add integration, Life Receit.** Enter the printer host (`receipt.local` or its IP) and the API key from the printer's `/admin` page.

Requires Home Assistant 2024.12 or newer. The printer must be reachable over HTTP (port 80) from Home Assistant.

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

## Options

**Configure** on the integration sets the paper width in characters (16 to 64, default 32).

## Notes

- Long text is split into several prints (the firmware accepts 2000 characters per request).
- French accents are printed through code page 850; other special characters print as `?`.
- If the printer is offline the action fails with an error in the log. Use an automation with a retry or `continue_on_error` if you need that behaviour.
- Tests for the wrapping helpers: `python -m pytest tests`.
