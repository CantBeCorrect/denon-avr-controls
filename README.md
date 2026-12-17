# Denon AVR Controls

[![HACS custom repository](https://img.shields.io/badge/HACS-Custom-41BDF5)](https://www.hacs.xyz/docs/faq/custom_repositories/)
[![Release](https://img.shields.io/github/v/release/CantBeCorrect/denon-avr-controls)](https://github.com/CantBeCorrect/denon-avr-controls/releases)
[![MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Adjust the subwoofer for late-night TV, bring dialogue forward, and use your phone as a Denon remote. This local Home Assistant integration pairs with the built-in [Denon AVR Network Receivers](https://www.home-assistant.io/integrations/denonavr/) integration. It adds native entities, four editable profiles and a dashboard card. Your existing media player stays in place.

**X3800H is the reference model.** Tested in Home Assistant with simulated receiver traffic. Hardware coverage varies by receiver, firmware, sound mode, input format and speaker layout. Check each adjustment on your receiver before enabling a schedule.

<p align="center">
  <img src="docs/sound.png" width="32%" alt="Mobile Sound tab with playback, volume, mute and subwoofer controls">
  <img src="docs/remote.png" width="32%" alt="Mobile remote with a directional pad and separate bass and master volume rockers">
  <img src="docs/schedule.png" width="32%" alt="Independent day and night profile choices with weekday and weekend times">
</p>

[Full desktop view](docs/controls.png) · [Compact card](docs/summary.png) · [Subwoofer mode](docs/summary-sub.png) · [Dashboard examples](examples) · [Controls and troubleshooting](docs/controls.md)

## Before you install

- Home Assistant Core 2026.6 or later. The test matrix covers 2026.6.0 and 2026.12.2.
- Add the receiver in **Settings → Devices & services → Denon AVR Network Receivers**. Verify that the main-zone media player works.
- For live feedback, choose **Configure → Use Telnet** on that integration. The companion shares the existing connection. Some models allow only one Telnet client. Keep the receiver on your trusted LAN.
- HACS is optional. The card comes with the integration and uses no other custom cards.

## Install

[![Open the HACS repository dialog](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=CantBeCorrect&repository=denon-avr-controls&category=integration)

### HACS custom repository

1. In HACS, open **⋮ → Custom repositories**.
2. Enter `https://github.com/CantBeCorrect/denon-avr-controls` and choose **Integration**.
3. Add it, search for **Denon AVR Controls** and select **Download**.
4. Restart Home Assistant.

### Manual installation

Open the [latest release](https://github.com/CantBeCorrect/denon-avr-controls/releases/latest) and download **Source code (zip)**. Unzip it and copy the entire `custom_components/denon_controls` folder into your Home Assistant `/config/custom_components/` directory. Confirm that `/config/custom_components/denon_controls/manifest.json` exists and restart Home Assistant.

### Pair a receiver

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=denon_controls)

In **Settings → Devices & services → Add integration**, choose **Denon AVR Controls**. Select the main zone you use for TV. Repeat for other receivers if needed. No IP address or second login is required.

If you used a YAML bass automation previously, disable it before enabling **Automatic profiles**. Copy your times and preferred offsets, then update any references to the old helpers or buttons. Removing the old package is optional.

## Add the dashboard

Refresh the browser after pairing. Replace `media_player.denon_avr` with your main-zone entity in every snippet. Choose the file for the editor you have open.

### Add to an existing dashboard

1. **Create the destination first.** In Edit dashboard, add a new view. Open its pencil menu and select **⋮ → Edit in YAML**. Paste [denon-view.yaml](examples/denon-view.yaml) as the entire new view and save. This creates a hidden subview with path `denon`.
2. **Add the summary to your home view.** In the section where it belongs, select **Add card → By card → Manual**. Paste [main-cards.yaml](examples/main-cards.yaml) as one card. The vertical stack contains a summary and an orange **Audio & remote** shortcut.
3. Save, leave edit mode and tap the shortcut. Both views must be on the same dashboard. If `denon` is taken, change the destination's `path` and the shortcut's `navigation_path` together.

### Other editor formats

| If you want to… | Paste this file | Editor |
| --- | --- | --- |
| Add a complete summary **view** with the shortcut | [main-view.yaml](examples/main-view.yaml) | A new view → Edit in YAML |
| Add the full remote directly as one card | [denon-card.yaml](examples/denon-card.yaml) | Add card → Manual |
| Create a complete dashboard with both views | [dashboard.yaml](examples/dashboard.yaml) | New empty dashboard → Raw configuration editor |

A view file replaces the whole view. To keep your existing layout, use the Manual card route above. If you see **No type provided**, check that you pasted a single object for that editor. A list beginning with `- type:` only belongs inside a `cards:` list. On older frontends without the shortcut card, use the [standard button fallback](docs/controls.md#navigation-fallback).

The full card puts the remote beside the settings on wide screens. On a phone, use **Sound** for input, volume, mute and bass, or choose **Remote** for the directional pad and Quick Select. Tap any collapsed sound or speaker group to open its settings.

The compact card shows input, master volume, subwoofer trim and the scheduled profile. The compact card groups the level controls on the left and keeps mute separate on the right. Power stays on the full remote. Tap **VOL** to switch the −/+ buttons to **SUB**, then tap **SUB** to switch back. The highlighted reading shows which level you are adjusting. Master volume uses Denon’s absolute scale (for example, 47.5). Subwoofer trim stays in dB. Existing `layout: summary` cards get these controls automatically. Screenshots use example data.

## Try a night profile

1. With the AVR on, open **Sound**. Note the subwoofer trim and try **−3 dB**. Verify it under **Option → Channel Level Adjust** for the selected input. These values are absolute channel adjustments. Setting 0 dB clears that adjustment.
2. Under **Profiles**, open **Night**. Its default changes only the first subwoofer. Leave other fields at **Keep** to preserve their current values. Select **Apply Night** to try it immediately.
3. Set up **Normal** with the values you want during the day. If you choose **Light** for Dynamic Volume in Night, set it to **Off** in Normal to switch it back. Keep carries the existing value forward.
4. Under **Schedule**, review the times, then enable **Automatic profiles**. Enabling it with the receiver on applies the current profile.

| Default | Monday–Friday | Saturday–Sunday |
| --- | --- | --- |
| Normal · subwoofer 0 dB | 09:00–22:00 | 09:30–22:30 |
| Night · subwoofer −6 dB | Other hours | Other hours |

Automatic profiles start **off**. Schedule and profile edits persist across restarts. Manual adjustments survive Home Assistant restarts and standby lasting less than 60 seconds. If a day/night transition occurred in the meantime, the current profile takes precedence. Input changes, longer standby, enabling the schedule and editing its times or assignments also apply the due profile. The schedule never powers on the receiver and does not change master volume. Quick Select can recall a stored volume and source, so the remote asks for confirmation.

## Feedback and limits

Open **Schedule → Schedule activity** to see the profile due now, the last application, the next change and any outstanding settings. **Verified** means the receiver reported the requested values. **Sent** means delivery was attempted successfully over HTTP without confirmation. **Manual override** indicates a detected manual change. See [scheduling and recovery](docs/controls.md#scheduling) for retry behavior and hardware checks.

**Live** means the shared Telnet connection is available. An asterisk marks a requested change awaiting receiver feedback. A dash means there is no value to show. In **Send only** mode commands use the Denon HTTP endpoint and may remain unconfirmed. Verify important changes on the AVR. The schedule label indicates the profile due now, even if you have made a manual adjustment.

The integration does not record audio or measure room loudness. It does not open a second Telnet connection, require a cloud account or send analytics. It relies on the built-in integration's receiver object, which can change across Home Assistant releases.

## Updates, removal and support

Use HACS to update, restart Home Assistant and refresh the browser. Version 0.2.0 keeps your configuration and creates a scheduling checkpoint on first startup. It leaves existing receiver settings alone until the next trigger. Use **Apply now** for an immediate switch. For manual updates replace the component directory. To remove it, turn off scheduling, set your preferred receiver values, remove the dashboard cards and the **Denon AVR Controls** entry, uninstall the files and restart. Changes already sent to the receiver stay in effect.

[Open an issue](https://github.com/CantBeCorrect/denon-avr-controls/issues) with your model, firmware, Home Assistant version, sound mode, input format, feedback mode and steps to reproduce. Redact network addresses, serial numbers, tokens and personal names.

MIT licensed. Independent community project. Denon and Audyssey are trademarks of their respective owners.
