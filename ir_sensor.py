from machine import Pin, PWM
from time import sleep_ms
from initialization import check_stop_reset

ir_sensorpin = 27
ir_sensor = Pin(ir_sensorpin, Pin.IN)          # digital output of IR sensor

DRIVE_SPEED  = 45000                 # duty cycle, 0-65535

def sensor_value():
    'Checks for green at the traffic light'
    green = 0
    while green < 10:
        check_stop_reset()
        green = green + 1 if ir_sensor.value() == 0 else 0
        sleep_ms(10)
    return 1
