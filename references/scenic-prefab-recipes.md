# Scenic Prefab Recipes · 观景素材搭配

Search by role and theme with `scripts/search_prefabs.py`. These are examples for a shortlist. Names and IDs are from the Miliastra asset catalog, and the dimensions and pivots below were checked on native display meshes. Use your installed library and [measure the actual meshes](./prefab-cheatsheet.md#measure-prefab-bounds-and-silhouettes) for final cuts, supports and clearances.

| Role | Catalog examples | Fit and composition |
|---|---|---|
| Distant ridge | 山石 `20003310`, 山石 `20003303` | The former is wide and low (42.45 × 24.90 × 20.47 m). The latter is narrow and tall (13.06 × 8.53 × 32.64 m) with an offset pivot. Use the wide piece to establish the landform and the tall piece for a specific silhouette break. Check the seams from side views. |
| Skyline landmark | 木质凉亭3 `20002190`, 风车塔楼2 `20002114` + 风车扇叶 `20002115` | Set one landmark where it can read above the surrounding masses. The pavilion is about 11 m across, so reserve a stable terrace. The windmill blades have a centered pivot. Check their hub fit for a static composition and verify motion separately if used. |
| Foreground frame | 木质鸟居 `20001137`, 竹子2 `20002184`, 乔木3 `20001198`, 藤蔓 `20001191` | Use an opening, trunk, or branch to hold one edge and leave a readable view inside it. The vine extends about 4.16 m below its mesh origin. Check it from the actual approach so it clears the camera and player. |
| Shore transition | 石堆 `20002659`, 山石 `20002634`, 荷花 `20001197`, 石质池子 `20002721` | Use the stone pile at a wider bank turn and smaller rocks to seat the edge into terrain. Group lotus leaves in sheltered areas. A stone pool can define a visible receiver for a small fall. |
| Crossing and midground rhythm | 木质吊桥 `20001522`, 木质栈道组件 `20002452` | The suspension bridge is about 17.17 m along local Y and has an offset pivot. The deck section is about 12.85 × 5.98 m. Check both ends at the finished walking height and leave breaks in railing where the route joins. |
| Viewing stop | 方形石质平台2 `20001307`, 木质护栏3 `20002128`, 竹质条凳 `20001510` | The platform is 5 × 5 m and its mesh top is 0.20 m above its origin. Set the top with `fit(..., anchor="top")` and then place the 5 m rail and the bench. Check the view at actual eye height and keep a clear standing strip. |
| Temperate or spring planting | 乔木18 `20002182`, 乔木15 `20002179`, 灌木3 `20001187` | Start with a contrasting canopy at the main viewing stop. `20002179` has a cherry material in the native mesh. Use lower shrubs to collect the tree group at the edge and keep visible gaps between groups. |
| Cold, arid, or coastal planting | 乔木 `20002337`, 乔木 `20002388`, 乔木 `20002948` | Native material names identify fir, baobab, and coconut respectively. Select the family appropriate to the site and repeat it along related landforms. Leave rocky or sandy stretches visible. |
| Warm accents and seasonal detail | 石质路灯 `20001014`, 灯笼 `20001172`, 雪人 `20002561` | Place the stone lamps at viewing entrances or steps, top-pivot lanterns beneath a structural beam, and snow detail at a place to stop. Keep their strongest silhouette or glow out of the main view unless they carry it. |
| Water and runtime pieces | 立方形水体 `10005106`, 瀑布2 `20002118`, 木质栈道 `20001850` | Fit water to the bank and inspect the edges. The native fall has top, middle, and bottom mesh pieces. The narrow boardwalk comes from a gameplay category. The player reviews in-game rendering, flow, collision and runtime behavior. |

For trees and shrubs, select a [verified grass or soil patch](planting.md) before placing the roots. Check the exposed surface under the plant even when the asset has a grassy top.

## Combine the pieces in a view

- **Hill overlook.** Place a platform where players can look across a lower middle ground. Use the tall rock or the pavilion as the skyline focus, with low foliage and a bench outside the view opening. Stand at both ends of the guardrail and check the full outline.
- **Creek and pond.** Fit the ford, bridge or deck before the rock transition. Use the tree group to hold an approach, low planting to soften the far bank, and uninterrupted water next to the focal reflection. Test the shoreline and water contact from the height of the path.
- **Lantern court.** Fit beams, walls, and openings before hanging lights. Make brightness at the gate or the destination do the navigation work, and limit other pools of light to places with a purpose. Compare the same camera in neutral and target lighting.

The local render presets simulate point lighting for some fixture geometry. The player reviews actual glow, water appearance, weather and interactive or animated effects in Miliastra. Use the [scenic composition workflow](./scenic-composition.md#review-the-dressed-view-for-clutter) to decide which clusters and accents improve each player view.
