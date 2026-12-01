// Fit-up concept in millimeters. Bearings and generator mount interfaces are placeholders.
shaft_height = 450; // nominal concept shaft centerline, not a surveyed creek height
color("darkseagreen") import("mount/model.stl");
color("burlywood") translate([0,0,shaft_height]) rotate([0,90,0]) import("../model.stl");
