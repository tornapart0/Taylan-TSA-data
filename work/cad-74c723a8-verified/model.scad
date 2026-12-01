// Triangle Spacer CAD Features
// Dimensions in millimeters.
// Draft assumption: The polygon is extruded vertically (Z-direction) by 8 mm, centered on Z=0.
// Dimension evidence: Triangle Spacer Bench Report.pdf PDF page 1
// Modeling method: CAD - OpenSCAD User Manual.pdf PDF page 5
// Modeling method: CAD - Text2CAD (NeurIPS 2024).pdf PDF page 2
// Modeling method: CAD - CRAFT parametric OpenSCAD research.pdf PDF page 1
/* [Dimensions in mm] */
feature_1_center = [0, 0, 0];
feature_1_points = [[0, 0], [40, 0], [0, 30]];
feature_1_height = 8;
/* [Hidden] */
$fn = 96;
translate(feature_1_center) linear_extrude(height=feature_1_height, center=true) polygon(feature_1_points);
