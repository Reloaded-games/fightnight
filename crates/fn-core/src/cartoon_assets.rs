//! Blender-authored meshes baked to the renderer's vertex format. Embedded in the
//! native executable and WASM so gameplay does not depend on asset network calls.
use crate::mesh::{MeshData, Vertex};
use crate::meshlib::MeshId;

macro_rules! asset {
    ($name:literal) => {
        include_bytes!(concat!("../../../assets/cartoon/meshes/", $name, ".fnmesh")) as &[u8]
    };
}

pub fn mesh(id: MeshId) -> Option<MeshData> {
    use MeshId::*;
    let bytes = match id {
        CharTorso => asset!("CharTorso"),
        CharTrim => asset!("CharTrim"),
        CharPelvis => asset!("CharPelvis"),
        CharHead => asset!("CharHead"),
        Hair1 => asset!("Hair1"),
        Hair2 => asset!("Hair2"),
        Hair3 => asset!("Hair3"),
        CharArmUp => asset!("CharArmUp"),
        CharArmLow => asset!("CharArmLow"),
        CharHand => asset!("CharHand"),
        CharLegUp => asset!("CharLegUp"),
        CharLegLow => asset!("CharLegLow"),
        CharBoot => asset!("CharBoot"),
        CharBackpack => asset!("CharBackpack"),
        WpnPistol => asset!("WpnPistol"),
        WpnSmg => asset!("WpnSmg"),
        WpnAr => asset!("WpnAr"),
        WpnShotgun => asset!("WpnShotgun"),
        WpnSniper => asset!("WpnSniper"),
        WpnRocket => asset!("WpnRocket"),
        Pickaxe => asset!("Pickaxe"),
        AmmoBox => asset!("AmmoBox"),
        ItemShieldMini => asset!("ItemShieldMini"),
        ItemShieldBig => asset!("ItemShieldBig"),
        ItemChug => asset!("ItemChug"),
        ItemMedkit => asset!("ItemMedkit"),
        ItemBandage => asset!("ItemBandage"),
        ChestBase => asset!("ChestBase"),
        ChestLid => asset!("ChestLid"),
        Pine0 => asset!("Pine0"),
        Oak0 => asset!("Oak0"),
        Birch0 => asset!("Birch0"),
        Bush0 => asset!("Bush0"),
        GrassTuft => asset!("GrassTuft"),
        VehicleBody => asset!("VehicleBody"),
        VehicleWheel => asset!("VehicleWheel"),
        VehicleSport => asset!("VehicleSport"),
        Rock0 => asset!("Rock0"),
        Rock1 => asset!("Rock1"),
        Rock2 => asset!("Rock2"),
        Boulder => asset!("Boulder"),
        Stump => asset!("Stump"),
        HayBale => asset!("HayBale"),
        Barrel => asset!("Barrel"),
        Crate => asset!("Crate"),
        CometTorso => asset!("CometTorso"),
        CometTrim => asset!("CometTrim"),
        CometArmUp => asset!("CometArmUp"),
        CometBoot => asset!("CometBoot"),
        CometPack => asset!("CometPack"),
        CometHelmet => asset!("CometHelmet"),
        RivetTorso => asset!("RivetTorso"),
        RivetTrim => asset!("RivetTrim"),
        RivetArmUp => asset!("RivetArmUp"),
        RivetPelvis => asset!("RivetPelvis"),
        RivetShin => asset!("RivetShin"),
        RivetPack => asset!("RivetPack"),
        RivetHelm => asset!("RivetHelm"),
        EchoTorso => asset!("EchoTorso"),
        EchoTrim => asset!("EchoTrim"),
        EchoLegUp => asset!("EchoLegUp"),
        EchoBoot => asset!("EchoBoot"),
        EchoPack => asset!("EchoPack"),
        EchoPhones => asset!("EchoPhones"),
        MirageTorso => asset!("MirageTorso"),
        MirageTrim => asset!("MirageTrim"),
        MirageArmUp => asset!("MirageArmUp"),
        MirageArmLow => asset!("MirageArmLow"),
        MirageBoot => asset!("MirageBoot"),
        MiragePack => asset!("MiragePack"),
        MirageGoggles => asset!("MirageGoggles"),
        AstraTorso => asset!("AstraTorso"),
        AstraTrim => asset!("AstraTrim"),
        AstraArmUp => asset!("AstraArmUp"),
        AstraArmLow => asset!("AstraArmLow"),
        AstraBoot => asset!("AstraBoot"),
        AstraPack => asset!("AstraPack"),
        AstraHelmet => asset!("AstraHelmet"),
        BastionTorso => asset!("BastionTorso"),
        BastionTrim => asset!("BastionTrim"),
        BastionArmUp => asset!("BastionArmUp"),
        BastionArmLow => asset!("BastionArmLow"),
        BastionGreave => asset!("BastionGreave"),
        BastionSabaton => asset!("BastionSabaton"),
        BastionPack => asset!("BastionPack"),
        BastionHelm => asset!("BastionHelm"),
        KageTorso => asset!("KageTorso"),
        KageTrim => asset!("KageTrim"),
        KageWrap => asset!("KageWrap"),
        KageShin => asset!("KageShin"),
        KageTabi => asset!("KageTabi"),
        KageBlade => asset!("KageBlade"),
        KageHood => asset!("KageHood"),
        CorsairCoat => asset!("CorsairCoat"),
        CorsairSash => asset!("CorsairSash"),
        CorsairCuff => asset!("CorsairCuff"),
        CorsairBootTop => asset!("CorsairBootTop"),
        CorsairBoot => asset!("CorsairBoot"),
        CorsairPack => asset!("CorsairPack"),
        CorsairHat => asset!("CorsairHat"),
        EmberCoat => asset!("EmberCoat"),
        EmberTrim => asset!("EmberTrim"),
        EmberArmUp => asset!("EmberArmUp"),
        EmberArmLow => asset!("EmberArmLow"),
        EmberShin => asset!("EmberShin"),
        EmberBoot => asset!("EmberBoot"),
        EmberTank => asset!("EmberTank"),
        EmberHelmet => asset!("EmberHelmet"),
        DustyVest => asset!("DustyVest"),
        DustyBandana => asset!("DustyBandana"),
        DustyBelt => asset!("DustyBelt"),
        DustyBoot => asset!("DustyBoot"),
        DustyBedroll => asset!("DustyBedroll"),
        DustyHat => asset!("DustyHat"),
        CoralSuit => asset!("CoralSuit"),
        CoralTrim => asset!("CoralTrim"),
        CoralArmUp => asset!("CoralArmUp"),
        CoralShin => asset!("CoralShin"),
        CoralBoot => asset!("CoralBoot"),
        CoralTanks => asset!("CoralTanks"),
        CoralMask => asset!("CoralMask"),
        GirderVest => asset!("GirderVest"),
        GirderTrim => asset!("GirderTrim"),
        GirderBelt => asset!("GirderBelt"),
        GirderShin => asset!("GirderShin"),
        GirderBoot => asset!("GirderBoot"),
        GirderPack => asset!("GirderPack"),
        GirderHat => asset!("GirderHat"),
        RoninDo => asset!("RoninDo"),
        RoninTrim => asset!("RoninTrim"),
        RoninSode => asset!("RoninSode"),
        RoninKusazuri => asset!("RoninKusazuri"),
        RoninSuneate => asset!("RoninSuneate"),
        RoninBanner => asset!("RoninBanner"),
        RoninKabuto => asset!("RoninKabuto"),
        VoltJacket => asset!("VoltJacket"),
        VoltTrim => asset!("VoltTrim"),
        VoltArmUp => asset!("VoltArmUp"),
        VoltArmLow => asset!("VoltArmLow"),
        VoltLegUp => asset!("VoltLegUp"),
        VoltBoot => asset!("VoltBoot"),
        VoltPack => asset!("VoltPack"),
        VoltVisor => asset!("VoltVisor"),
        _ => return None,
    };
    Some(decode(bytes))
}

/// The houses and street furniture of `tools/assetgen/map_models.py`. They are merged into the towns' chunk meshes
/// (see `world::buildings::gen_modeled` and `gen_street_prop`), so they are not instanced [`MeshId`]s.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum MapMesh {
    Bungalow,
    Cottage,
    Diner,
    Mailbox,
    Hydrant,
    TrashBin,
    Dumpster,
    PicnicTable,
    Vending,
    BusStop,
    Cone,
    PortaPotty,
    Tires,
    Propane,
    Hoop,
}

pub const MAP_MESHES: [MapMesh; 15] = {
    use MapMesh::*;
    [Bungalow, Cottage, Diner, Mailbox, Hydrant, TrashBin, Dumpster, PicnicTable, Vending, BusStop, Cone, PortaPotty, Tires, Propane, Hoop]
};

/// A map model as baked (its tinted parts still white: alpha 255 takes the main colour, 128 the second; see `world::buildings`).
pub fn map_mesh(m: MapMesh) -> MeshData {
    use MapMesh::*;
    static DECODED: std::sync::OnceLock<Vec<MeshData>> = std::sync::OnceLock::new();
    let all = DECODED.get_or_init(|| {
        MAP_MESHES
            .iter()
            .map(|m| {
                decode(match m {
                    Bungalow => asset!("MapBungalow"),
                    Cottage => asset!("MapCottage"),
                    Diner => asset!("MapDiner"),
                    Mailbox => asset!("MapMailbox"),
                    Hydrant => asset!("MapHydrant"),
                    TrashBin => asset!("MapTrashBin"),
                    Dumpster => asset!("MapDumpster"),
                    PicnicTable => asset!("MapPicnicTable"),
                    Vending => asset!("MapVending"),
                    BusStop => asset!("MapBusStop"),
                    Cone => asset!("MapCone"),
                    PortaPotty => asset!("MapPortaPotty"),
                    Tires => asset!("MapTires"),
                    Propane => asset!("MapPropane"),
                    Hoop => asset!("MapHoop"),
                })
            })
            .collect()
    });
    all[MAP_MESHES.iter().position(|&k| k == m).unwrap()].clone()
}

fn u32_at(bytes: &[u8], offset: usize) -> u32 {
    u32::from_le_bytes(bytes[offset..offset + 4].try_into().unwrap())
}
fn float_at(bytes: &[u8], offset: usize) -> f32 {
    f32::from_bits(u32_at(bytes, offset))
}

fn decode(bytes: &[u8]) -> MeshData {
    assert_eq!(&bytes[..4], b"FNM1", "invalid baked mesh version");
    let nv = u32_at(bytes, 4) as usize;
    let ni = u32_at(bytes, 8) as usize;
    assert_eq!(bytes.len(), 12 + nv * 32 + ni * 4);
    let verts = bytes[12..12 + nv * 32]
        .chunks_exact(32)
        .map(|v| Vertex {
            pos: [float_at(v, 0), float_at(v, 4), float_at(v, 8)],
            nrm: [float_at(v, 12), float_at(v, 16), float_at(v, 20)],
            col: v[24..28].try_into().unwrap(),
            attr: v[28..32].try_into().unwrap(),
        })
        .collect();
    let idx = bytes[12 + nv * 32..]
        .chunks_exact(4)
        .map(|v| u32_at(v, 0))
        .collect();
    MeshData { verts, idx }
}

const MOTION: &[u8] = include_bytes!("../../../assets/cartoon/locomotion.fnmotion");

/// Periodic keyframes shared with the Blender walk/sprint clips. The gameplay
/// rig blends these with crouching, jumping and weapon IK; units are metres/radians.
pub fn locomotion(phase: f32) -> [f32; 6] {
    let count = u32_at(MOTION, 4) as usize;
    let frame = phase.rem_euclid(std::f32::consts::TAU) / std::f32::consts::TAU * count as f32;
    let i = frame.floor() as usize % count;
    let j = (i + 1) % count;
    let t = frame.fract();
    std::array::from_fn(|k| {
        let a = float_at(MOTION, 8 + i * 24 + k * 4);
        let b = float_at(MOTION, 8 + j * 24 + k * 4);
        a + (b - a) * t
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::math::Vec3;
    use crate::meshlib::ALL_IDS;

    #[test]
    fn baked_assets_are_complete_and_valid_for_gpu_upload() {
        let mut count = 0;
        for &id in ALL_IDS {
            let Some(mesh) = mesh(id) else { continue };
            count += 1;
            assert!(!mesh.is_empty() && mesh.verts.len() < 5000, "{id:?}");
            assert_eq!(mesh.idx.len() % 3, 0);
            assert!(mesh.idx.iter().all(|&i| (i as usize) < mesh.verts.len()));
            for v in &mesh.verts {
                assert!(Vec3::from(v.pos).is_finite(), "{id:?}");
                let n = Vec3::from(v.nrm).length();
                assert!((n - 1.0).abs() < 0.001, "{id:?}: normal {n}");
                assert!(v.attr[1] <= crate::mesh::mat::BUILD);
            }
            for tri in mesh.idx.chunks_exact(3) {
                let [a, b, c] =
                    std::array::from_fn::<_, 3, _>(|i| Vec3::from(mesh.verts[tri[i] as usize].pos));
                assert!(
                    (b - a).cross(c - a).length_squared() > 1e-14,
                    "{id:?}: degenerate triangle"
                );
            }
        }
        assert_eq!(count, 143, "an exported mesh was omitted from the runtime");
    }

    #[test]
    fn map_models_are_valid_and_stand_on_the_ground() {
        for m in MAP_MESHES {
            let mesh = map_mesh(m);
            assert!(!mesh.is_empty() && mesh.verts.len() < 5000, "{m:?}: {} verts", mesh.verts.len());
            assert_eq!(mesh.idx.len() % 3, 0);
            assert!(mesh.idx.iter().all(|&i| (i as usize) < mesh.verts.len()));
            for v in &mesh.verts {
                assert!(Vec3::from(v.pos).is_finite(), "{m:?}");
                assert!((Vec3::from(v.nrm).length() - 1.0).abs() < 0.001, "{m:?}");
                assert!(matches!(v.col[3], 0 | 128 | 255), "{m:?}: tint role {}", v.col[3]);
            }
            let bb = mesh.bounds();
            // (a house's foundation reaches as far down as its colliders, for a lot on a slope; furniture stands on the ground)
            let foot = if matches!(m, MapMesh::Bungalow | MapMesh::Cottage | MapMesh::Diner) { -1.6 } else { 0.0 };
            assert!((bb.min.y - foot).abs() < 0.01, "{m:?}: lowest point {}", bb.min.y);
        }
    }

    #[test]
    fn motion_is_finite_periodic_and_has_opposed_strides() {
        assert_eq!(&MOTION[..4], b"FNA1");
        assert_eq!(MOTION.len(), 8 + u32_at(MOTION, 4) as usize * 24);
        for i in 0..128 {
            let phase = i as f32 * 0.05;
            let a = locomotion(phase);
            let b = locomotion(phase + std::f32::consts::TAU);
            assert!(a.iter().all(|v| v.is_finite()));
            for k in 0..6 {
                assert!((a[k] - b[k]).abs() < 0.00001);
            }
        }
        assert!(locomotion(std::f32::consts::FRAC_PI_2)[1] > 0.4);
        assert!(locomotion(-std::f32::consts::FRAC_PI_2)[1] < -0.3);
    }
}
