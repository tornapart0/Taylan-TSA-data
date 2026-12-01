// Washer check
// Dimensions in millimeters.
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
