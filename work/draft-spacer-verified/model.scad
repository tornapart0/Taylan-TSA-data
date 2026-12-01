// Spacer with Center Through-Hole
// Dimensions in millimeters.
// Draft assumption: Any dimensions not specified in the request are editable prototype defaults.
// Modeling method: CAD - OpenSCAD User Manual.pdf PDF page 5
// Modeling method: CAD - Text2CAD (NeurIPS 2024).pdf PDF page 2
// Modeling method: CAD - CRAFT parametric OpenSCAD research.pdf PDF page 1
/* [Dimensions in mm] */
feature_1_center = [0, 0, 0];
feature_1_size = [50, 50, 10];
feature_2_center = [0, 0, 0.0];
feature_2_diameter = 10;
feature_2_height = 12.0;
/* [Hidden] */
$fn = 96;
difference() {
translate(feature_1_center) cube(feature_1_size, center=true);
translate(feature_2_center) cylinder(d=feature_2_diameter, h=feature_2_height, center=true);
}
