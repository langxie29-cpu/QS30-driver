// Section model for a low-voltage, two-cell optical process sample.
pitch = 8;
span = 5;
air_gap = 5;
wall = 0.8;
seat = 1.0;
stroke = 0.6;
face = 0.6;
length = 15;
width = 2 * pitch + 2 * wall;
sectioned = true;

assert(pitch > span + wall);
assert(air_gap > 1 && stroke > 0 && face > 0);

module light_box() {
    difference() {
        cube([width, length, air_gap + seat]);
        for (i = [0:1]) translate([wall + i*pitch, wall, seat])
            cube([pitch-wall, length-2*wall, air_gap+.1]);
    }
}

module mask_coupon() {
    difference() {
        translate([0,0,air_gap+seat]) cube([width,length,face]);
        for (x = [wall + pitch/2, wall + 1.5*pitch])
            translate([x-span/2,length/2-stroke/2,air_gap+seat-.1])
                cube([span,stroke,face+.2]);
    }
}

module assembly() {
    color("DimGray") light_box();
    color("Silver") mask_coupon();
    for (x = [wall+pitch/2, wall+1.5*pitch])
        color("Orange") translate([x-.8,length/2-.4,seat])
            cube([1.6,.8,1.1]);
}

if (sectioned) {
    intersection() {
        assembly();
        translate([-1,length/2-.1,-1]) cube([width+2,length+1,air_gap+seat+face+2]);
    }
} else {
    assembly();
}
