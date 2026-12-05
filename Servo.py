from machine import Pin, PWM

#232 and 255

class servo:

    MIN_DUTY = 1638 # 0
    MID_DUTY = 4915 # 135
    MAX_DUTY = 8192 # 270

    def __init__(self, ServoPin):
        self.servo = PWM(ServoPin)
        self.servo.freq(50)

    def set_angle(self, angle):
       'Sets the clamp angle in degrees'
       if angle < 0:
           angle = 0
       if angle > 270:
           angle = 270
 
       duty = int(servo.MIN_DUTY + (angle / 270) * (servo.MAX_DUTY - servo.MIN_DUTY))
       self.servo.duty_u16(duty)
    
    def open(self):
        'Sets angle corresponding to the open position of the grabber'
        self.set_angle(145)

    def grab(self):
        'Sets angle corresponding to the closed grab state of the grabber'
        self.set_angle(190)

    def high(self):
        'The standard height for grabbing packages from the lower depots'
        self.set_angle(85)

    def higher(self):
        'The slightly higher position to prevent packages collected from the upper depots from hitting the ground'
        self.set_angle(60)

    def lo(self):
        'The lowest possible position of the servo to grab the packages in the upper depots'
        self.set_angle(180)

g_servo_pin = 13
h_servo_pin = 15
grab_servo = servo(g_servo_pin)
height_servo = servo(h_servo_pin)