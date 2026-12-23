//! Small check of two pure-Rust geometry crates: `geo` and `geo-algos`.
//!
//! Reads three blocks from stdin, separated by a line with `--`:
//!     x y      ring A, one vertex per line, in projected metres
//!     --
//!     x y      ring B
//!     --
//!     x y      one test point
//! Prints measures of A, the area of A and B together, and two distances on the globe, as JSON.
//! `smoke_test.py` sends a real polygon and compares the numbers with shapely and pyproj.

use std::io::Read;

use geo::{
    Area, BooleanOps, Centroid, Contains, ConvexHull, Distance, Euclidean, Geodesic, Haversine,
    Length, LineString, Point, Polygon, Simplify,
};

fn coords(text: &str) -> Vec<(f64, f64)> {
    text.lines()
        .filter_map(|line| {
            let mut it = line.split_whitespace().map(str::parse::<f64>);
            match (it.next(), it.next()) {
                (Some(Ok(x)), Some(Ok(y))) => Some((x, y)),
                _ => None,
            }
        })
        .collect()
}

fn main() {
    let mut input = String::new();
    std::io::stdin()
        .read_to_string(&mut input)
        .expect("cannot read stdin");
    let blocks: Vec<&str> = input.split("--").collect();
    assert!(blocks.len() >= 3, "expected: ring A, --, ring B, --, one point");
    let ring_a = coords(blocks[0]);
    let ring_b = coords(blocks[1]);
    let p = *coords(blocks[2]).first().expect("no test point given");
    assert!(ring_a.len() >= 3 && ring_b.len() >= 3, "a ring needs 3 vertices or more");

    // `Polygon::new` closes a ring that is left open.
    let a = Polygon::new(LineString::from(ring_a.clone()), vec![]);
    let b = Polygon::new(LineString::from(ring_b), vec![]);
    let point = Point::new(p.0, p.1);

    let centroid = a.centroid().expect("ring A is empty");
    let hull = a.convex_hull();
    let overlap = a.intersection(&b);
    let simple = a.exterior().simplify(100.0); // Douglas-Peucker on the outline, 100 m tolerance

    // geo-algos: point in polygon written from scratch, as a second opinion.
    let ring: Vec<geo_algos::Point> = ring_a
        .iter()
        .map(|&(x, y)| geo_algos::Point::new(x, y))
        .collect();
    let inside_algos =
        geo_algos::Polygon::without_holes(ring).contains(geo_algos::Point::new(p.0, p.1));

    // Distances on the globe, Skardu to Gilgit (longitude, latitude in degrees).
    let (skardu, gilgit) = ((75.6333, 35.2971), (74.3144, 35.9208));
    let pt = |c: (f64, f64)| Point::new(c.0, c.1);
    let ll = |c: (f64, f64)| geo_algos::LonLat::new(c.0, c.1);
    let geodesic_m = Geodesic.distance(pt(skardu), pt(gilgit));
    let haversine_m = Haversine.distance(pt(skardu), pt(gilgit));
    let vincenty_m = geo_algos::vincenty_inverse(ll(skardu), ll(gilgit))
        .expect("Vincenty did not converge")
        .distance_m;
    let haversine_algos_m = geo_algos::haversine(ll(skardu), ll(gilgit));

    println!("{{");
    println!("  \"vertices\": {},", a.exterior().0.len());
    println!("  \"area_m2\": {:.3},", a.unsigned_area());
    println!("  \"perimeter_m\": {:.3},", Euclidean.length(a.exterior()));
    println!("  \"centroid\": [{:.3}, {:.3}],", centroid.x(), centroid.y());
    println!("  \"hull_area_m2\": {:.3},", hull.unsigned_area());
    println!("  \"overlap_area_m2\": {:.3},", overlap.unsigned_area());
    println!("  \"simplified_vertices\": {},", simple.0.len());
    println!("  \"simplified_length_m\": {:.3},", Euclidean.length(&simple));
    println!("  \"point_inside_geo\": {},", a.contains(&point));
    println!("  \"point_inside_geo_algos\": {},", inside_algos);
    println!("  \"geodesic_m_geo\": {:.4},", geodesic_m);
    println!("  \"haversine_m_geo\": {:.4},", haversine_m);
    println!("  \"vincenty_m_geo_algos\": {:.4},", vincenty_m);
    println!("  \"haversine_m_geo_algos\": {:.4}", haversine_algos_m);
    println!("}}");
}
