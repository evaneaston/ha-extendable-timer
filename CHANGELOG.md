# Changelog

## [v1.1.0]

- **Triggers are back in the automation editor.** Home Assistant 2026.7 replaced the trigger picker with the purpose-specific *By target* / *By type* dialog, which lists only integration-provided triggers — device triggers stopped appearing anywhere in it. The four timer triggers (`Timer started` / `Timer extended` / `Timer canceled` / `Timer finished`) are now provided as first-class triggers, so they show up again when you pick your timer device under **Add trigger**. They also gained area and label targeting, and a single trigger can watch several timers at once.
- **Existing automations are unaffected.** The original device triggers still work and still fire; nothing needs migrating. They just no longer appear in the editor, which is a Home Assistant change rather than one here.
- **Trigger fields are now direct template variables.** Use `{{ trigger.extend_seconds }}` rather than `{{ trigger.event.data.extend_seconds }}`; `trigger.entity_id` identifies the timer that fired. The bus events themselves are unchanged.

## [v1.0.1]

- **Cache-busted card delivery.** The Lovelace resource URL now carries a `?v=<version>` query string sourced from `manifest.json`. Bumping the integration version on a card change forces every HA frontend to refetch the JS — no more "I updated but I'm still seeing the old card" after a HACS upgrade. An older versioned or unversioned resource entry is migrated in place rather than left as an orphan, so existing installs upgrade cleanly. Brings extendable-timer in line with the cache-busting already shipping in switch-group-card.

## [v1.0.0]

- **Brand icon.** Adds the HACS brand assets (`brand/icon.png`, `brand/icon@2x.png`) that the validation pipeline requires. No functional change.
- **Stable API.** Bumping to 1.0 to signal that the entity surface (remaining-time sensor, extend/cancel buttons, configured-extend `extend_seconds` attribute), the event surface (`extendable_timer_started` / `_extended` / `_canceled` / `_finished` with their payload fields), the device triggers, and the Lovelace card config schema are now under semver. Breaking changes will bump the major.

## [v0.1.2]

- **New state-change events and device triggers.** Three new triggers join the existing `Timer finished`:
  - `Timer started` — fires when an Extend press kicks the timer off from idle.
  - `Timer extended` — fires when Extend is pressed while the timer is already running.
  - `Timer canceled` — fires when Cancel is pressed before the timer reaches zero.

  Pressing Cancel while the timer is already idle stays a no-op (no event fired). Each event carries `instance_name`, `config_entry_id`, plus payload fields you can use in automation templates (`finishes_at`, `previous_finishes_at`, `extend_seconds`, `remaining_seconds`).

## [v0.1.1]

- **Card editor:** picking a different device in the visual editor no longer breaks the preview ("No card type configured." under a spinner). The editor was dropping the card's `type` when emitting config changes.
- **Issue tracker link:** the integration page's *Known issues* menu now opens this repo's issues, not a private monorepo (which 404'd for HACS installers).

## [v0.1.0]

Initial release.
