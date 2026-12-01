// Creek waterwheel mount | fit-up concept
// Dimensions in millimeters.
// Draft assumption: A removable two-bearing gantry concept with a placeholder generator shelf. Rotor, bearings, drivetrain, and generator are separate parts.
// Draft assumption: Rotor width 611.5 mm from the paper. Nominal pedestal spacing is 746 mm center-to-center for visual fit-up only.
// Draft assumption: Rail, column, saddle, and shelf dimensions are placeholders. The model does not specify anchors, bearing bolt holes, flood height, material, or allowable loads.
// Draft assumption: Set real bearing footprints, shaft height, mounting span and generator interface from site measurements and selected hardware before fabrication.
// Dimension evidence: Pico waterwheel paper Table 2, PDF p. 5
/* [Dimensions in mm] */
feature_1_center = [0, -330, 30];
feature_1_size = [920, 48, 60];
feature_2_center = [0, 330, 30];
feature_2_size = [920, 48, 60];
feature_3_center = [-373, 0, 74];
feature_3_size = [95, 700, 45];
feature_4_center = [-373, 0, 232];
feature_4_size = [90, 120, 278];
feature_5_center = [-373, 0, 385];
feature_5_size = [125, 145, 40];
feature_6_center = [373, 0, 74];
feature_6_size = [95, 700, 45];
feature_7_center = [373, 0, 232];
feature_7_size = [90, 120, 278];
feature_8_center = [373, 0, 385];
feature_8_size = [125, 145, 40];
feature_9_center = [365, 137, 96];
feature_9_size = [160, 155, 20];
/* [Hidden] */
$fn = 96;
union() {
union() {
union() {
union() {
union() {
union() {
union() {
union() {
translate(feature_1_center) cube(feature_1_size, center=true);
translate(feature_2_center) cube(feature_2_size, center=true);
}
translate(feature_3_center) cube(feature_3_size, center=true);
}
translate(feature_4_center) cube(feature_4_size, center=true);
}
translate(feature_5_center) cube(feature_5_size, center=true);
}
translate(feature_6_center) cube(feature_6_size, center=true);
}
translate(feature_7_center) cube(feature_7_size, center=true);
}
translate(feature_8_center) cube(feature_8_size, center=true);
}
translate(feature_9_center) cube(feature_9_size, center=true);
}
