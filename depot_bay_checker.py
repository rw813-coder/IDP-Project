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