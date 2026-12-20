# Sonar screen and return pipeline

## 2026-09-27: refresh jitter and nearby test spawn

The scan grid is anchored to whole world-space texels so subpixel ship drift cannot change the sampled terrain on every refresh. Completed maps are uploaded into a separate texture and swapped with their bounds; the texture already bound to the display is never overwritten mid-frame. This fixes the Update-order race that could briefly draw new pixels using the previous map centre.

The saved ship test position is approximately (399.89, 0, -440.01), with its physics hull, visible ship, player, loose equipment and inactive chase camera translated together. Upper Site 037 is 100 m ahead of the transducer and about 271 m deep. Detection radius remains 250 m and maximum depth remains 350 m. The prior scene and map script are backed up under Backups/SonarJitter_20260927_181626.

## 2026-09-27: search coverage and moving-map correction

The saved scene retains the requested 250 m horizontal detection radius and original travelTimeScale=4 (1.33-second maximum sweep, three-second ping interval). The temporary 1500 m range increase was reverted at the user's request. At the reported live position the nearest Neralit site was 1075 m away, so a 250 m sensor correctly showed no contacts. Mineral abundance and the 350 m depth gate are unchanged. Zoom continues to change the viewport only.

Bathymetry now samples a square with half-width 1.5 times the detection radius, leaving 125 m of movement margin beyond the 250 m display circle. The scene resolution is 192, preserving the previous relative sample density despite padding. Eight rows are sampled per frame (24 frames for a full map), with one second between completed refreshes and earlier refresh when displacement exceeds 15% of sensor range. Map publication remains atomic. The prior exact-range cache could expose an empty strip along the moving display edge while the next 64-frame scan and ping-based wait completed. Depth-excluded terrain remains legitimately blank.

## 2026-09-27: Neralit region contacts

SonarTargetSource groups enabled, underwater NeralitDeposit specimens by layer/siteId and emits one return at their mean position per region. No fake contacts are added. Neralit contacts use horizontal range (250 m inclusive) and the bathymetry depth limit (350 m inclusive), keeping them aligned with the chart and its expanding ring. Generic SonarTarget contacts retain their slant-range behavior. This is a gameplay chart model, not acoustic occlusion simulation.

At ring arrival the sensor publishes one EchoReceived event and refreshes the region's existing echo. The display draws that contact red and fades it smoothly to zero over the ping period; the next arrival lights it again. No per-frame or per-specimen audio event is emitted. Region purity is not sent to the display. HOLD retains the existing display-only snapshot behavior; acquisition and detection audio continue. Power-off clears readings and stops queued sound.

SonarContactAudio is placed on Screen_Surface_Unity with a positional AudioSource: 80 ms, 1050 Hz sine beep, soft attack/release, volume 0.18, linear attenuation over 1-14 m. Simultaneous region events are separated by 120 ms to avoid stacking. Detection repeats produce a new beep on each sweep. The existing nearest-32-contact limit remains.

NeralitSonarVerification.Run performs deterministic travel/fade/region/sector/range/depth/power checks with disposable fixture objects. Scene and sonar sources were backed up under Backups/NeralitSonar_20260927_144459 before editing.

## 2026-09-25: upper-surface bathymetry

The current checkout no longer has the previous point-target maximumDetectionDepth gate. This change preserves that current point-target behavior and adds an independent terrain layer capped at 350 m below mean sea level (SeaLevel=-1.5 means world Y >= -351.5). The 250 m chart radius is horizontal; terrain is not rejected merely because its slant distance exceeds 250 m.

The scene's SonarBathymetry component explicitly references the 25 Upper_ colliders under Odysseyus World V02, excluding all Middle_ cave/tunnel colliders, ship and legacy seabed. It samples the first top-down hit on those surfaces. This is a topographic chart approximation, not a physical acoustic occlusion/multipath model. Depth tone and 25 m contours are drawn behind existing point returns. Existing target detection is unchanged.

The 128x128 local map covers twice the sensor range and updates in two-row batches, then publishes atomically and waits at least one ping interval. No partial map is displayed. World coordinates are projected using live ship-relative heading; zoom, pan and sector masking share the existing shader projection. HOLD pauses sampling and freezes projection; power-off blanks the display and stops sampling. A chart refresh takes 64 active frames plus the scan interval; fast movement can temporarily reach the edge of the previous scan. Terrain edits are picked up by subsequent scans. Changing the upper/cave partition requires updating the explicit collider list.

maximumDepth on SonarBathymetry supports later upgrades independently from point-target capabilities. No map samples deeper than the cap are displayed. Empty/unassigned surfaces remain blank. The scene retains all seven controls and the existing 360/forward modes.

Backup: C:/Users/emira/Documents/ChatGPT/Odysseyus/work/sonar-backups/2026-09-25-before-terrain (34 files, SHA256 manifest, scene snapshot and RESTORE.txt).

Verified 349/350 m acceptance, 351 m rejection, a 400 m upgrade, unassigned geometry exclusion, 25 upper-only colliders, shader binding, runtime samples, HOLD projection, live heading rotation and zoom/pan. Temporary test geometry removed. Older sections below document the earlier implementation and may describe depth gates removed before this update.

The v02 device uses its existing `Screen_Surface_Unity` mesh. `SonarScreen` supports a full 360-degree view and the original forward-looking acoustic sector, with range rings, outgoing range sweep, fading returns, live vessel heading, and instrument readouts. It has no demo targets or random contacts. Background grain is cosmetic only.

## Scene wiring

- `Sonar_Device` has `SonarSensor`, `SonarTargetSource`, and `SonarScreen`.
- `Sonar_Transducer` is a logical underwater origin attached to `Odysseyus v08`, at vessel-local `(-21, -4, 0)`; the bridge display is not used as the acoustic origin.
- Ship forward follows the existing helm convention: negative vessel X, stabilized against roll and pitch.
- The screen is part of `Assets/Ship/Prefabs/Sonar_Device.prefab`. Vessel, transducer, and ocean references are scene overrides; an unconfigured prefab reports OFFLINE.
- Default mode is 360 degrees. Range is 250 m, forward-mode sector is 120 degrees, ping interval is 3 s, echo persistence is 5 s. Switching mode clears previous/pending returns and recenters the view.

## Adding future contacts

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
