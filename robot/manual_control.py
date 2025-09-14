from ev3dev2.button import Button

from robot import MotorControl


class ManualControl:
    def __init__(self):
        self.button = Button()
        self.button.on_up = self.up
        self.button.on_left = self.left
        self.button.on_down = self.down
        self.button.on_right = self.right

        self.wait_for_up_release = False
        self.wait_for_down_release = False
        self.wait_for_left_release = False
        self.wait_for_right_release = False

        self.control = MotorControl()

    def run(self):
        self.button.process_forever()

    def up(self, state):
        if state and not self.wait_for_up_release:
            self.control.rotate_cube_with_arm(1, 0 if self.control.arm_motor.position == 0 else 90)
        elif not state and self.wait_for_up_release:
            self.wait_for_up_release = False

    def down(self, state):
        if state and not self.wait_for_down_release:
            if self.control.arm_motor.position == 0:
                self.control.rotate_arm_up()
            else:
                self.control.rotate_arm_down()
        elif not state and self.wait_for_down_release:
            self.wait_for_down_release = False

    def left(self, state):
        if state and not self.wait_for_left_release:
            self.control.rotate_plate(1)
        elif not state and self.wait_for_left_release:
            self.wait_for_left_release = False

    def right(self, state):
        if state and not self.wait_for_right_release:
            self.control.rotate_plate(-1)
        elif not state and self.wait_for_right_release:
            self.wait_for_right_release = False


if __name__ == '__main__':
    ManualControl().run()
