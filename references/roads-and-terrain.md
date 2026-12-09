# Roads and Terrain · 道路与地形

Use this workflow when a road, track, trail, or terrain crossing affects navigation or the main view. For a standalone path piece, use the local fit and joint checks. For a playable map, trace the complete route network before furnishing it.

## Block out the route and landforms together

1. Mark spawn, destinations, and the main landforms in plan view. Locate ridges, slope toes, valley floor, waterline, and existing structure levels where they affect the route. Draw the main line, branches, and their actual connections, including the return path or reset location where relevant.
2. Choose how each important stretch deals with the landform. Run along a contour for a gentle traverse, fold onto switchback landings to gain elevation, cut into a hillside with a supported shoulder, or bridge a gap between stable landings. Give a waterfront distinct space for through movement and stopping when both are part of the brief.
3. Mark finished elevations at grade changes, landings, crossings, and merges. Walk the blockout in the intended camera before adding decoration. Record where the player first sees each fork, route exit, or destination. For a multilevel or fixed-camera map, draw the route by layer and check the overlapping projection at the actual camera angle.

Use the [reference-driven workflow](./scene-craftsmanship.md#reference-driven-layouts) for builds based on visual references. In the reference comparison, trace the visible road edges, centerline, junctions, and grade breaks. Seek ground-level or side views to distinguish terrain changes from perspective.

## Fit the road surface and its supports

- **Measure the finished travel surface.** Distinguish its top elevation from the prefab pivot and the bottom Z passed to `b.fit(...)`. `b.spline_line(...)` changes position along XYZ and rotates in yaw. A rising spline can produce stepped horizontal pieces. For a continuous incline, fit native ramps or turn measured pieces to follow the intended grade. Use primitives for shaped transitions where the catalog pieces give a poor fit. Inspect the transformed mesh at both ends and along both edges.
- **Section the critical joints.** Inspect a longitudinal profile through slope toes, crests, and bridge approaches for gaps, abrupt height steps, and grade changes. At the narrowest bend, steep sections, and merges, take a cross-section perpendicular to travel. Measure the supported top width and the usable width between finished rails, rocks, walls, and planting. Check cross-slope, shoulder bearing, retaining geometry, and water level where applicable. For a bridge, inspect the deck meeting each landing, the approach opening, and how the span meets its supports.
- **Check the traffic the map is built for.** Set width, slope, turning space, and sight distance for the intended camera and character or vehicle. Inspect a representative fitted section before copying its construction across the map. Remeasure after dressing, then confirm traversal and collision in the target editor when available.

## Dress the route by ground type and decision point

- Place native rocks and vegetation in groups that follow water edges, exposed rock, terraces, or forest edges. Match rock layers and slope direction across the road cut. Seat bridgeheads, retaining walls, and rail ends into the landforms visible from the path.
- Use clear silhouettes, material changes, or a small lighting accent at bends, branch entrances, and destinations. Give quieter stretches room to establish the route edge. At the approach to a fork, check that dressing leaves both relevant openings readable. Compare neutral lighting and the intended look when contrast affects navigation.
- At a scenic stop, use the [scenic composition guide](./scenic-composition.md) to fit framing, the standing or seating area, and the view toward the subject.

## Replay the route at the play camera

| Map use | What to inspect |
|---|---|
| Exploration or scenic walk | Approach and return views, landmarks across the terrain, and space to stop outside the travel band. |
| Racing | A full lap at intended speed, crest and bend visibility, checkpoint order, and a usable merge from each shortcut. |
| Parkour | Takeoff-facing view, usable landing area, and where the player faces after a fall or reset. |
| Tower defense | Enemy path and player access, visible lane edges at turns, and high ground that preserves the view of the contested route. |

Save the whole-route overview and close views of the relevant joints. Compare the same approach before and after each layout or dressing fix. Use the [player-route review](./geometry-and-visual-qa.md#follow-the-players-route) for recording what is visible at each stop. [Mossbank Bend](./road-bend-example.md) shows a measured flat bend. The [creek loop and overlook](./valley-loop-example.md) extend the method to water crossings, graded travel, and a branch that rejoins.

## Layout precedents

- The waterfront tour of 《流光外滩》 shows a street bounded by the building frontage and a waterfront tree line. A separate bank-side path is visible at 00:18. Use the two levels to evaluate street movement and time spent near the water. [Miliastra tour](https://www.bilibili.com/video/BV1ScsP6xEoq/?t=18)
- The Sunveil Forest blockout reserves a flatter footway within the raised land on either side. Establish the roadbed and banks before committing to the location of each rock or tree. [Environment artist breakdown](https://80.lv/articles/designing-tranquil-forest-environment-inspired-by-the-last-of-us)
- In Nordic Solitude, the hillside, cliffs, fences, and roofs lead the eye down a bending street towards the water. Check that scenery reinforces the route when viewed from its approach. [Environment artist breakdown](https://80.lv/articles/building-a-game-ready-nordic-village-scene-with-day-night-lighting-setups)
- The Speedway Race prototype adds an optional jump shortcut to a figure-eight and uses checkpoints and a visible waterfall to organize progression. Map both exit trajectories and check rejoining from the driver's view. [Epic level design notes](https://dev.epicgames.com/documentation/fortnite/speedway-race-with-verse-persistence-template)
