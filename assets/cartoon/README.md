# Fightnight cartoon asset pack

Original models authored locally in Blender 5.1, using the supplied screenshots
as an art direction reference. No Fortnite meshes or textures are included.
Generation cost: zero; no API key, cloud credit or paid add-on is required.
All assets are covered by this repository's MIT license.

- `fightnight-cartoon.blend`: editable character, skeleton, actions and prop library.
- `scout.glb`, `ranger.glb`, `pilot.glb`, `vanguard.glb`: four outfit palettes,
  each with a weighted skeleton and Idle, Walk, Sprint, Jump, Crouch, Reload,
  Victory, Aim and Fire clips. Sculpted faces, continuous clothing surfaces,
  gloves, kneepads and three sculpted hairstyles replace the earlier shapes.
- `comet.glb`, `rivet.glb`, `echo.glb`, `mirage.glb`: four original costume kits with
  their own silhouettes, rigged to the same skeleton with the same nine clips. Comet is a
  quilted space courier (open-face helmet with a flip-up visor, twin-tank jetpack, moon
  boots); Rivet a junkyard knight (riveted breastplate, pauldrons, tyre belt, greaves,
  boiler pack, plumed bucket helm); Echo wears an oversized hoodie with the hood down,
  baggy cargo trousers, high-tops, a sling bag and headphones; Mirage a poncho, wrapped
  scarf, bound forearms, satchel with bedroll and brass goggles. A kit replaces only some
  parts (`costume_models.KITS`); head, hands and the rest stay shared.
- `astra.glb`, `bastion.glb`, `kage.glb`, `corsair.glb`, `ember.glb`, `dusty.glb`, `coral.glb`,
  `girder.glb`, `ronin.glb`, `volt.glb`: ten more original kits (`roster_models.KITS`), generic
  battle-royale archetypes drawn in the house style: an astronaut with a bubble helmet and
  life-support pack, a storybook knight with plume, shield and sword, a ninja in a hood and
  wrapped gi, a pirate with a tricorn and long coat, a firefighter with turnout coat and air
  tank, a frontier rider with wide-brimmed hat and bedroll, a diver with mask, snorkel and twin
  tanks, a builder in hi-vis vest and hard hat, a samurai in lamellar armour with a back banner,
  and a neon street runner with a glowing visor and light-up boots.
- `items.glb`: named weapon, consumable and chest assemblies.
- `WpnAr` is the AK-47, with a curved magazine, wood furniture and distinct
  sights. The pistol, SMG, pump shotgun, bolt sniper and rocket launcher have
  independently drawn silhouettes and preserve gameplay grip/muzzle pivots.
- `vehicles.glb`: Island Buggy, Island Roadster and a reusable wheel assembly.
  The game animates the steering, wheel rotation and chassis lean; both bodies
  share the checked driver seat, footwell and axle pivots.
- `foliage.glb`: named trees, bush and curved grass assemblies.
- `environment.glb`: eight island props: three rock clusters, boulder, stump,
  hay bale, barrel and wooden crate, also embedded in the live game.
- `map.glb`: three original buildings and twelve pieces of street furniture for the towns.
  The bungalow (gabled front porch with railings, picture window, brick chimney), the
  cottage (dormer, hooded door, window boxes, fieldstone chimney, round gable window) and
  the roadside diner (window band of booths, counter with stools, grill, neon cup sign) are
  shells: the game lays out their wall, floor and roof colliders from the same measurements
  (`map_models.HOUSES`, `ModelSpec` in `world/buildings.rs`), cuts the same door and window
  openings, furnishes them and paints each copy from its wall and roof palettes. The street
  furniture is a mailbox, hydrant, wheelie bin, dumpster, picnic table, vending machine, bus
  shelter, traffic cone, portable toilet, tyre stack, gas tank and basketball hoop; the towns
  place it along their streets, greens, yards and car parks.
- `meshes/*.fnmesh`: 158 meshes baked to the existing GPU vertex layout (143 runtime meshes and the 15 map models).
- `locomotion.fnmotion`: cyclic keyframes shared by the Blender walk/sprint actions
  and the live gameplay rig. Runtime weapon IK, physics and action blends remain active.
- `manifest.json`: generator version, triangle counts and byte budgets.

The solo menu offers the four classic outfit palettes, which share one body mesh, and the fourteen
costume kits; about half of the bots wear a kit too, in their own random colours. The game
also supports three hair meshes. Each runtime mesh stays under 5,000 vertices;
existing distant tree LODs keep the wider island affordable to render.

Rebuild from the repository root:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.1\blender.exe' --background --factory-startup --python tools/assetgen/build_assets.py
python tools/assetgen/verify_assets.py
# while iterating on shapes: bake the runtime meshes only (about 2 minutes instead of 10+)
# & 'C:\Program Files\Blender Foundation\Blender 5.1\blender.exe' --background --factory-startup --python tools/assetgen/build_assets.py -- meshes-only
scripts/build.ps1
```

The generator is split into character, costume, animation, weapon, vehicle, environment and map modules.
`render_assets.py -- characters|costumes|costumes-back|weapons|vehicles|environment|map|map-back|map-props` renders the exact baked FNM
buffers with their game tints for geometry QA. The studio lighting differs
from gameplay; `docs/screenshots/models-*.png` and gameplay screenshots show
both views. `test_vehicle_models.py` checks the cockpit clearance in Blender.

FNM1: magic + little-endian u32 vertex/index counts, then 32-byte vertices
(position 3xf32, normal 3xf32, sRGB/tint 4xu8, AO/material/wind/specular 4xu8)
and u32 indices. Coordinates are metres, Y up, forward -Z. FNA1 stores a count
followed by six f32 channels per cyclic sample. Both formats are embedded into
WASM, avoiding extra model downloads during play. GLBs use standard glTF 2.0.

The [complete free model library](../generated/README.md) exports the rest of the
game's geometry too: buildings, construction pieces, equipment, vegetation LODs,
brick-mode models and a static island scene. It includes current web research on
free generation services and a repeatable ZIP packaging workflow.
