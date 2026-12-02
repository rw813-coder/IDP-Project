from motor import left_motor, right_motor
from hall_effect_sensor import package_present, determine_pole, read_pole_stable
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
    'driving forwards with veering for correction'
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
    if fr == 0 and fl == 1:           
        reverse_veer(veerright = False)         
    elif fr == 1 and fl == 0:          
        reverse_veer()
    else: 
        reverse()

def crazy_correction(fr, fl, leftward = True):
    if fr == leftward and fl == (not leftward):
        veer(veerright = leftward)
        wait_ms(50)
    elif fr == 0 and fl == 0:
        veer(veerright = leftward)
        wait_ms(50)
    else:
        veer(veerright = not leftward)
        wait_ms(50)

def normal_drive(fr, fl):
    'using corrective driving (correction function) with constantly updating inputs'
    rv, lv = fr.value(), fl.value()
    correction(fr = rv, fl = lv)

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

def corrective_rotate(rightturn, fr, fl, timeout_ms = 5000, differential = False):
    'Turn until the front sensor on the side being turned towards reads 0'
    sensor = fr if rightturn else fl
    return rotate(rightturn, sensor, differential, timeout_ms, targets=(0,))

def turn_90(rightturn, fr, fl, timeout_ms = 5000, differential = False):
    '90 degree turn until front sensor not on the turning side goes to 1'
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
    'Driving along the line for the depot/yard sequences'

    if not reversing:

        while True:
            check_stop_reset()
            rv, lv = fr.value(), fl.value()  
            if not rv and not lv:
                break
            ##crazy_correction(rv, lv)
            correction(rv, lv)
    else:
        while True:
            check_stop_reset()
            rv, lv, blv, brv = fr.value(), fl.value(), bl.value(), br.value()
            if brv or blv:
                break
            reverse_correction(rv, lv)
    stop()

def yard_drive(fr, fl, bl, br, reversing = False):
    'Driving along the line for the depot/yard sequences'
    if not reversing:
        while True:
            check_stop_reset()
            rv, lv, blv, brv = fr.value(), fl.value(), bl.value(), br.value()
            if blv and brv:
                break
            correction(rv, lv)

    else:
        flag = 0                    # phase 0: get clear of the yard end bar
        while True:
            check_stop_reset()
            rv, lv, blv, brv = fr.value(), fl.value(), bl.value(), br.value()
            if not blv and not brv and flag == 0:
                flag += 1
            elif (blv or brv) and flag == 1:                # square on the main line
                break
            reverse_correction(rv, lv)
    stop()

def new_depot_sequence(rightturn, fr, fl, bl, br, bay_no, upper = False):
    'Turns into depot, picks up package, and exits depot'
    pole = "neither"
    if upper:
        height_servo.lo()
    if bay_no == 0:
        turn_90(rightturn, fr, fl, 5000, differential = True if upper else False)  
    if not rightturn and not upper:
        if bay_no == 0:
            forwards_time(425)
        forwards_time(250)
        if bay_no == 1:
            number = 350
        elif bay_no == 2:
            number = 300
        else:
            number = 200
        # elif bay_no in (3, 4):
        #     forwards_time(50)

        start_t = time.ticks_ms()       # drive forwards for up to 450 ms, or until a front sensor sees the line
        while time.ticks_diff(time.ticks_ms(), start_t) < number and not (fr.value() or fl.value()):
            check_stop_reset()
            forwards()
        stop()
        if fr.value() == 0 and fl.value() == 0:
            turn_90(rightturn, fr, fl)
    elif rightturn and not upper:
            if bay_no == 0:
                forwards_time(250)
            forwards_time(250)                                          #### Much smaller corrections for the north side depots
    #         start_t = time.ticks_ms()       # drive forwards for up to 450 ms, or until a front sensor sees the line
    #         while time.ticks_diff(time.ticks_ms(), start_t) < 200 and not (fr.value() or fl.value()):
    #             check_stop_reset()
    #             forwards()
            if bay_no > 2:
                forwards_time(300)
                stop()
            if fr.value() == 0 and fl.value() == 0:
                turn_90(rightturn, fr, fl)
    elif upper:
        if bay_no == 0:
            forwards_time(250 if (not rightturn and upper) else 200)
        # rotate_time(not rightturn, False, 200)
        forwards_time(200)
        if not rightturn and bay_no == 2:
            forwards_time(250)
        elif not rightturn and bay_no == 3:
            forwards_time(200)
        start_t = time.ticks_ms()       # drive forwards for up to 450 ms, or until a front sensor sees the line
        number = 300 if rightturn else 700
        while time.ticks_diff(time.ticks_ms(), start_t) < number and not (fr.value() or fl.value()):
            check_stop_reset()
            forwards()
        stop()
        turn_90(rightturn, fr, fl)

    depot_drive(fr, fl, bl, br, reversing = False)   #Drive until line ends

    forwards_time(100 if upper else 60)         #Drive forwards a little bit more
    stop()
    package_found = package_present()
    if package_found:
        pole = determine_pole()          # or read_pole_stable() after the wait
        grab_servo.grab()
        magnetic_field_light()
        wait_ms(1000)                    # pick up the package
    if upper:
        height_servo.higher()

    if package_found or bay_no == 5:     # found, or last bay empty: leave towards the start
        depot_drive(fr, fl, bl, br, reversing = True)
        if bay_no == 0:
            leave_line(rightturn, fr, fl)
            turn_90(rightturn, fr, fl)
        elif bay_no == 1:
            turn_90(rightturn, fr, fl)
            turn_90(rightturn, fr, fl)
        else:
            forwards_time(250 if upper else 200)
            turn_90(rightturn, fr, fl)
            turn_90(rightturn, fr, fl)
            turn_90(rightturn, fr, fl)
    else:                                # empty bay, carry on to the next one
        depot_drive(fr, fl, bl, br, reversing = True)
        forwards_time(200)
        leave_line(not rightturn, fr, fl)
        turn_90(not rightturn, fr, fl)
    return package_found, pole


def new_yard_sequence(rightturn, fr, fl, bl, br, change_dir):
    'Turns into yard, deposits package, and continues in same direction if change_dir is true'
    turn_90(rightturn, fr, fl)
    forwards_time(200)
    rotate_time(rightturn, True, 185)
    yard_drive(fr, fl, bl, br)
    stop()                             
    forwards_time(200, reversing = True)  #Reverse to get the package into the yard
    wait_ms(500)
    height_servo.lo()
    wait_ms(1000)
    grab_servo.open()                     #Deposit package
    light_turn_off()
    wait_ms(1000)
    height_servo.high()                           
    yard_drive(fr, fl, bl, br, reversing = True)
    # leave_line(rightturn if change_dir else not rightturn, fr, fl)            # get off the yard line first
    rotate_time(rightturn if change_dir else not rightturn, True, 200)
    turn_90(rightturn if change_dir else not rightturn, fr, fl, timeout_ms = 5000, differential = False)       # then find the main line


junction_grace_ms = 0

def junction_function(fr, fl , bl, br, upwards = False, pole = None):
    global junction_grace_ms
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
                flag = -1

            if flag == -1 and (brv or blv):
                flag = 0
            if flag == 0 and not brv and not blv:
                flag = 1
                t_flag1 = time.ticks_ms()          # NEW: start the 3 s timer
            elif flag == 1 and (brv or blv):
                wait_ms(25)                         #Can edit this value based on testing - this is time for both sensors to be 1
                blv, brv = bl.value(), br.value()   #Re-read sensors after the sleep
                if blv and brv:
                    turn_90(pole == "north", fr, fl)
                    turn_90(pole == "north", fr, fl)
                else:
                    right = brv == 1

                    start_t = time.ticks_ms()
                    while time.ticks_diff(time.ticks_ms(), start_t) < 400:
                        check_stop_reset()
                        drive_step(fr, fl, allow_gaps = True)

                    turn_90(right, fr, fl, 5000, differential = True)
                    stop()
                    while sensor_value() != 1:      # wait here while the reading is 0
                        check_stop_reset()          # the button can still stop and reset the run
                        time.sleep_ms(10)
                    #### Read IR sensors here
                flag += 1                                 # now skip the four-point after the turn
            elif flag == 2 and (blv or brv):
                flag += 1                                  # on the four-point
            elif flag == 3 and not blv and not brv:
                break      
        else:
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

def drive_step_time(fr, fl, ms, allow_gaps = True):
    'Line-follow for ms milliseconds, without looking at the back sensors'
    start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), start) < ms:
        check_stop_reset()
        drive_step(fr, fl, allow_gaps)
    stop()

def upper_depots(fr, fl, bl, br, rightdirection = True):
    global junction_grace_ms
    bay_no = 0

    # Approach the first bay only (gaps tolerated here)
    while bl.value() or br.value():
        check_stop_reset()
        drive_step(fr, fl, allow_gaps = True)
    while not (bl.value() or br.value()):
        check_stop_reset()
        drive_step(fr, fl, allow_gaps = True)
    stop()

    # Then exactly like the lower depots
    while True:
        found, pole = new_depot_sequence(rightdirection, fr, fl, bl, br, bay_no, upper = True)
        if found or bay_no == 5:
            break
        bay_no += 1

    # Return: count junctions back to the entry junction, for every bay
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

    junction_grace_ms = 2500 if bay_no == 0 else 0  # one-shot, used by junction_function
    return found, pole