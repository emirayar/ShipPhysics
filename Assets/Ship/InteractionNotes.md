# Interaction setup

`PlayerInteractor` casts from the center of the FPS camera. The nearest visible collider blocks everything behind it; only player colliders and the simplified physics hull are ignored. Both the actor scan range (3.5 m) and the target range (default 2.5 m) apply. Cursor release, third-person camera, invalid targets and disabling clear selection.

Add `WorldInteractable` to an object, set its label, distance, outline and mask materials and mesh renderers, then connect `onInteract` in the Inspector. For multipart objects, add `InteractionSurface` to each collider and assign the same target. Existing MeshCollider/BoxCollider shapes are used; triggers are ignored. Mesh renderer outlines use a depth-tested white expanded shell with a stencil mask (bit 0 reserved for interaction selection) and do not replace original materials. Keep interaction renderers closed and consistently wound for clean outlines. Skinned meshes need a dedicated outline implementation.

`HelmInteractable` adapts this system to entering/leaving the existing helm. Entering requires the crosshair on the actual wheel or a spoke; proximity alone no longer enters. E without a target while already helming remains an exit/cancel action, including in third-person view.

Setup: Tools > Odysseyus > Set Up Interactions (Edit Mode).
Verify: Tools > Odysseyus > Verify Interactions (Play Mode).
The two control levers and retained rudder controls now use this foundation. Ladder interaction and further handling tuning remain separate steps.

Verified: proximity plus aim selects the wheel; looking away, distance and intervening geometry reject both selection and activation. Valid activation enters the helm. Final white outline screenshot inspected across the full wheel and spokes. Outline uses eight screen-offset mesh draws and one stencil mask per renderer, only enabled on the selected target; reserve stencil bit 0 and profile before applying to very complex objects.

Control levers: the left lever/grip pair (.005, local z=.44) toggles emergency brake; the right pair (.004, local z=.62) toggles current throttle hold. Both use the shared range/aim/occlusion interaction and outline. Active levers tilt 30 degrees. Brake cancels throttle hold and cuts power, applies horizontal deceleration, and must be released with E. It is an arcade emergency-stop approximation, not a physical instant stop. Releasing brake never restores old power. Hold captures actual current throttle and ignores W/S until released; it preserves motor setting, not vessel speed. Walking HUD shows control state.

Rudder now integrates A/D input and remains at its last angle when keys/control are released. Space at helm centers it. Losing focus clears held key inputs but does not erase retained control settings.

Setup: Tools > Odysseyus > Set Up Control Levers. Play verification: Tools > Odysseyus > Verify Control Levers.
Verified 2026-09-08: retained throttle and rudder survived zero input; emergency brake stopped a 4 m/s horizontal velocity within 3 s, disabled hold, rejected re-engaging hold during brake, and did not restart power on release. Both existing grip colliders selected and toggled their assigned actions through PlayerInteractor. Space centering passed.

Space centering now returns the actual rudder and wheel gradually at 0.65 normalized units/s (about 1.54 s from full lock). A/D cancels the return; releasing manual input retains the new angle.
