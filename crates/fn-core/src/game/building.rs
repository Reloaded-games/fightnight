//! Build-mode actions for any actor: toggling build mode, selecting pieces and
//! materials, placing, and the placement preview for the HUD.

use super::actor::*;
use super::env::Env;
use super::events::*;
use super::intent::Intent;
use super::items::*;
use super::pieces::*;
use super::*;

pub const PLACE_COOLDOWN: f32 = 0.11;
/// Looking up past this (radians) builds on the storey above, looking down past [`LOOK_DOWN`] on the one below.
pub const LOOK_UP: f32 = 0.7;
pub const LOOK_DOWN: f32 = -0.9;
/// A ramp is looked up along while climbing it, so only a much steeper look sends one a storey up.
pub const LOOK_UP_RAMP: f32 = 1.0;
/// A structure that lost its footing comes down piece by piece: the first goes after this long, the ones further from
/// the break later (seconds per metre), all within [`COLLAPSE_MAX`].
pub const COLLAPSE_DELAY: f32 = 0.18;
pub const COLLAPSE_SPREAD: f32 = 0.06;
pub const COLLAPSE_MAX: f32 = 1.6;

/// How many storeys up or down from where they stand a person's piece goes, by where they look.
pub fn aim_level_shift(kind: PieceKind, pitch: f32) -> i32 {
    match kind {
        PieceKind::Wall | PieceKind::Floor if pitch > LOOK_UP => 1,
        PieceKind::Ramp if pitch > LOOK_UP_RAMP => 1,
        PieceKind::Wall | PieceKind::Floor if pitch < LOOK_DOWN => -1,
        _ => 0,
    }
}

impl Game {
    pub fn handle_building(&mut self, i: usize, it: &Intent) {
        if !self.cfg.mode.can_build() {
            self.actors[i].build_mode = false;
            return;
        }
        {
            let a = &mut self.actors[i];
            if it.toggle_build {
                a.build_mode = !a.build_mode;
                a.ads = false;
                if a.build_mode {
                    a.action = Action::None;
                }
            }
            if let Some(p) = it.piece {
                a.build_piece = p;
                if !a.build_mode {
                    a.build_mode = true;
                    a.action = Action::None;
                }
            }
            if it.cycle_mat {
                let m = Mat::ALL[(a.build_mat.index() + 1) % 3];
                a.build_mat = m;
            }
        }
        let a = &self.actors[i];
        if a.build_mode && (it.place || it.fire) && a.fire_cd <= 0.0 && a.mode == MoveMode::Ground {
            self.place_piece(i);
        }
    }

    /// Where the actor's next piece would go.
    pub fn plan_for(&self, i: usize) -> Placement {
        let a = &self.actors[i];
        let env = Env::new(&self.world, &self.pieces.grid);
        let (level, _) = standing_level(&self.pieces, &env, a.pos);
        // a person builds where they look: up for the storey above, down for the one below (the bots plan theirs level)
        let level = if a.human { (level + aim_level_shift(a.build_piece, a.pitch)).max(0) } else { level };
        plan_piece(&self.pieces, &env, a.build_piece, a.pos, a.yaw, level, None)
    }

    /// A piece that filled `gone` is no more: whatever it alone was holding up starts to come down.
    pub fn start_collapse(&mut self, gone: &Aabb) {
        let env = Env::new(&self.world, &self.pieces.grid);
        let from = gone.center();
        let mut count = 0;
        let mut middle = Vec3::ZERO;
        for id in orphans(&self.pieces, &env, gone) {
            let Some(p) = self.pieces.get(id) else { continue };
            if self.collapsing.iter().any(|c| c.0 == p.key) {
                continue;
            }
            let at = crate::game::combat::shape_center(p);
            let wait = (COLLAPSE_DELAY + COLLAPSE_SPREAD * at.distance(from)).min(COLLAPSE_MAX);
            self.collapsing.push((p.key, wait));
            middle += at;
            count += 1;
        }
        if count > 0 {
            let pos = middle / count as f32;
            self.events.push(Event::Collapse { pos, count });
        }
    }

    /// Let the pieces whose time has come fall (unless somebody propped the structure up again meanwhile).
    pub fn update_collapse(&mut self, dt: f32) {
        if self.collapsing.is_empty() {
            return;
        }
        for c in &mut self.collapsing {
            c.1 -= dt;
        }
        let due: Vec<PieceKey> = self.collapsing.iter().filter(|c| c.1 <= 0.0).map(|c| c.0).collect();
        self.collapsing.retain(|c| c.1 > 0.0);
        for key in due {
            let Some(p) = self.pieces.at(&key).cloned() else { continue };
            let bb = shape_of_footed(&p.key, p.base_y, p.footing).aabb();
            // still hanging? (a wall put under it in time saves it, and what stands on it)
            let hangs = {
                let env = Env::new(&self.world, &self.pieces.grid);
                orphans(&self.pieces, &env, &bb).contains(&p.id)
            };
            if !hangs {
                continue;
            }
            self.pieces.remove(p.id);
            self.events.push(Event::PieceDestroyed { pos: bb.center(), mat: p.mat });
            // anything built onto it since it started to go follows it down
            self.start_collapse(&bb);
        }
    }

    pub fn place_piece(&mut self, i: usize) -> bool {
        if !self.cfg.mode.can_build() { return false; }
        let (mat, kind) = (self.actors[i].build_mat, self.actors[i].build_piece);
        let cost = kind.cost();
        if self.actors[i].inv.mats[mat.index()] < cost {
            if self.actors[i].human {
                self.toast_to(i, format!("Not enough {}", mat.name().to_lowercase()), 1.5, 3);
            }
            self.actors[i].fire_cd = 0.3;
            return false;
        }
        let plan = self.plan_for(i);
        if !plan.valid {
            self.actors[i].fire_cd = 0.12;
            return false;
        }
        let footing = footing_for(&plan.key, plan.base_y, &Env::new(&self.world, &self.pieces.grid));
        self.pieces.insert_footed(plan.key, mat, plan.base_y, i, footing);
        let a = &mut self.actors[i];
        a.inv.mats[mat.index()] -= cost;
        a.built += 1;
        a.fire_cd = PLACE_COOLDOWN;
        a.anim.build = 1.0;
        let pos = shape_of(&plan.key, plan.base_y).aabb().center();
        self.events.push(Event::Built { actor: i, pos, piece: kind, mat });
        self.events.push(Event::Noise { pos, radius: 22.0, source: i });
        true
    }

    /// Refresh HUD-facing previews (called once per frame).
    pub fn update_previews(&mut self) {
        let me = self.local;
        let p = &self.actors[me];
        self.placement_preview = if self.cfg.mode.can_build() && p.alive && p.build_mode && p.mode == MoveMode::Ground { Some(self.plan_for(me)) } else { None };
        self.interact_target = if p.alive && matches!(p.mode, MoveMode::Ground | MoveMode::Swim) { self.find_target(me) } else { None };
    }
}

#[cfg(test)]
mod tests {
    use super::super::testutil::{free_spot, game};
    use super::*;

    #[test]
    fn zero_build_rejects_human_and_bot_build_commands_even_with_materials() {
        let mut g = game(1, true);
        g.cfg.mode = GameMode::ZeroBuild;
        let spot = free_spot(&g);
        for i in 0..g.actors.len() {
            g.actors[i].pos = spot;
            g.actors[i].mode = MoveMode::Ground;
            g.actors[i].on_ground = true;
            g.actors[i].inv.mats = [999; 3];
            g.actors[i].build_mode = true; // stale state / a malicious remote command
            g.handle_building(i, &Intent { toggle_build: true, piece: Some(PieceKind::Wall), place: true, fire: true, ..Default::default() });
            assert!(!g.actors[i].build_mode);
            assert!(!g.place_piece(i), "direct placement must obey the host's mode too");
        }
        g.update_previews();
        assert_eq!(g.pieces.count(), 0);
        assert!(g.placement_preview.is_none());
        assert!(!g.events.iter().any(|e| matches!(e, Event::Built { .. })));
    }

    #[test]
    fn lego_mode_keeps_construction_and_material_costs() {
        let mut g = game(1, true);
        g.cfg.mode = GameMode::Lego;
        let spot = free_spot(&g);
        g.actors[PLAYER].pos = spot;
        g.actors[PLAYER].mode = MoveMode::Ground;
        g.actors[PLAYER].on_ground = true;
        g.actors[PLAYER].yaw = 0.0;
        let before = g.actors[PLAYER].inv.mats[0];
        assert!(g.place_piece(PLAYER));
        assert_eq!(g.pieces.count(), 1);
        assert_eq!(g.actors[PLAYER].inv.mats[0], before - g.actors[PLAYER].build_piece.cost());
    }

    #[test]
    fn building_costs_materials_and_places_a_wall_that_blocks() {
        let mut g = game(1, true);
        let spot = free_spot(&g);
        g.actors[PLAYER].pos = spot;
        g.actors[PLAYER].mode = MoveMode::Ground;
        g.actors[PLAYER].on_ground = true;
        g.actors[PLAYER].yaw = 0.0;
        let wood0 = g.actors[PLAYER].inv.mats[0];
        g.update(1.0 / 60.0, &PlayerInput { piece: Some(PieceKind::Wall), ..Default::default() });
        assert!(g.actors[PLAYER].build_mode);
        assert!(g.placement_preview.is_some_and(|p| p.valid));
        g.update(1.0 / 60.0, &PlayerInput { place: true, ..Default::default() });
        assert_eq!(g.pieces.count(), 1);
        assert_eq!(g.actors[PLAYER].inv.mats[0], wood0 - 10);
        assert!(g.events.iter().any(|e| matches!(e, Event::Built { piece: PieceKind::Wall, .. })));
        // walking into it is blocked: face -Z and run
        g.actors[PLAYER].yaw = 0.0;
        for _ in 0..180 {
            g.update(1.0 / 60.0, &PlayerInput { move_axis: Vec2::new(0.0, 1.0), ..Default::default() });
        }
        let wall = g.pieces.iter().next().unwrap();
        let wall_z = pieces::shape_of(&wall.key, wall.base_y).aabb().center().z;
        assert!(g.actors[PLAYER].pos.z > wall_z - 0.0, "the player cannot walk through the wall (z {} vs wall {wall_z})", g.actors[PLAYER].pos.z);
    }

    #[test]
    fn walls_and_floors_on_a_slope_reach_down_to_the_ground_so_nothing_passes_underneath() {
        // a structure sits on the highest ground under its footprint: on a hillside the downhill end of a wall used to
        // stand a metre or two clear of the terrain, and actors and bullets went straight under it
        let mut g = game(1, true);
        fn lowest_under(g: &Game, key: &PieceKey) -> (f32, Vec2) {
            let (cx, cz) = (key.x as f32 * TILE, key.z as f32 * TILE);
            let mut best = (f32::MAX, Vec2::ZERO);
            for a in 0..=8 {
                for b in 0..=if key.kind == PieceKind::Floor { 8 } else { 0 } {
                    let u = a as f32 / 8.0 * TILE;
                    let (x, z) = match (key.kind, key.dir) {
                        (PieceKind::Wall, 0) => (cx + u, cz),
                        (PieceKind::Wall, _) => (cx, cz + u),
                        _ => (cx + u, cz + b as f32 / 8.0 * TILE),
                    };
                    let h = g.world.hm.height_at(x, z);
                    if h < best.0 {
                        best = (h, Vec2::new(x, z));
                    }
                }
            }
            best
        }
        // hillside cells where a valid wall's base is far above its lowest ground
        let mut cases = vec![];
        'scan: for gz in -85..85 {
            for gx in -85..85 {
                let centre = Vec3::new((gx as f32 + 0.5) * TILE, 0.0, (gz as f32 + 0.5) * TILE);
                for yaw in [0.0, yaw_of(Vec2::new(-1.0, 0.0))] {
                    let pl = plan_piece(&g.pieces, &g.env(), PieceKind::Wall, centre, yaw, 0, None);
                    if !pl.valid {
                        continue;
                    }
                    let (low, at) = lowest_under(&g, &pl.key);
                    if pl.base_y - low > 1.4 && low > 1.0 && cases.len() < 4 && cases.iter().all(|c: &(Vec3, f32, PieceKey, f32, Vec2)| c.0.distance(centre) > 60.0) {
                        cases.push((centre, yaw, pl.key, low, at));
                        if cases.len() == 4 {
                            break 'scan;
                        }
                    }
                }
            }
        }
        assert!(cases.len() >= 3, "the island must have hillsides to test on ({} found)", cases.len());
        for (centre, yaw, key, low, at) in cases {
            let h = g.world.hm.height_at(centre.x, centre.z);
            let a = &mut g.actors[PLAYER];
            a.pos = Vec3::new(centre.x, h, centre.z);
            a.yaw = yaw;
            a.build_piece = PieceKind::Wall;
            a.inv.mats = [999; 3];
            a.fire_cd = 0.0;
            assert!(g.place_piece(PLAYER), "placing at {centre:?}");
            let piece = g.pieces.at(&key).expect("the wall was placed").clone();
            let bb = g.pieces.grid.get(piece.collider).unwrap().shape.aabb();
            assert!(bb.min.y <= low + 0.05, "the wall's body starts {:.2} m above its lowest ground ({key:?})", bb.min.y - low);
            assert!(piece.footing > 1.0, "a footing under the wall: {}", piece.footing);
            // a ray across the wall at knee height above its lowest ground must hit something solid
            // (a little inside the wall's end, where the lowest ground is)
            let (o, d) = if key.dir == 0 {
                (Vec3::new(at.x.clamp(bb.min.x + 0.3, bb.max.x - 0.3), low + 0.4, bb.min.z - 2.0), Vec3::Z)
            } else {
                (Vec3::new(bb.min.x - 2.0, low + 0.4, at.y.clamp(bb.min.z + 0.3, bb.max.z - 0.3)), Vec3::X)
            };
            let hit = g.env().probe(o, d, 4.5);
            assert!(hit.is_some_and(|h| matches!(h.tag, Some(crate::world::collision::Tag::Piece(_)))), "a shot at knee height goes under the wall ({key:?}, ground {low:.2}): {hit:?} from {o:?}, wall {bb:?}");
        }
        // floors reach down too
        let env = g.env();
        let mut floors = 0;
        for gz in -60..60 {
            for gx in -60..60 {
                let key = PieceKey { kind: PieceKind::Floor, x: gx, z: gz, level: 0, dir: 0 };
                let base = structure_base(&g.pieces, &env, gx, gz);
                let foot = footing_for(&key, base, &env);
                let (low, _) = lowest_under(&g, &key);
                let body = shape_of_footed(&key, base, foot).aabb();
                assert!(body.min.y <= low - THICK + 0.05 || body.min.y <= low + 0.05, "floor at ({gx},{gz}): body from {:.2}, lowest ground {low:.2}", body.min.y);
                floors += (foot > 0.5) as i32;
            }
        }
        assert!(floors > 100, "{floors} floors on slopes were checked");
    }

    #[test]
    fn out_of_materials_blocks_building() {
        let mut g = game(1, true);
        let spot = free_spot(&g);
        g.actors[PLAYER].pos = spot;
        g.actors[PLAYER].mode = MoveMode::Ground;
        g.actors[PLAYER].on_ground = true;
        g.actors[PLAYER].inv.mats = [5, 0, 0];
        g.update(1.0 / 60.0, &PlayerInput { piece: Some(PieceKind::Floor), place: true, ..Default::default() });
        g.update(1.0 / 60.0, &PlayerInput { place: true, ..Default::default() });
        assert_eq!(g.pieces.count(), 0);
        assert!(g.toast.iter().any(|t| t.0.contains("Not enough")));
    }

    #[test]
    fn ramp_rushing_climbs_into_the_air() {
        let mut g = game(1, true);
        let spot = free_spot(&g);
        g.actors[PLAYER].pos = spot;
        g.actors[PLAYER].mode = MoveMode::Ground;
        g.actors[PLAYER].on_ground = true;
        g.actors[PLAYER].yaw = 0.0;
        g.actors[PLAYER].inv.mats = [500, 0, 0];
        let y0 = spot.y;
        // enter build mode with ramps selected, then alternate: place a ramp, run forward and jump
        g.update(1.0 / 60.0, &PlayerInput { piece: Some(PieceKind::Ramp), ..Default::default() });
        let mut climbed = 0.0f32;
        for _ in 0..900 {
            // hold forward and the build button: every free tile ahead gets a ramp
            g.update(1.0 / 60.0, &PlayerInput { move_axis: Vec2::new(0.0, 1.0), place: true, ..Default::default() });
            climbed = climbed.max(g.actors[PLAYER].pos.y - y0);
            if climbed > 3.0 * LEVEL_H {
                break;
            }
        }
        assert!(climbed > 2.0 * LEVEL_H, "ramp rush should climb at least two levels: {climbed}");
        assert!(g.pieces.count() >= 3);
    }

    /// The player standing on a free cell, facing -Z, with materials to spare.
    fn builder() -> (Game, Vec3) {
        let mut g = game(1, true);
        let spot = free_spot(&g);
        let a = &mut g.actors[PLAYER];
        a.pos = spot;
        a.mode = MoveMode::Ground;
        a.on_ground = true;
        a.yaw = 0.0;
        a.pitch = 0.0;
        a.inv.mats = [500, 500, 500];
        a.build_mode = true;
        (g, spot)
    }

    #[test]
    fn a_person_builds_on_the_storey_they_look_at_and_a_bot_builds_level() {
        assert_eq!(aim_level_shift(PieceKind::Wall, 0.0), 0);
        assert_eq!(aim_level_shift(PieceKind::Wall, LOOK_UP + 0.05), 1);
        assert_eq!(aim_level_shift(PieceKind::Floor, LOOK_UP + 0.05), 1);
        assert_eq!(aim_level_shift(PieceKind::Wall, LOOK_DOWN - 0.05), -1);
        // running up a ramp one looks up along it: that must go on laying the next ramp, not one a storey higher
        assert_eq!(aim_level_shift(PieceKind::Ramp, 0.75), 0);
        assert_eq!(aim_level_shift(PieceKind::Ramp, LOOK_UP_RAMP + 0.05), 1);
        assert_eq!(aim_level_shift(PieceKind::Roof, 1.2), 0);

        let (mut g, _) = builder();
        // straight ahead: the wall in front, on the ground
        g.actors[PLAYER].build_piece = PieceKind::Wall;
        assert!(g.place_piece(PLAYER));
        let low = g.pieces.iter().next().unwrap().key;
        assert_eq!(low.level, 0);
        // looking up: the same edge, one storey up, standing on the wall below
        g.actors[PLAYER].pitch = LOOK_UP + 0.1;
        let plan = g.plan_for(PLAYER);
        assert!(plan.valid);
        assert_eq!(plan.key, PieceKey { level: 1, ..low });
        g.update_previews();
        assert_eq!(g.placement_preview.map(|p| p.key), Some(plan.key), "the ghost shows where it will go");
        assert!(g.place_piece(PLAYER));
        assert_eq!(g.pieces.count(), 2);
        // a floor with the same look is the ceiling overhead
        g.actors[PLAYER].build_piece = PieceKind::Floor;
        let plan = g.plan_for(PLAYER);
        assert!(plan.valid && plan.key.level == 1 && plan.key.kind == PieceKind::Floor, "{plan:?}");
        // down again from the ground is still the ground (nothing is built underground)
        g.actors[PLAYER].pitch = LOOK_DOWN - 0.2;
        assert_eq!(g.plan_for(PLAYER).key.level, 0);
        // a bot with its head up (aiming at somebody on a hill) still builds its cover where it stands
        let spot = g.actors[PLAYER].pos;
        let b = &mut g.actors[1];
        b.pos = spot + Vec3::new(TILE * 3.0, 0.0, 0.0);
        b.pos.y = g.world.hm.height_at(b.pos.x, b.pos.z);
        b.mode = MoveMode::Ground;
        b.on_ground = true;
        b.yaw = 0.0;
        b.pitch = LOOK_UP + 0.3;
        b.build_piece = PieceKind::Wall;
        assert_eq!(g.plan_for(1).key.level, 0);
    }

    /// A wall on the ground in front of the player, more on top of it up to `storeys` high and a floor on top of
    /// those, beside a floor on the ground. Returns the ids: (ground wall, the wall above it, top floor, ground floor).
    fn tower_of(g: &mut Game, spot: Vec3, storeys: i32) -> (u32, u32, u32, u32) {
        let (cx, cz) = cell_of(spot);
        let base = structure_base(&g.pieces, &g.env(), cx, cz);
        let put = |g: &mut Game, kind, level| {
            let key = PieceKey { kind, x: cx, z: cz, level, dir: 0 };
            let foot = footing_for(&key, base, &g.env());
            g.pieces.insert_footed(key, Mat::Wood, base, PLAYER, foot)
        };
        let ground_floor = put(g, PieceKind::Floor, 0);
        let wall = put(g, PieceKind::Wall, 0);
        let upper = put(g, PieceKind::Wall, 1);
        for level in 2..storeys {
            put(g, PieceKind::Wall, level);
        }
        let top = put(g, PieceKind::Floor, storeys);
        (wall, upper, top, ground_floor)
    }

    fn tower(g: &mut Game, spot: Vec3) -> (u32, u32, u32, u32) {
        tower_of(g, spot, 2)
    }

    fn settle(g: &mut Game, secs: f32) -> Vec<Event> {
        let mut seen = vec![];
        for _ in 0..(secs * 60.0) as usize {
            g.update(1.0 / 60.0, &PlayerInput::default());
            seen.extend(g.events.iter().cloned());
        }
        seen
    }

    #[test]
    fn what_a_broken_piece_was_holding_up_comes_down_after_it() {
        let (mut g, spot) = builder();
        g.actors[PLAYER].build_mode = false;
        let (wall, upper, top, ground_floor) = tower(&mut g, spot);
        // everything stands while the wall at the bottom does
        assert!(orphans(&g.pieces, &g.env(), &Aabb::new(spot + Vec3::splat(500.0), spot + Vec3::splat(501.0))).is_empty());
        let seen = settle(&mut g, 0.5);
        assert_eq!(g.pieces.count(), 4);
        assert!(!seen.iter().any(|e| matches!(e, Event::Collapse { .. } | Event::PieceDestroyed { .. })));
        // knock out the wall on the ground: the wall and the floor above it have nothing under them
        g.events.clear();
        g.damage_piece(wall, 10_000.0, Some(PLAYER));
        assert!(g.events.iter().any(|e| matches!(e, Event::Collapse { count: 2, .. })), "{:?}", g.events);
        assert_eq!(g.pieces.count(), 3, "they hang on for a moment");
        assert_eq!(g.collapsing.len(), 2);
        let seen = settle(&mut g, COLLAPSE_MAX + 0.5);
        assert!(g.pieces.get(upper).is_none() && g.pieces.get(top).is_none(), "the hanging pieces fell");
        assert!(g.pieces.get(ground_floor).is_some(), "the floor on the ground is still there");
        assert_eq!(g.pieces.count(), 1);
        assert_eq!(seen.iter().filter(|e| matches!(e, Event::PieceDestroyed { .. })).count(), 2, "each goes with its own crash");
        assert!(g.collapsing.is_empty());
    }

    #[test]
    fn a_structure_propped_up_in_time_stays_and_one_on_the_ground_never_falls() {
        let (mut g, spot) = builder();
        g.actors[PLAYER].build_mode = false;
        let (wall, upper, top, _) = tower(&mut g, spot);
        let key = g.pieces.get(wall).unwrap().key;
        let base = g.pieces.get(wall).unwrap().base_y;
        g.damage_piece(wall, 10_000.0, Some(PLAYER));
        assert_eq!(g.collapsing.len(), 2);
        // a new wall goes in under it before it lets go
        settle(&mut g, COLLAPSE_DELAY * 0.5);
        g.pieces.insert(key, Mat::Stone, base, PLAYER);
        let seen = settle(&mut g, COLLAPSE_MAX + 0.5);
        assert!(g.pieces.get(upper).is_some() && g.pieces.get(top).is_some(), "saved");
        assert!(!seen.iter().any(|e| matches!(e, Event::PieceDestroyed { .. })));
        assert!(g.collapsing.is_empty());
        // two walls side by side on the ground: breaking one leaves the other standing on its own feet
        let (cx, cz) = cell_of(spot);
        let other = PieceKey { kind: PieceKind::Wall, x: cx + 1, z: cz, level: 0, dir: 0 };
        let other_id = g.pieces.insert(other, Mat::Wood, base, PLAYER);
        g.events.clear();
        let again = g.pieces.at(&key).unwrap().id;
        g.damage_piece(again, 10_000.0, Some(PLAYER));
        let seen = settle(&mut g, COLLAPSE_MAX + 0.5);
        assert!(g.pieces.get(other_id).is_some(), "a wall standing on the ground needs nobody");
        // ...but the two storeys over the broken one have gone this time
        assert!(g.pieces.get(upper).is_none() && g.pieces.get(top).is_none());
        assert_eq!(seen.iter().filter(|e| matches!(e, Event::Collapse { .. })).count(), 0, "(the collapse was announced the moment the wall broke)");
    }

    #[test]
    fn someone_standing_on_a_floor_that_collapses_falls_with_it() {
        let (mut g, spot) = builder();
        g.actors[PLAYER].build_mode = false;
        let (wall, _, top, _) = tower_of(&mut g, spot, 3);
        let floor = shape_of(&g.pieces.get(top).unwrap().key, g.pieces.get(top).unwrap().base_y).aabb();
        let a = &mut g.actors[PLAYER];
        a.pos = Vec3::new(floor.center().x, floor.max.y, floor.center().z);
        a.peak_y = a.pos.y;
        settle(&mut g, 0.2);
        assert!(g.actors[PLAYER].on_ground && (g.actors[PLAYER].pos.y - floor.max.y).abs() < 0.05, "standing three storeys up");
        g.damage_piece(wall, 10_000.0, None);
        settle(&mut g, COLLAPSE_MAX + 2.0);
        let a = &g.actors[PLAYER];
        assert!(a.pos.y < floor.max.y - LEVEL_H, "down with the floor: {:?}", a.pos);
        assert!(a.hp < 100.0, "a fall from three storeys hurts: {}", a.hp);
    }
}
