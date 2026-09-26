# First-person reference pose revision V4

Implemented through Unity MCP only.
- Idle hands show their backs, with thumbs inward and lightly curled fingers. Rest orientations are derived from hand/finger bones instead of tool sockets.
- Flashlight uses a thumb-up grip with the shaft enclosed by the fingers, at a diagonal angle inspired by the supplied reference.
- IK begins from a separate blended FK pose each frame; solved rotations no longer feed back into the next frame's pose.
- Socket targets are converted to wrist space before smoothing, keeping carry/equip transitions consistent. Wrist swing is limited, position uses SmoothDamp, look sway is normalized by elapsed time.
- Jacket and chest details are shadow-only in first person; full render visibility returns in external view.
- Deep look from 76 to 85 degrees smoothly moves the eye forward to avoid looking into the torso; belt selection angles remain unchanged.

Validation in Play:
- Capture inspected for idle, flashlight, sample container, and hammer/chisel in separate hands.
- Pickup reaches 0.074 m while item remains World before contact, then becomes Carried.
- Equip transition maximum wrist-position step in a 60 Hz test: 0.00744 m.
- All four slots targeted via actual raycasts at pitches 72.31, 71.08, 68.97, 68.97 degrees, with body orientation held as in belt inspection.
- Deep downward render inspected; chest no longer obscures view, belt and boots remain visible.
- These are procedural prototype poses on the existing character mesh, not imported animation clips.
