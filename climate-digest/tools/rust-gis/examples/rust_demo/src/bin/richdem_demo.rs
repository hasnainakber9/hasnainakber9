//! Small check of the `richdem` crate, a pure-Rust port of RichDEM. It reads no file.
//!
//! Makes a 256 x 256 synthetic terrain, fills its depressions, then runs D8 flow accumulation
//! and slope. Prints a few numbers as JSON. For real elevation files use the `richdem-rs`
//! Python package or the crate's default features (they add GeoTIFF reading).

use richdem::{
    fill_depressions_epsilon, flow_accumulation_by_method, generate_perlin_terrain,
    has_depressions, terrain_attribute, Array2D, FlowAccumMethod, TerrainAttr, Topology,
};

fn main() -> richdem::Result<()> {
    let size = 256;
    let raw = generate_perlin_terrain(size, 42);
    let mut dem = raw.clone();

    let pits_before = has_depressions(&dem, Topology::D8);
    // The small downhill gradient ("epsilon") lets water cross the filled areas.
    fill_depressions_epsilon(&mut dem, Topology::D8)?;
    let pits_after = has_depressions(&dem, Topology::D8);

    let mut raised = 0usize;
    let mut max_raise = 0.0f64;
    for (before, after) in raw.data().iter().zip(dem.data()) {
        if after > before {
            raised += 1;
            max_raise = max_raise.max(after - before);
        }
    }

    // Each cell starts with 1, so the result counts upstream cells, the cell itself included.
    let mut accum = Array2D::make_from_template(&dem, 1.0f64);
    flow_accumulation_by_method(&dem, &mut accum, FlowAccumMethod::D8, None)?;
    let slope = terrain_attribute(&dem, TerrainAttr::SlopeDegrees, 1.0);

    let accum_min = accum.data().iter().cloned().fold(f64::INFINITY, f64::min);
    let accum_max = accum.data().iter().cloned().fold(f64::NEG_INFINITY, f64::max);
    let slope_max = slope.data().iter().cloned().fold(f32::NEG_INFINITY, f32::max);

    println!("{{");
    println!("  \"richdem_version\": \"{}\",", richdem::VERSION);
    println!("  \"cells\": {},", size * size);
    println!("  \"depressions_before_fill\": {},", pits_before);
    println!("  \"depressions_after_fill\": {},", pits_after);
    println!("  \"cells_raised\": {},", raised);
    println!("  \"max_raise\": {:.6},", max_raise);
    println!("  \"flow_accum_min\": {:.1},", accum_min);
    println!("  \"flow_accum_max\": {:.1},", accum_max);
    println!("  \"slope_max_deg\": {:.3}", slope_max);
    println!("}}");
    Ok(())
}
