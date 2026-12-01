// Pico waterwheel rotor | simplified paper-based CAD
// Dimensions in millimeters.
// Draft assumption: The paper reports C-shaped blades for the experimental rotor. This draft uses straight paddles with the reported blade envelope.
// Draft assumption: The 7 mm side plates are modeling assumptions. The rotor model excludes the frame, gearing, and shaft hardware.
// Draft assumption: Rotor-only concept for an off-grid project. The generator, drivetrain, mounting loads, and electrical system need separate design inputs.
// Dimension evidence: Design and Parametric Optimization of the High-Speed Pico Waterwheel for Rural Electrification of Pakistan.pdf PDF page 5
// Modeling method: CAD - OpenSCAD User Manual.pdf PDF page 5
// Modeling method: CAD - Text2CAD (NeurIPS 2024).pdf PDF page 2
// Modeling method: CAD - CRAFT parametric OpenSCAD research.pdf PDF page 1
/* [Dimensions in mm] */
feature_1_center = [0, 0, -302.25];
feature_1_diameter = 546;
feature_1_height = 7;
feature_2_center = [0, 0, 302.25];
feature_2_diameter = 546;
feature_2_height = 7;
feature_3_center = [222.1, 0, 0];
feature_3_size = [101.6, 10, 600];
feature_3_count = 15;
feature_4_center = [0, 0, 0.0];
feature_4_diameter = 25;
feature_4_height = 613.5;
/* [Hidden] */
$fn = 96;
difference() {
union() {
union() {
translate(feature_1_center) cylinder(d=feature_1_diameter, h=feature_1_height, center=true);
translate(feature_2_center) cylinder(d=feature_2_diameter, h=feature_2_height, center=true);
}
for (i = [0:feature_3_count-1]) rotate([0,0,i*360/feature_3_count]) translate(feature_3_center) cube(feature_3_size, center=true);
}
translate(feature_4_center) cylinder(d=feature_4_diameter, h=feature_4_height, center=true);
}
