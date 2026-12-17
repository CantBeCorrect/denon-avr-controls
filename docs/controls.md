# Controls and troubleshooting

## Where to find each control

| Section | Controls |
| --- | --- |
| Compact card | VOL/SUB selector and −/+ buttons on the left, mute on the right. Controls are disabled in standby |
| Remote | Power, Quick Select 1–4, Info, Option, Setup, directional pad, OK, Back, Levels, Exit, mute, display cycle, bass, center and master volume |
| Sound | On phones, master volume and mute. Source and sound mode from the main player, subwoofer steps and presets, center level, dialogue enhancer, dynamic compression, Dynamic Volume, Dynamic EQ, reference offset, LFC, containment, Cinema EQ, center spread and loudness management |
| Speakers | Channel trims from −12 to +12 dB in half-decibel steps for fronts, center, wides, surrounds, surround backs, heights, overheads and up to four subwoofers |
| Profiles | Normal, Movie, Night and Quiet night. Edit subwoofer 1, center, both side surrounds, dialogue enhancer, Dynamic Volume, compression, Dynamic EQ, LFC, containment and display |
| Schedule | Enable, apply now, day and night profile choices and four independent local times |
| System | HDMI monitor and audio destination, speaker preset, dimmer, Eco, sleep timer, lip sync steps and status refresh |

On narrow screens, tap a sound or speaker group to expand it. Open groups stay open as the receiver reports changes. The Sound tab highlights the matching subwoofer preset, and the remote displays the current bass trim and volume between the rocker buttons. Under **Profiles**, select a profile to edit it or use **Apply** above the settings to send it immediately.

The compact card starts in **VOL** mode. Tap the leftmost button to switch between master volume and first-subwoofer trim. The button and highlighted value show what −/+ will adjust. Switching modes alone leaves the receiver settings untouched. Mute always affects the main zone.

Both card layouts show master volume on Denon’s absolute scale. For example, −32.5 dB appears as 47.5. Subwoofer trim stays in dB. The card does not change the receiver’s own display settings.

The receiver decides which commands are effective. Controls for unsupported settings or uninstalled speakers may be visible with no value. Enable LFC before changing containment. Dynamic Volume is Audyssey processing. Dynamic compression depends on the audio format. Direct and Pure Direct can bypass processing. The receiver can also restrict processing when Dirac is active.

The **Auto** button in Sound applies the due profile once, even when automatic scheduling is off. The sleep timer accepts 1–119 minutes and 0 cancels it. The remote recalls existing Quick Select memories without writing them. Changing speaker presets, Quick Select or HDMI routing can interrupt playback. For a projector or TV, verify which monitor connector is in use first.

## Scheduling

The schedule runs in Home Assistant local time, with minute precision. Daytime starts at the configured start and ends just before the end time. The weekday or weekend table is selected by the current local date. An earlier end than start wraps around midnight. Identical times mean nighttime all day.

The scheduler runs in Home Assistant even when the dashboard is closed. The companion starts watching the main zone during integration setup and uses the stock Denon connection as soon as it is ready. It can process a schedule transition while unrelated integrations are still loading. When Home Assistant finishes starting, the companion checks for missed changes without restarting the settling timer. It checks the period each minute and when the main zone, input, integration or schedule changes. The schedule never turns the receiver on.

| Event | Automatic profiles enabled |
| --- | --- |
| Day/night transition, including one missed during downtime | Apply the currently due profile once the receiver is ready |
| Receiver explicitly off for 60 seconds or longer | Apply the current profile on power-on |
| Less than 60 seconds off | Preserve manual changes unless a transition occurred or the input changed |
| Home Assistant restart or integration reload | Check for missed transitions and resume unfinished applications. Leave other settings alone |
| Unknown or unavailable player, Telnet interruption | Preserve settings. Connectivity loss alone never starts the standby timer |
| Change between known inputs | Apply the due profile on the new input, including music |
| Enable scheduling, change a time or change a day/night assignment | Apply the due profile |
| Disable scheduling | Cancel automatic work and retries |

Receiver and input changes have a four-second settling interval. Several simultaneous triggers produce one application. A new qualifying trigger supersedes old work. If the receiver was off through several changes, only the profile due **now** is applied.

Each receiver has a local checkpoint with the next transition, last known source and power state, explicit standby time, manual changes and pending work. A first installation or upgrade without a checkpoint establishes a baseline. A power cycle entirely invisible to Home Assistant cannot be timed. The scheduler leaves settings in place in that case unless it detects another trigger. Preserving an adjustment means leaving the AVR alone. Some receivers reset their own settings on standby.

Editing profile fields saves them for the next application. **Keep** skips the field. There is no snapshot or automatic undo. Profile trims use whole dB. Use Speakers for half-dB manual adjustments. The surround profile setting affects SL and SR. Extra subwoofers have independent manual controls.

### Feedback and recovery

Open **Schedule → Schedule activity** or the companion device's **Schedule status** sensor. The header's **Live** indicator means the shared Telnet connection is available. The **Scheduled profile** sensor always identifies the profile due by time, even while disabled.

| Schedule status | Meaning |
| --- | --- |
| Disabled / Waiting for receiver / Settling | Automation is off, the receiver is unavailable, or initialization is underway |
| Preserved | No new application was necessary and there is no confirmed result to show |
| Applying / Retrying | Commands or checks are underway, or another attempt is scheduled |
| Verified | All requested fields matched receiver feedback, or the profile contained only Keep fields |
| Sent | At least one command used HTTP and its effect could not be verified |
| Unverified | Some fields still lack matching feedback after the short retries |
| Manual override | A detected manual adjustment takes precedence until the next qualifying trigger |

The sensor attributes include the last evaluation, trigger, transition, applied profile and time, manual adjustment time, next transition, confirmed and outstanding fields, retry count, next retry and last error. Times on the card use Home Assistant's time zone. Verification describes the latest application. Some changes made directly on the AVR cannot be distinguished from delayed feedback, especially during verification or without Telnet.

With Live feedback the controller compares actual responses against requested settings, queries missing values and allows five seconds for replies. Outstanding fields retry after 5, 15 and 30 seconds. Unsupported or unconfirmed fields then wait for a reconnect or a new trigger. Transport failures continue to retry every minute. Send-only mode retries failed requests but cannot verify successful requests. Manual controls supersede conflicting retries. Enable debug logging for `custom_components.denon_controls` to see trigger decisions and retry delays.

### Physical receiver checklist

1. Choose two clearly different supported trim values, enable Automatic profiles and check the AVR menu against **Verified**.
2. Adjust a trim manually. Restart Home Assistant within the same period, then test 30 seconds of standby on the same input. Confirm the companion leaves the adjustment alone.
3. Leave the receiver off for at least 60 seconds. Power it on and check that the due profile returns after settling.
4. Set a transition a few minutes ahead. Make a manual adjustment after editing the schedule. Cross the transition during a short standby or Home Assistant restart. Confirm the newly due profile wins.
5. Switch inputs and check the profile on the new source. If possible, interrupt network access during a scheduled switch and check recovery after reconnecting.
6. Restore your original times and profile settings.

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
| An adjustment comes back | Check Schedule activity for the last trigger, pending retries or a change of input. Check other automations. Disable Automatic profiles for a longer manual override. |
| Buttons are disabled | Check that the main-zone player is on and the stock integration is loaded. A powered-off receiver may require Network Control set to Always On for remote power-on. |

To test the backend locally, use Python 3.14 and the versions in [the test instructions](../tests/README.md).
