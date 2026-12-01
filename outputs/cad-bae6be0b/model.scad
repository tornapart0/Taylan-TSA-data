// Flat washer | estimated concept
// Dimensions in millimeters.
// Draft assumption: Concept draft. Check all dimensions against the intended fit before use.
// Draft assumption: Estimated outside diameter 20 mm, bore 8 mm, thickness 2 mm.
// Design reference; estimated dimensions listed separately: wikipedia_en_all_nopic_2026-06.zim Washer (hardware)
// Modeling method: CAD - OpenSCAD User Manual.pdf PDF page 5
// Modeling method: CAD - Text2CAD (NeurIPS 2024).pdf PDF page 2
// Modeling method: CAD - CRAFT parametric OpenSCAD research.pdf PDF page 1
/* [Dimensions in mm] */
feature_1_center = [0, 0, 0];
feature_1_diameter = 20;
feature_1_height = 2;
feature_2_center = [0, 0, 0.0];
feature_2_diameter = 8;
feature_2_height = 4.0;
/* [Hidden] */
$fn = 96;
difference() {
translate(feature_1_center) cylinder(d=feature_1_diameter, h=feature_1_height, center=true);
translate(feature_2_center) cylinder(d=feature_2_diameter, h=feature_2_height, center=true);
}
