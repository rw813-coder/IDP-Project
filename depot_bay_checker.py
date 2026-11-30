### Alternative upper depots to try
def upper_depots(fr, fl, bl, br, rightdirection = True):
    '''Checks upper bays in order until the package is found, then drives back
    along the line and stops on the entry junction (the old "pos == -1").
    Returns True if a package was picked up.'''
    bay_no = 0
    while True:
        found = new_depot_sequence(rightdirection, fr, fl, bl, br, bay_no, upper = True)
        if found or bay_no == 5:              # 6 bays: 0 to 5
            break
        bay_no += 1

    # Return: junctions to arrive at = bay_no empty bays + the entry junction.
    # Counting arrivals (rising edges) means it doesn't matter whether the robot
    # is still sitting on the current bay's junction when we start.
    arrivals = bay_no + 1
    on_junction = bool(bl.value() or br.value())
    while True:
        check_stop_reset()
        now = bool(bl.value() or br.value())
        if now and not on_junction:           # just reached a new junction
            arrivals -= 1
            if arrivals == 0:
                break
        on_junction = now
        normal_drive(fr, fl)
    stop()
    return found


def reverse_to_three_point():
    'Reverse along the line until the next three-point state'
    while backl.value() or backr.value():          # clear the junction we're still on
        check_stop_reset()
        reverse_correction(frontr.value(), frontl.value())
    while True:
        check_stop_reset()
        fr, fl, bl, br = frontr.value(), frontl.value(), backl.value(), backr.value()
        if is_three_point(fr, fl, bl, br):
            break
        reverse_correction(fr, fl)
    stop()

def depot_bay_checker():
    'Checks all the bays in the depot until package is found'
    bay_no = 0
    while True:
        check_stop_reset()
        fr, fl, bl, br = frontr.value(), frontl.value(), backl.value(), backr.value()
        if is_three_point(fr, fl, bl, br):
            found = new_depot_sequence(br == 1, frontr, frontl, backl, backr, bay_no)
            if found or bay_no == 5:
                break
            reverse_to_three_point()        # now sitting on the next junction
            bay_no += 1
        else:
            normal_drive(frontr, frontl)
    # return loop: see below