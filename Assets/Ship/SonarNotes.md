# Sonar screen and return pipeline

The v02 device uses its existing `Screen_Surface_Unity` mesh. `SonarScreen` supports a full 360-degree view and the original forward-looking acoustic sector, with range rings, outgoing range sweep, fading returns, live vessel heading, and instrument readouts. It has no demo targets or random contacts. Background grain is cosmetic only.

## Scene wiring

- `Sonar_Device` has `SonarSensor`, `SonarTargetSource`, and `SonarScreen`.
- `Sonar_Transducer` is a logical underwater origin attached to `Odysseyus v08`, at vessel-local `(-21, -4, 0)`; the bridge display is not used as the acoustic origin.
- Ship forward follows the existing helm convention: negative vessel X, stabilized against roll and pitch.
- The screen is part of `Assets/Ship/Prefabs/Sonar_Device.prefab`. Vessel, transducer, and ocean references are scene overrides; an unconfigured prefab reports OFFLINE.
- Default mode is 360 degrees. Range is 250 m, forward-mode sector is 120 degrees, ping interval is 3 s, echo persistence is 5 s. Switching mode clears previous/pending returns and recenters the view.

## Adding future contacts

Starting depth capability is 30 m below `OdysseyusOcean.SeaLevel` (mean sea level, not the moving transducer or individual waves). A target exactly at the cap is accepted; deeper returns are rejected in `SonarSensor` before any echo is scheduled, for both modes and all return providers. The independent 250 m slant-range check still applies. The readout shows `DEPTH 30M`.

Progression code should call `SonarSensor.SetMaximumDetectionDepth(metres)` to upgrade or change the cap. This clears pending and visible returns and starts a fresh ping, so an old return cannot bypass a newly lowered cap. `maximumDetectionDepth` is also exposed in the Inspector. `SonarPing.seaLevel` and `maximumDepth` let future providers optimize their own queries, but final enforcement remains in the sensor. There is no player control that bypasses the progression limit.

Run `Tools > Odysseyus > Verify Sonar Depth Limit` in Edit Mode. The temporary-fixture verification covers 29.9/30/30.1/60 m targets in both modes, a 60 m upgrade, restoring the 30 m cap, the independent distance limit, and clearing pending deep returns; it removes all test objects afterward.

Add `SonarTarget` to an actual underwater object. Optionally assign a `reflectionPoint` and adjust `reflectivity`. The included `SonarTargetSource` returns only enabled, reflective targets in water and excludes children of the vessel. The sensor then rejects out-of-range and out-of-sector returns, schedules their arrival, and stores echo snapshots. There are currently no targets in the saved scene.

For a future terrain/raycast/acoustic simulation, implement `ISonarReturnSource.CollectReturns(SonarPing, List<SonarReturn>)` on a MonoBehaviour and assign it to `SonarSensor.returnSource`. Supply world positions and strengths. The display is unchanged. Do not modify the sonar model or create UI dots directly.

This initial target provider is an opt-in point-return model: it does not yet simulate occlusion, multipath, terrain surfaces, absorption, or fish schools. It does not scan every arbitrary collider. Return latency is `2 * slantRange / soundSpeed * travelTimeScale`; the default time scale of 4 slows propagation for readability (set 1 for the nominal 1500 m/s travel time). The display uses slant range and relative horizontal bearing. Nearest 32 returns are accepted per ping; at most 32 fading echo samples are displayed. Echoes remain at sampled world positions between pings, and the display follows vessel movement.

## Physical controls

All seven controls use `SonarControlInteractable : WorldInteractable`, individual colliders, `InteractionSurface`, and the existing white outline/distance/aim checks. E (gamepad X/square) operates a button. While aiming at a knob, mouse wheel or gamepad D-pad up/down rotates it in either direction; E also increases it one step. Looking away, losing focus, unlocking the cursor, distance, or an obstruction prevents adjustment through PlayerInteractor.

| Model part | Action |
|---|---|
| Orange Button_POWER | Power off/on; off stops pings, clears returns, and blanks the display |
| Button_MODE | Switch 360 / forward sector |
| Button_MARK | Center view and return to 1x zoom |
| Button_HOLD | Freeze/resume displayed frame; acquisition continues in background |
| Knob_RANGE | Zoom 1x to 4x |
| Knob_GAIN | Pan forward/back |
| Knob_TILT | Pan right/left |

Panning is limited to +/-0.75 of sensor range per axis (187.5 m at the default range). Zoom and pan change only the viewport, never sonar detection range or the transducer orientation. The instrument tooltip names the new function even where the original model legend says GAIN/TILT/MARK. HOLD freezes the echo positions, heading, pulse, and time; zoom/pan remain available to inspect that snapshot. Center does not release HOLD. Power and mode changes release HOLD. Buttons depress briefly and knob bodies/pointers rotate within 260 degrees of travel.

`ShipInput` adds a Common/AdjustInstrument action to its runtime asset, with mouse scroll and gamepad D-pad bindings; the saved input asset remains the source for all existing actions. Only an aimed interactable exposing SupportsAdjustment consumes this adjustment through PlayerInteractor. Helm camera zoom remains independent.

The screen is heading-up. Live `SonarSensor.Forward` is the horizontal projection of negative vessel X, and both collection and display projection use that heading; rotating the ship rotates the forward detection sector. HOLD intentionally retains the captured heading until resumed.

## Verification

Verified with temporary targets removed afterward: an empty scene gives no returns; travel delay is respected; only the forward, in-range, underwater external target returns; own-vessel, rear, side, dry and out-of-range targets are rejected; old echoes expire; disabled targets and zero reflectivity produce no new return; a missing transducer or disabled provider goes offline. Play Mode also confirmed repeated pings and advancing screen time with zero contacts and no console errors.

Controls verification: 16 mode/state checks passed, including an actual 90-degree vessel transform rotation that changed the accepted forward target; 360 mode accepted front/rear/side contacts; power reset, zoom/pan clamping, frozen/resumed display time, and recentering passed. In Play Mode all seven real controls were selected and activated through PlayerInteractor's ray and TryInteract, the power button restored power, and the distance gate rejected a remote knob. Synthetic Input System mouse +/- scroll and gamepad +/- D-pad events also reached the Common adjustment action. Temporary targets/devices were removed, and Edit Mode was restored.
