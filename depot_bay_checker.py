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

#### Needs editing completely
def upper_depots(fr, fl, bl, br, rightdirection = True):
    pos = 0
    package = False
    on_four_point = False            # True while still sitting on a four point already counted
    while True:
        check_stop_reset()
        blv, brv = bl.value(), br.value()
        new_four_point = bool(blv and brv)  #Triggers every time both of the rear sensors are 1

        if not new_four_point:
            on_four_point = False    # left the junction, so the next one counts as new

        if new_four_point and not on_four_point:
            on_four_point = True     # latch: handle each junction once

            if not package:
                if pos < 6:
                    package = new_depot_sequence(rightdirection, fr, fl, bl, br, bay_no = pos, upper = True)
                    if not package:
                        pos += 1
                #### Exit sequence here
            else:
                pos -= 1           
                if pos < 0:      #This can be edited, but pos should be -1 at jnc
                    break
        normal_drive(fr, fl)       # reads the front sensors itself
                                   # Using normal_drive as it takes the pin objects (frontr etc) directly
    stop()
    return pos

def drive_to_three_point():
    'Line-follow forwards until the next three-point state'
    skip_three_point()                      # get clear of the junction we're still on
    while True:
        check_stop_reset()
        if is_three_point(frontr.value(), frontl.value(), backl.value(), backr.value()):
            break
        normal_drive(frontr, frontl)
    stop()