// Desk Phone Stand Prototype
// Dimensions in millimeters.
// Draft assumption: Stand base: 100mm x 50mm x 150mm (height) for stability
// Draft assumption: Cutout: 80mm x 40mm x 140mm to allow phone placement
// Draft assumption: Centered for symmetry
// Draft assumption: No through-holes for simplicity
// Draft assumption: Material: plastic or wood for desk use
// Draft assumption: No specific color or finish specified
// Draft assumption: No additional features like buttons or slots
// Modeling method: CAD - OpenSCAD User Manual.pdf PDF page 5
// Modeling method: CAD - Text2CAD (NeurIPS 2024).pdf PDF page 2
// Modeling method: CAD - CRAFT parametric OpenSCAD research.pdf PDF page 1
/* [Dimensions in mm] */
feature_1_center = [0, 0, 0];
feature_1_size = [100, 50, 150];
feature_2_center = [0, 0, 0];
feature_2_size = [80, 40, 140];
feature_3_center = [0, 0, 0];
feature_3_size = [100, 50, 150];
feature_4_center = [0, 0, 0];
feature_4_size = [80, 40, 140];
/* [Hidden] */
$fn = 96;
difference() {
union() {
difference() {
translate(feature_1_center) cube(feature_1_size, center=true);
translate(feature_2_center) cube(feature_2_size, center=true);
}
translate(feature_3_center) cube(feature_3_size, center=true);
}
translate(feature_4_center) cube(feature_4_size, center=true);
}
