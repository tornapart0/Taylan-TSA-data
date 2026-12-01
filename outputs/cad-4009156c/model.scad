// Pico waterwheel rotor | simplified paper-based CAD
// Dimensions in millimeters.
// Draft assumption: Concept draft. Check all dimensions against the intended fit before use.
// Draft assumption: The paper reports C-shaped blades for the experimental rotor. This draft uses straight paddles with the reported blade envelope.
// Draft assumption: The 7 mm side plates are modeling assumptions. The rotor model excludes the frame, gearing, and shaft hardware.
// Draft assumption: Diameter estimate: (500 + 546) / 2 = 523 mm, from two undershot examples on PDF pages 3 and 5. Overall width 585.74 mm is scaled from the 546 mm prototype. Blade count and 25 mm bore are carried over from Table 2.
// Draft assumption: Rotor-only concept for an off-grid project. The generator, drivetrain, mounting loads, and electrical system need separate design inputs.
// Design reference; estimated dimensions listed separately: Design and Parametric Optimization of the High-Speed Pico Waterwheel for Rural Electrification of Pakistan.pdf PDF page 5
// Design reference; estimated dimensions listed separately: Design and Parametric Optimization of the High-Speed Pico Waterwheel for Rural Electrification of Pakistan.pdf PDF page 3
// Modeling method: CAD - OpenSCAD User Manual.pdf PDF page 5
// Modeling method: CAD - Text2CAD (NeurIPS 2024).pdf PDF page 2
// Modeling method: CAD - CRAFT parametric OpenSCAD research.pdf PDF page 1
/* [Dimensions in mm] */
feature_1_center = [0, 0, -289.37];
feature_1_diameter = 523;
feature_1_height = 7;
feature_2_center = [0, 0, 289.37];
feature_2_diameter = 523;
feature_2_height = 7;
feature_3_center = [212.73992673992672, 0, 0];
feature_3_size = [97.32014652014652, 10, 574.24];
feature_3_count = 15;
feature_4_center = [0, 0, 0.0];
feature_4_diameter = 25;
feature_4_height = 587.74;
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
