# WISE CITY RP — Image-Reference City Rebuild Specification

**Status:** approved design baseline; implementation and Android validation are not yet complete.
**Reference:** user-provided WISE CITY RP coastal-city overview image, 2026-12-09.
**Rule:** this document describes the target, not a claim that the 3D world has already been rebuilt.

## 1. Product target

Rebuild WISE CITY RP as one believable, continuous coastal metropolitan world with the visual organization and activity density of the supplied reference. Use original city layout, buildings, signage, names, and assets. Do not copy OneState's map, models, textures, logos, or extracted game files.

The player must experience one connected city. Internal background streaming is permitted only as an invisible performance technique; no visible sector borders, isolated map tiles, disconnected district scenes, or empty gaps between neighborhoods.

## 2. Reference layout to reproduce as original WISE CITY geography

- Coastal/island-like urban landmass with a readable shoreline, surrounding sea, beaches, marinas, and working waterfront.
- Dense central downtown with a coherent street grid, commercial towers, civic plaza, shopping, and public services.
- Upscale residential quarter with villas, landscaped streets, and private properties.
- General residential neighborhoods with varied building footprints and street character.
- Green/natural district with forested hills and trails.
- Industrial district with factories, logistics yards, warehouses, and a working commercial port on one side of the city.
- International airport on a separate land extension across the sea, reached by a long, wide bridge/causeway and approach road; it must not be attached directly to the main urban block.
- Government and emergency campus: city hall, police HQ, hospital/EMS, army HQ, Republican Guard HQ, and dedicated training grounds.
- Public attractions: stadium, race venue, theatre/event space, shopping center, vehicle dealerships, beach promenade, and marina.
- Gang-controlled neighborhood/territory as a distinct playable area. The five gang headquarters must be five separate, individually designed interiors, not one shared building duplicated five times.

## 3. Spatial and traffic rules

- Build a continuous road network: coastal arterial, ring road, north-south/east-west connectors, neighborhood streets, service roads, bridges, and underpasses.
- Every major district must connect to at least two other districts by drivable roads.
- Roads must have correct widths, lanes, markings, sidewalks, crossings, curbs, collision, and junction geometry. Sidewalks must never overlap the drivable carriageway.
- Buildings must sit on plausible parcels with entrances aligned to sidewalks/parking/access roads. No floating, buried, intersecting, or randomly scattered buildings.
- Port and airport remain on opposite sides of the city, with the airport separated by water and connected by the long bridge route.
- Use measured world bounds and report separately: total world boundary area, traversable land area, road surface area, and coastline length. Do not label a bounding rectangle as playable city area.
- Internal streaming cells may be used for mobile performance, but their boundaries must not be visible to players and must not create disconnected content.

## 4. Gang territories and headquarters

- Show capture areas as clearly bounded rectangular/square playable zones, sized consistently with the requested OneState-like territory scale; tune exact dimensions from in-game camera and traversal tests.
- Territory ownership, capture progress, cooldowns, rewards, and war outcomes must be authoritative on the server and persisted.
- Create five distinct gang HQs with different architectural silhouettes, interiors, signage, lighting, layouts, and access rules.
- Gang membership and rank determine entry and interaction permissions. Do not let one gang access another gang's private rooms by default.

## 5. Visual quality bar

- No low-poly placeholder city, primitive cubes, repeated identical buildings, repeated gang interiors, fake doors, or decorative buttons that do nothing.
- Use original or properly licensed production assets with recorded attribution and compatible mobile texture/mesh budgets.
- Provide believable exterior facades and complete interiors for buildings advertised as enterable.
- Include coherent materials, street furniture, vegetation, traffic signs, street lighting, day/night lighting, weather-ready surfaces, ambient audio, and navigation landmarks.
- Optimize for Android with LODs, occlusion, instancing, texture compression, and measured streaming. Do not trade away city continuity to expose sector seams.

## 6. Implementation sequence and acceptance gates

1. **World audit:** inventory current roads, land meshes, buildings, props, collisions, asset provenance, and existing gameplay hooks. Produce counts and identify placeholder/repeated assets.
2. **Continuous geography blockout:** establish coastline, landmass, bridge alignments, port and airport locations, and a connected road graph. Validate road connectivity automatically.
3. **District production:** replace temporary geometry with varied licensed/original assets; build the districts in the layout above.
4. **Functional landmarks:** wire entrances, interiors, dealerships, hospital, faction bases, stadium, port, airport, and public services to existing backend/gameplay systems.
5. **Gang package:** build five unique HQs and server-authoritative territory capture with persistence and abuse tests.
6. **Mobile optimization:** measure frame time, memory, loading hitches, and thermal behavior on actual Android devices at low/medium settings.
7. **Release gate:** clean Godot import, automated runtime tests, multiplayer tests, signed APK build, install, and on-device smoke test.

A feature is not complete merely because it appears in a catalog, map label, screenshot, or planning document. Completion requires a functioning in-world scene, real interactions, persistence where applicable, automated tests, and device validation where relevant.

## 7. Current repository facts to preserve during rebuild

The existing world implementation currently has eight internal streaming sector identifiers and load/unload radii. These are implementation details, not the desired player-facing world layout. The current world-expansion documentation also records procedural/generated buildings and explicitly states that its visual quality is not yet at OneState/AAA level and that no Android APK/device test was completed. Preserve existing gameplay systems while replacing the disconnected/placeholder presentation in safe, tested increments.

## 8. Non-negotiable user requirements

- Arabic-first UI with correct RTL; English may be optional.
- One continuous, realistic, detailed city; no visible sector-based world.
- City scale and density comparable to the supplied reference, expanded only when mobile performance supports it.
- Airport separated by sea with a long bridge route; port at the opposite waterfront.
- Five genuinely different gang headquarters and square capture territories.
- Functional systems, saved progress, server authority, and verified APK/device readiness; no false completion claims.
