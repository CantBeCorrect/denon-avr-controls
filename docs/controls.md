# Controls and troubleshooting

## Where to find each control

| Section | Controls |
| --- | --- |
| Remote | Power, Quick Select 1–4, Info, Option, Setup, directional pad, OK, Back, Levels, Exit, mute, display cycle, bass, center and master volume |
| Sound | Source and sound mode from the main player, subwoofer steps and presets, center level, dialogue enhancer, dynamic compression, Dynamic Volume, Dynamic EQ, reference offset, LFC, containment, Cinema EQ, center spread and loudness management |
| Speakers | Channel trims from −12 to +12 dB in half-decibel steps for fronts, center, wides, surrounds, surround backs, heights, overheads and up to four subwoofers |
| Profiles | Normal, Movie, Night and Quiet night. Edit subwoofer 1, center, both side surrounds, dialogue enhancer, Dynamic Volume, compression, Dynamic EQ, LFC, containment and display |
| Schedule | Enable, apply now, day and night profile choices and four independent local times |
| System | HDMI monitor and audio destination, speaker preset, dimmer, Eco, sleep timer, lip sync steps and status refresh |

The receiver decides which commands are effective. Controls for unsupported settings or uninstalled speakers may be visible with no value. Enable LFC before changing containment. Dynamic Volume is Audyssey processing. Dynamic compression depends on the audio format. Direct and Pure Direct can bypass processing. The receiver can also restrict processing when Dirac is active.

The **Auto** button in Sound applies the due profile once, even when automatic scheduling is off. The sleep timer accepts 1–119 minutes and 0 cancels it. The remote recalls existing Quick Select memories without writing them. Changing speaker presets, Quick Select or HDMI routing can interrupt playback. For a projector or TV, verify which monitor connector is in use first.

## Scheduling

The schedule runs in Home Assistant local time, with minute precision. Daytime starts at the configured start and ends just before the end time. The weekday or weekend table is selected by the current local date. An earlier end than start wraps around midnight. Identical times mean nighttime all day.

When enabled, the active profile runs after Home Assistant setup, main-zone power-on, a source change, a day/night boundary, or a schedule edit. Receiver transitions have a four-second settling interval. Standby and unavailable receivers are skipped. The controller stops a pending multi-channel profile when the source changes. The schedule applies to all main-zone inputs, including music.

Editing profile fields saves them for the next application. **Keep** skips the field. There is no snapshot or automatic undo. Profile trims use whole dB. Use Speakers for half-dB manual adjustments. The surround profile setting affects SL and SR. Extra subwoofers have independent manual controls.

## Automations

All controls are regular Home Assistant entities. Find their actual IDs under the companion device. The card discovers them through the `denon_player` and `denon_control` attributes. This example applies a profile once.

```yaml
action: button.press
target:
  entity_id: button.living_room_controls_apply_night
```

Use `number.set_value` for trims, `select.select_option` for modes and profile fields, `time.set_value` for times and `switch.turn_on` or `switch.turn_off` for the schedule. The media player handles source, sound mode, power, master volume and mute.

## Navigation fallback

Replace only the shortcut in the main view if your frontend lacks the shortcut card.

```yaml
type: button
name: Audio & remote
icon: mdi:chevron-right
tap_action:
  action: navigate
  navigation_path: denon
```

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| No receiver in setup | Add the stock Denon AVR Network Receivers integration first. Check that the main zone is enabled. An already paired receiver is omitted. |
| Card element missing | Restart Home Assistant, then hard-refresh the browser. The module URL is `/denon_controls/denon-controls.js`. If automatic loading is unavailable, add this URL once as a JavaScript module in Dashboard resources. |
| Wrong receiver or empty card | Match the card entity to the paired main zone. After renaming the original media player, reload the companion and update the card entity. After deleting and recreating the stock entry, pair it again. |
| Missing feedback | Enable Use Telnet on the stock integration. Close competing clients and press System → Refresh receiver. Some values are reported only after changing a compatible source. |
| A setting stays starred | A successful transport request does not guarantee a supported command. Check the AVR menu, selected format and input. Unconfirmed values clear on source or power changes. |
| An adjustment comes back | Check for another enabled automation or an input change. Disable Automatic profiles for a longer manual override. |
| Buttons are disabled | Check that the main-zone player is on and the stock integration is loaded. A powered-off receiver may require Network Control set to Always On for remote power-on. |

To test the backend locally, use Python 3.14 and the versions in [the test instructions](../tests/README.md).
