# Project NERALIT (`ShipPhysics`) — Antigravity Engineering Rules

## Engine & Stack
- Unity 6 (`6000.7.1f1`, URP `17.7`, Input System `6.7`, Cinemachine `6.7`, Animation Rigging `6.7`, `com.unity.pipeline` `1.2`).
- Project root: `C:\Users\emira\ShipPhysics` (branch: `ShipMechanics`).
- Single active scene: `Assets/Scenes/ShipWalkthrough.unity`.
- All game assets and scripts live cleanly organized under `Assets/_Project/` (`Art/`, `Prefabs/`, `Core/`, `Data/`, `Player/`, `Equipment/`, `Inventory/`, `Ship/`, `Ocean/`, `Sonar/`, `Neralit/`, `World/`, `UI/`). Legacy `Assets/Ship/` has been fully retired and migrated.

## Toolchain & CLI Discipline
- Drive the running Unity Editor via **Unity CLI** (`unity command ... --project-path C:\Users\emira\ShipPhysics --caller plugin --skill unity-cli`), NOT by hand-editing `.unity` or `.prefab` YAML while the Editor is open.
- Put any temporary bulk-construction C# or Blender scripts **outside** `Assets/` (e.g., `AgentScripts/`) and run C# builders via `unity command script run` so `Assets/Editor/` never accumulates throwaway scripts.
- Export low-poly meshes via Blender 5.3.1 CLI (`C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe --background --python ...`).

## Reuse Existing Working Core Systems (Do NOT Reinvent!)
Before creating any player, ship, ocean, interaction, inventory, sonar, or mineral script, reuse the working code already inside `Assets/_Project/`:
- **Player, Ladder & Swimming:** `ShipWalkthroughController` (`Player/`), `ShipInput` (`Core/Input/`), `ShipLadder` (`Ship/`), `ShipMotionProxy` (`Ship/`)
- **Ocean & Dry-Hull Mask:** `OdysseyusOcean` (`Ocean/`) — `IsWater`, `IsDry`, `SampleHeight`, `_WaterDryMatrix` shader masking
- **Ship Physics & Camera:** `ShipBuoyancy`, `ShipDrive`, `ShipHelm`, `ShipCameraRig` (`Ship/`)
- **Interaction & Analog Calibration:** `PlayerInteractor`, `WorldInteractable`, `InteractionSurface` (`Core/Interaction/`) *(subclass with `SupportsAdjustment => true` + `Adjust(float)` for gamified analog Lab Valves & Spectrometer Calibration Dials!)*
- **Belt, Tools & Carrying:** `UtilityBelt.prefab` (4-slot Blender low-poly belt, no IK body yet), `PlayerToolBelt`, `ToolBeltSlot`, `Tool`, `CarryableItem` (`Equipment/`), `PlayerFlashlight` (`Player/`), `ShipItemMotion` (`Ship/`). *(Legacy `FirstPersonArmRig`, `FirstPersonEquipmentPose`, `FirstPersonBeltLook`, and IK character meshes were intentionally removed.)*
- **Sonar:** `SonarScreen`, `SonarSensor`, `SonarBathymetry`, `SonarContactAudio`, `SonarControlInteractable`, `SonarTarget`, `SonarTargetSource` (`Sonar/`)
- **Minerals:** `NeralitDeposit` (`Neralit/`) — `stableId`, `siteId`, `purity`, `sizeMetres`, `layer`, `placementLocked`

## New Gameplay Modules (`Assets/_Project/`)
- `Core/Events/` — Decoupled `ScriptableObject` Event Channels (`GameEventSO`, `FloatEventSO`, `StringEventSO` + Listeners)
- `Core/Save/`, `Core/Time/`, `Data/Minerals/`, `Data/Upgrades/`
- `Diving/`, `Lab/`, `Maintenance/`, `PowerGrid/`, `Survival/`, `UI/`

## Hard Anti-Burnout Rules
1. NEVER create backup `.unity` scenes (`Before*.unity`, `Backups/`, `.before-v*.txt`) — use Git branches/commits.
2. NEVER add one-off scene-builder scripts inside `Assets/Editor/` or `Assets/Ship/Editor/`.
3. Respect the Greybox Gate (`F2-17`): do NOT start major visual/art overhauls or ecology passes until the `[VS]` core loop is playable end-to-end.
4. Respect Scope Tags: `[VS]` (Pure Core Gameplay Loop) > `[ALPHA]` (Command Room, Radio, Anomalies, Puzzles, Ship Sectors) > `[FULL]` (Davit Crane Mini-Sub + Rotary Cutter Arm, Full Story). Do NOT build Radio, Anomalies, or Puzzles during `[VS]`.
5. Keep `Update()` / `LateUpdate()` allocation-free; avoid `FindObjectOfType` / `FindFirstObjectByType` in runtime hot paths.

## Locked World & Architecture Decisions
- Ship scale is intentionally **OVERSIZED** (`Odysseyus v08`) for eerie isolation and future customization space; keep unused decks/corridors dark & locked during `[VS]`.
- Separate rooms: **Wet Lab** (washing + purity calibration/spectrometer) is strictly separate from **Command Room** (sonar, radio, oscilloscope — near/below the bridge).
- Late-game `[FULL]` mini-sub deploys from an exterior heavy **Davit Crane** on the aft deck (NO moonpool hangar) and mines directly using an extendable cable/arm with a spinning rotary cutter head.
- Lab machines require short active analog gameplay (valves/dials via `WorldInteractable.SupportsAdjustment`) BEFORE triggering the real-time analysis countdown timer. Timer durations live in ScriptableObjects (supporting long 5–10 min cycles in the full game and shorter presets for `[VS]` playtesting).
- **Separate Systems:** `PowerGrid` (single fuel reserve routed via breakers across Heating, Lab/Lighting Electricity, and `[ALPHA]` Propulsion) and `Survival` (personal food/rations, O2, warmth) are decoupled from physical `Maintenance` (rust, paint, hull welding).

## Engineering Ownership Protocol
- After every significant system change, briefly explain in Turkish (3 bullet points):
  1. Why this pattern/architecture was chosen,
  2. How data flows through it,
  3. Any edge case or performance detail to know for interviews.

## Art Direction Guardrail
- Visual style: Retro + Low-Poly leaning (Dredge / The Long Dark silhouettes + Voices of the Void analog consoles).
- Zero human NPC character models or facial animations.
- Color anchor: pale-pink glassy Neralit (`#F4A7C3`) against cold slate-blue Arctic (`#223344`) and warm tungsten amber (`#F0A84B`).
