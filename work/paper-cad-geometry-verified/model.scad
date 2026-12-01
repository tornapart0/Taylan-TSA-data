// Calibration Plate
// Dimensions in millimeters.
// Source: Test Fixture Calibration Plate.txt 
$fn = 96;
difference() {
translate([0, 0, 0]) cube([60, 30, 5], center=true);
translate([0, 0, 0.0]) cylinder(d=8, h=7.0, center=true);
}
