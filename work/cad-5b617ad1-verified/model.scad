// Angled profile check
// Dimensions in millimeters.
/* [Dimensions in mm] */
feature_1_center = [0, 0, 0];
feature_1_points = [[0, 0], [40, 0], [0, 30]];
feature_1_height = 8;
feature_1_rotation = [0, 90, 0];
/* [Hidden] */
$fn = 96;
translate(feature_1_center) rotate(feature_1_rotation) linear_extrude(height=feature_1_height, center=true) polygon(feature_1_points);
