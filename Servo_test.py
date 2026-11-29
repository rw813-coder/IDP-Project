from Servo import grab_servo, height_servo
import time
def closed_teeth():
    grab_servo.set_angle(245)

def open_teeth():
    grab_servo.set_angle(220)

def set_height():
    height_servo.set_angle(110)
# 220 and 245


def grab_angle_test():

    for i in range(270):
        grab_servo.set_angle(i)
        time.sleep(0.1)
        print(i)

def height_angle_test():

    for i in range(270):
        height_servo.set_angle(i)
        time.sleep(0.1)
        print(i)

#closed_teeth()
open_teeth()
#set_height()