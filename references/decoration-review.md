# Scene Dressing Review · 美术装饰验收

Use this guide when dressing matters to the appearance or readability of a scene. Review the stops the player will actually use, such as the main approach, an important turn, a viewing spot, or the arrival. For a small edit, review the affected stops and the neighboring view.

## Review each key view

1. **Save the intended camera and decide what it should show.** Use `b.add_vista(...)` or the [saved camera file](./geometry-and-visual-qa.md#3-visual-verification-protocol). Start with an overview for overall grouping, then review the eye-level or fixed photo view. Keep the position, focal length, aim, and lighting consistent for the fitted and dressed comparison.
2. **Record one line for each consequential view.** Identify the primary subject or next destination and the opening, route, or negative space that should stay readable. If activity groups are present, note their purpose and how they meet the ground or building. Use the row to decide where detail would help.
3. **Test the crowded spots at the same camera.** Temporarily hide a competing group or reduce its height, brightness, or footprint. Compare the effect on the subject, opening, and route. Inspect the actual approach and return view before keeping a placement. Recheck the affected view after each significant change.

| Key view | First read | Activity and transition | Keep clear | Evidence or change |
|---|---|---|---|---|
| Market corner from the player route | Shop entrance and the next turn | Counter, sign and light grouped at the shop wall. Curb and paving show the direction. | Inside of the turn, walking strip, and entrance opening | Compare the same camera after moving a crate group outward. |

## Reuse activity groups and vary their setting

Choose a small set of pieces that makes an action readable. For a teahouse, a tray, pot and cups can identify service at a counter, communal seating at a long table, and quiet seating at a low table. Vary what supports the group, its spacing, and how players reach it. Let repeated structural parts or route lights establish rhythm between these smaller groups.

Check the actual support where feet, bottles, planters, lamps, or hanging ornaments make contact. A slatted shelf or planter rim can have the same outer bounds as a solid table. Place objects on supported areas of the evaluated surface. Inspect attachments and overhangs from the side or below where players can see them. Use the [measured prefab workflow](./prefab-cheatsheet.md#measure-prefab-bounds-and-silhouettes) where the contact is tight.

## Finish visible transitions before adding small objects

Walk the intended route and look at paving ends, grade changes, wall toes, curbs, retaining faces, and the principal entrance. Place the structural pieces that close visible breaks and support the intended surface. Use planting or props where they explain the terrain or activity. Reserve fine trim and small accessories for the close views where their shape, depth, or material reads. In a budgeted scene, use the [placed-object count](./routes-and-capabilities.md#budget-and-export-mode) to compare the cost of visible fixes.

Keep the material character of focal surfaces where it supports the brief. Use tints, strong accents, and glow where they help the viewer find a subject or distinguish zones. Review good and weak materials in neutral light and the target look. Night preview lights, reflections, and animated effects need separate client evidence for an in-game appearance claim.

## Check the intended reveal and the usable opening

- **Framing or gradual reveal.** Decide what each stop should show. An early stop may show a route cue, a later one the main body, and the destination the full outline. A portal or rail can overlap the outside of a subject at a chosen moment. Check the feature that lets the player recognize the subject when it is meant to appear.
- **Navigation and blocking.** Check the landing, door, junction, or return view from the actual player position. Keep the required opening and usable width clear. If a bell, flower group, or sign dominates the view, first compare its placement at that same stop. If the playable stop changes, record the new position and check the approach again. Camera-adjustment telemetry and numerical probes provide supporting evidence. Use the actual view for visual approval. [Player-route review](./geometry-and-visual-qa.md#follow-the-players-route)

Treat `living_detail_ratio` and related counts as inventory and triage signals. They can help choose which views to inspect. For visual acceptance, use the scene's brief and the saved views to check recognizable activity, coherent transitions, clear space, and intentional reveal.
