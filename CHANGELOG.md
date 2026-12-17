# Changelog

## 0.2.4

- Start controls and scheduling as soon as the linked Denon integration is ready. Home Assistant startup completion performs a final check without reapplying a handled profile.
- Fit more of the full card on screen with a shorter desktop header, icon navigation and paired settings.
- Add master volume and mute to Sound on phones. Expand individual sound and speaker groups on narrow screens.
- Show levels on the remote rockers and highlight the matching subwoofer preset.
- Move the profile action above the editor and show schedule times before the activity log.

## 0.2.3

- Remove power from the compact card. Group VOL/SUB with the wider −/+ controls and give mute its own button on the right. The full remote retains power.

## 0.2.2

- Switch the compact card’s −/+ buttons between master volume and subwoofer trim while keeping power and mute available.
- Show Denon’s absolute master volume in both card layouts and keep subwoofer levels in dB.

## 0.2.1

- Add power, mute and master volume controls to the compact card. Existing summary cards pick up the controls without YAML changes.

## 0.2.0

- Recover missed day/night transitions across restarts, standby and delayed receiver availability.
- Preserve manual settings across restarts and standby under 60 seconds unless a qualifying trigger occurs.
- Verify profile commands using Live feedback, retry outstanding settings and distinguish HTTP delivery from confirmation.
- Show schedule activity, receiver feedback, upcoming changes and recovery details in the card and Schedule status sensor.
- Keep existing entities, dashboard configuration and profile settings. No manual migration is required.

## 0.1.0

- Pair with a main zone from the official Denon AVR integration.
- Add channel trims, dialogue and Audyssey controls, system settings and remote buttons.
- Edit four listening profiles and an optional weekday/weekend schedule.
- Load a bundled summary card and responsive control panel with a handheld remote layout.
- Distinguish shared Telnet updates from unconfirmed HTTP commands.
