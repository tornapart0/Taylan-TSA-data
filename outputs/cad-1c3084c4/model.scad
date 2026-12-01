// Desk phone stand
// Dimensions in millimeters.
// Draft assumption: Base: 86 × 55 × 5 mm.
// Draft assumption: Clear slot: 14 mm for a phone or case up to about 12 mm thick. Check actual fit.
// Draft assumption: Upright back support and low front lip.
// Modeling method: CAD - OpenSCAD User Manual.pdf PDF page 5
// Modeling method: CAD - Text2CAD (NeurIPS 2024).pdf PDF page 2
// Modeling method: CAD - CRAFT parametric OpenSCAD research.pdf PDF page 1
/* [Dimensions in mm] */
feature_1_center = [0, 0, 2.5];
feature_1_size = [86, 55, 5];
feature_2_center = [0, 4, 25];
feature_2_size = [86, 6, 42];
feature_3_center = [0, -15.5, 10];
feature_3_size = [86, 5, 12];
/* [Hidden] */
$fn = 96;
union() {
union() {
translate(feature_1_center) cube(feature_1_size, center=true);
translate(feature_2_center) cube(feature_2_size, center=true);
}
translate(feature_3_center) cube(feature_3_size, center=true);
}
