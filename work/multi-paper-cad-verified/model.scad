// Bench Coupon Model
// Dimensions in millimeters.
// Draft assumption: The hole is centered on the 60x30x5 block, meaning its center is at (0, 0, 0) relative to the block’s center.
// Draft assumption: The hole is a vertical through-hole, so it extends from top to bottom of the block (5mm depth).
// Dimension evidence: Bench Coupon Body Study.pdf PDF page 1
// Dimension evidence: Bench Coupon Bore Study.pdf PDF page 1
// Modeling method: CAD - OpenSCAD User Manual.pdf PDF page 5
// Modeling method: CAD - Text2CAD (NeurIPS 2024).pdf PDF page 2
// Modeling method: CAD - CRAFT parametric OpenSCAD research.pdf PDF page 1
/* [Dimensions in mm] */
feature_1_center = [0, 0, 0];
feature_1_size = [60, 30, 5];
feature_2_center = [0, 0, 0.0];
feature_2_diameter = 8;
feature_2_height = 7.0;
/* [Hidden] */
$fn = 96;
difference() {
translate(feature_1_center) cube(feature_1_size, center=true);
translate(feature_2_center) cylinder(d=feature_2_diameter, h=feature_2_height, center=true);
}
