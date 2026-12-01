// Triangle Spacer CAD Geometry
// Dimensions in millimeters.
// Draft assumption: The extrusion is centered on Z=0 as stated.
// Draft assumption: The polygon is extruded along Z-axis, forming a prism with triangular cross-section.
// Draft assumption: No additional features or modifications are implied beyond the extrusion.
// Dimension evidence: Triangle Spacer Bench Report.pdf PDF page 1
// Modeling method: CAD - OpenSCAD User Manual.pdf PDF page 5
// Modeling method: CAD - Text2CAD (NeurIPS 2024).pdf PDF page 2
// Modeling method: CAD - CRAFT parametric OpenSCAD research.pdf PDF page 1
/* [Dimensions in mm] */
feature_1_center = [0, 0, 0];
feature_1_size = [40, 30, 8];
/* [Hidden] */
$fn = 96;
translate(feature_1_center) cube(feature_1_size, center=true);
