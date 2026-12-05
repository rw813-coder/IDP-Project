from motor import left_motor, right_motor
from hall_effect_sensor import package_present, determine_pole
import time
from initialization import check_stop_reset, wait_ms
from Servo import grab_servo, height_servo
from led import magnetic_field_light, light_turn_off
from ir_sensor import sensor_value


def forwards():
    left_motor.normal_speed()
    right_motor.normal_speed()

def reverse():
    left_motor.reverse()
    right_motor.reverse()

def stop():
    left_motor.off()
    right_motor.off()

def forwards_time(timeout_ms, reversing = False):
    'Drive forwards or reverse for timeout_ms milliseconds'
    start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), start) < timeout_ms:
        check_stop_reset()
        reverse() if reversing else forwards()
    else:
        stop()

def veer(veerright = True):
    if veerright:                      ### It HAS veered right, so need to reduce left motor speed
        left_motor.normal_speed()
        right_motor.veer_speed()
    else:                              ### Vice versa
        left_motor.veer_speed()
        right_motor.normal_speed()

def reverse_veer(veerright = True):
    if veerright:
        left_motor.reverse_veer_speed()
        right_motor.reverse()
    else:
        left_motor.reverse()
        right_motor.reverse_veer_speed()

def correction(fr, fl, timeout = False):
    'Driving forwards with veering for correction'
    if fr == 1 and fl == 1:
        forwards()
    elif fr == 0 and fl == 1:           
        veer(veerright = False)
        if timeout:
            wait_ms(50)
    elif fr == 1 and fl == 0:          
        veer()
        if timeout:
            wait_ms(50)
    else: 
        stop()

def reverse_correction(fr, fl):
    'Reversing with veering for correction'
    if fr == 0 and fl == 1:           
        reverse_veer(veerright = False)         
    elif fr == 1 and fl == 0:          
        reverse_veer()
    else: 
        reverse()

def normal_drive(fr, fl):
    'Using corrective driving (correction function) with Pin inputs'
    rv, lv = fr.value(), fl.value()
    correction(fr = rv, fl = lv)

def spin(clockwise, differential):
    if clockwise:
        left_motor.turn_speed()
        if differential: right_motor.reverse()
        else:     right_motor.off()
    else:
        right_motor.turn_speed()
        if differential: left_motor.reverse()
        else:       left_motor.off()

def rotate(clockwise, sensor, differential, timeout_ms, targets = (0, 1)):
    'Sets sensor targets for a turn'
    start = time.ticks_ms()
    for target in targets:        # 1st: leave the line, 2nd: find the next
        while sensor.value() != target:
            check_stop_reset()
            spin(clockwise, differential)
            if time.ticks_diff(time.ticks_ms(), start) > timeout_ms:
                stop()
                return False            # gave up
    stop()
    return True

def rotate_time(clockwise, differential, timeout_ms):
    'Rotate for a fixed period of timeout ms, without a sensor-defined end state'
    start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), start) < timeout_ms:
        check_stop_reset()
        spin(clockwise, differential)
    else:
        stop()

def leave_line(clockwise, fr, fl, timeout_ms = 3000):
    'Spin in place until neither front sensor sees the line'
    start = time.ticks_ms()
    while fr.value() or fl.value():
        check_stop_reset()
        spin(clockwise, False)
        if time.ticks_diff(time.ticks_ms(), start) > timeout_ms:
            stop()
            return False
    stop()
    return True

def turn_90(rightturn, fr, fl, timeout_ms = 5000, differential = False):
    '90 degree turn until the outer sensor goes to 1'
    return rotate(rightturn, fl if rightturn else fr, differential, timeout_ms)

def corner_turn(bl, br, fr, fl):
    '90 degree turns for corners - start turn when side sensor detects 1'
    if bl == 0 and br == 0:
        forwards()
    else:
        rightturn = br == 1
        turn_90(rightturn, fr = fr, fl = fl)
        return rightturn

def depot_drive(fr, fl, bl, br, reversing = False):
    'Driving along the bay line in the depot sequence'

    if not reversing:
        # Drives forwards until both front sensors detect 0s at the end of the depot bay line
        while True:
            check_stop_reset()
            rv, lv = fr.value(), fl.value()  
            if not rv and not lv:
                break
            correction(rv, lv)
    else:
        while True:
            # Reverses until one of the back sensors detects 1, indicating the main line
            check_stop_reset()
            rv, lv, blv, brv = fr.value(), fl.value(), bl.value(), br.value()
            if brv or blv:
                break
            reverse_correction(rv, lv)
    stop()

def yard_drive(fr, fl, bl, br, reversing = False):
    'Driving along the yard line in the yard sequence'
    if not reversing:
        # Drives foreward until both of the back sensors detect 1, indicating the white perimeter of the yard
        while True:
            check_stop_reset()
            rv, lv, blv, brv = fr.value(), fl.value(), bl.value(), br.value()
            if blv and brv:
                break
            correction(rv, lv)

    else:
        flag = 0                    # Indication of sensor changes in the reversing sequence out of the yard
        while True:
            check_stop_reset()
            rv, lv, blv, brv = fr.value(), fl.value(), bl.value(), br.value()
            if not blv and not brv and flag == 0:
                flag += 1           #  It has driven out of the perimeter of the yard box, is now on the yard line
            elif (blv or brv) and flag == 1:                
                break               # It has reached the main line, indicated by one of the back sensors going to 1
            reverse_correction(rv, lv)
    stop()

def new_depot_sequence(rightturn, fr, fl, bl, br, bay_no, upper = False):
    'Turns into depot bay, identifies if there is a package, and exits bay'
    pole = "neither"
    if upper:
        height_servo.lo()           # Gets the grabber down to the ground to pick up packages on the upper depots
    if bay_no == 0:
        turn_90(rightturn, fr, fl, 5000, differential = True if upper else False)  # Turn into first depot

    ### Corrections so bay approach becomes straight, which requires a different amount of correction for each depot
    if not rightturn and not upper:     # DGS
        if bay_no == 0:
            forwards_time(425)      # Extra correction for the first bay 
        forwards_time(250)          # Get the front sensors off the line
        if bay_no == 1:
            number = 350
        elif bay_no == 2:
            number = 300
        else:
            number = 200
        start_t = time.ticks_ms()       # Drive forwards for up to 450 ms, or until a front sensor sees the line
        while time.ticks_diff(time.ticks_ms(), start_t) < number and not (fr.value() or fl.value()):
            check_stop_reset()
            forwards()
        stop()
        if fr.value() == 0 and fl.value() == 0:     # Check if it has moved off the bay line, and turn back on to it
            turn_90(rightturn, fr, fl)

    elif rightturn and not upper:   # DGN - much smaller corrections
            if bay_no == 0:
                forwards_time(250)  # Extra correction for the first bay
            forwards_time(250)      # Get the front sensors off the line                                 
            if bay_no > 2:          # Extra correction for the later bays 2 -5
                forwards_time(300)
                stop()
            if fr.value() == 0 and fl.value() == 0: # Check if it has moved off the bay line, and turn back on to it
                turn_90(rightturn, fr, fl)

    elif upper:
        if bay_no == 0:
            forwards_time(250 if (not rightturn and upper) else 200)
        # rotate_time(not rightturn, False, 200)
        forwards_time(200)

        ### DUN only, not DUS - DUN needs extra correction
        if not rightturn and bay_no == 2:
            forwards_time(250)
        elif not rightturn and bay_no == 3:
            forwards_time(200)

        start_t = time.ticks_ms()       # Drive forwards for up to 300/700 ms, or until a front sensor sees the line
        number = 300 if rightturn else 700
        while time.ticks_diff(time.ticks_ms(), start_t) < number and not (fr.value() or fl.value()):
            check_stop_reset()
            forwards()
        stop()
        turn_90(rightturn, fr, fl)      # Turn back on to the bay line

    depot_drive(fr, fl, bl, br, reversing = False)   # Drive until line ends

    forwards_time(100 if upper else 60)         # Drive forwards a little bit more
    stop()
    package_found = package_present()           # Searches for a package
    if package_found:
        pole = determine_pole()
        grab_servo.grab()
        magnetic_field_light()
        wait_ms(1000)                    
    if upper:
        height_servo.higher()                   # Lifts up the package off of the ground

    if package_found or bay_no == 5:     # Found, or last bay empty: leave towards the start
        depot_drive(fr, fl, bl, br, reversing = True)
        if bay_no == 0:
            leave_line(rightturn, fr, fl)
            turn_90(rightturn, fr, fl)     # One turn - goes straight to the main line
        elif bay_no == 1:
            turn_90(rightturn, fr, fl)     # Two turns, skips the 11 front sensor state from bay 0
            turn_90(rightturn, fr, fl)
        else:
            forwards_time(250 if upper else 200) # Ensures correct number of front sensor on states are seen in the turn
            turn_90(rightturn, fr, fl)      # Three turns, skipping the two adjacent bays that give 11 front sensor states
            turn_90(rightturn, fr, fl)
            turn_90(rightturn, fr, fl)
    else:                                # Empty bay, carry on to the next one
        depot_drive(fr, fl, bl, br, reversing = True)
        forwards_time(200)               # Ensures correct number of front sensor on states are seen in the turn
        leave_line(not rightturn, fr, fl)
        turn_90(not rightturn, fr, fl)  # Turns into the next depot
    return package_found, pole


def new_yard_sequence(rightturn, fr, fl, bl, br, change_dir):
    'Turns into yard, deposits package, and continues in same direction if change_dir is true'
    turn_90(rightturn, fr, fl)
    forwards_time(200)
    rotate_time(rightturn, True, 185)
    yard_drive(fr, fl, bl, br)
    stop()                             
    forwards_time(200, reversing = True)  # Reverse to get the package to fit into the yard
    wait_ms(500)
    height_servo.lo()
    wait_ms(1000)
    grab_servo.open()                     # Deposit package
    light_turn_off()
    wait_ms(1000)
    height_servo.high()                           
    yard_drive(fr, fl, bl, br, reversing = True)
    rotate_time(rightturn if change_dir else not rightturn, True, 200)                  # Timed turn to get off the yard line (differential)
    turn_90(rightturn if change_dir else not rightturn, fr, fl, timeout_ms = 5000, differential = False)       # Then turn and find the main line


junction_grace_ms = 0

def junction_function(fr, fl , bl, br, upwards = False, pole = None):
    'Handles the states in the junction - going straight for lower depots, and correct turning and traffic light stopping for upper depots'

    global junction_grace_ms          ### Timeout for entering the junction state if detection of three/four point occurs at the top
    if junction_grace_ms > 0:
        start_g = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), start_g) < junction_grace_ms:
            check_stop_reset()
            drive_step(fr, fl, allow_gaps = True)
        junction_grace_ms = 0          # one-shot, so later calls are unaffected

    if pole is not None and upwards:
        flag = -1

    else:
        flag = 0

    t_flag1 = 0                        # time at which flag became 1
    while True:
        check_stop_reset()
        blv, brv = bl.value(), br.value()
        drive_step(fr, fl, allow_gaps = True)
        if upwards:
            # if flag has sat at 1 for 3 s without a junction, go back to 0
            if flag == 1 and time.ticks_diff(time.ticks_ms(), t_flag1) > 3000:
                flag = -1           # Prevents the mistaking of the last bays in the upper depots as part of junction - 3 second timeout to reset

            if flag == -1 and (brv or blv):
                flag = 0
            if flag == 0 and not brv and not blv:
                flag = 1
                t_flag1 = time.ticks_ms()          # Start the 3 s timer
            elif flag == 1 and (brv or blv):
                wait_ms(25)                         # Small time to allow for both back sensors to get to 1 if it is a four point
                blv, brv = bl.value(), br.value()   # Re-read sensors after the sleep
                if blv and brv:                     # Turning based on pole - come down from upper depots and reaches four point state
                    turn_90(pole == "north", fr, fl)
                    turn_90(pole == "north", fr, fl)
                else:                               # No package - turns into the upper depot main line
                    right = brv == 1

                    start_t = time.ticks_ms()
                    while time.ticks_diff(time.ticks_ms(), start_t) < 400:
                        check_stop_reset()
                        drive_step(fr, fl, allow_gaps = True)

                    turn_90(right, fr, fl, 5000, differential = True)
                    stop()
                    while sensor_value() != 1:      # Wait here while the reading is 0
                        check_stop_reset()          # The button can still stop and reset the run
                        time.sleep_ms(10)

                flag += 1                                 
            elif flag == 2 and (blv or brv):        # Now skip the four-point after the turn
                flag += 1                                
            elif flag == 3 and not blv and not brv: # Passed the four point so has exited junction
                break      
        else:                                       # Driving all the way forwards through the junction
            if not brv and not blv and flag == 0:
                flag += 1
            elif flag == 1 and brv and blv:
                flag += 1
            elif flag == 2 and not brv and not blv:
                break
    stop()

def drive_step(fr, fl, allow_gaps = False):
    'Line-follow; only drive straight through a 0 0 gap if allow_gaps is True'
    if allow_gaps and not fr.value() and not fl.value():
        forwards()
    else:
        normal_drive(fr, fl)

def upper_depots(fr, fl, bl, br, rightdirection = True):
    'Searches all bays in one of the upper depots for a package'
    global junction_grace_ms
    bay_no = 0

    # Approach the first bay only (gaps tolerated here due to transition from inclined to horizontal plane)
    while bl.value() or br.value():
        check_stop_reset()
        drive_step(fr, fl, allow_gaps = True)
    while not (bl.value() or br.value()):
        check_stop_reset()
        drive_step(fr, fl, allow_gaps = True)
    stop()

    while True:
        ### Each bay searched sequentially for a package
        found, pole = new_depot_sequence(rightdirection, fr, fl, bl, br, bay_no, upper = True)
        if found or bay_no == 5:
            break
        bay_no += 1

    ### Return: count junctions back to the entry junction, for every bay
    
    ### Ensure the bays skipped in the turn out are not counted twice
    if bay_no < 3:
        arrivals = 1
    else:
        arrivals = bay_no - 2

    on_junction = bool(bl.value() or br.value())
    while True:
        check_stop_reset()
        now = bool(bl.value() or br.value())
        if now and not on_junction:
            arrivals -= 1
            if arrivals == 0:
                break
        on_junction = now
        drive_step(fr, fl, allow_gaps = (arrivals == 1))
    stop()

    junction_grace_ms = 2500 if bay_no == 0 else 0  # Sets junction_grace value for junction_function
    return found, pole