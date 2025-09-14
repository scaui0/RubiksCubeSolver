#!/usr/bin/env python3
import asyncio
import json
import sys
import time
from asyncio import sleep

from ev3dev2.motor import LargeMotor, MediumMotor
from ev3dev2.sensor.lego import UltrasonicSensor
from ev3dev2.sound import Sound
from websockets import connect

from ev3fast import ColorSensor


OUTPUT_A, OUTPUT_B, OUTPUT_C = "outA", "outB", "outC"

PLATE_SPEED = 90
PLATE_SCAN_SPEED = 30
PLATE_TRANSLATION_MULTIPLIER = 3  # Motor has a translation of 3 to 1, so 90 degrees become 270
PLATE_OVERHEAD = 30

ARM_SPEED = 30
ARM_OVERHEAD = 20

SCANNER_SPEED = 50

RESET_SPEED = 30

WAIT_TIME_RUN_MOVE = 0.01
WAIT_TIME_SCAN_FACE = 0.5

PLATE_LATENCY = 10

USE_SOUND = False
speaker = Sound()

SLOW_MODE = False


def speak(text):
    if USE_SOUND:
        speaker.speak(text)


class MotorControl:
    def __init__(self):
        self.arm_motor = LargeMotor(OUTPUT_A)
        self.plate_motor = LargeMotor(OUTPUT_B)
        self.scanner = MediumMotor(OUTPUT_C)
        self.plate_motor.reset()
        self.reset(False)

        self.color = ColorSensor()
        self.distance = UltrasonicSensor()

    def reset(self, verbose=True):
        if verbose:
            print("Resetting...")
            print("Plate position:", self.plate_motor.position)
            print("Arm position:", self.arm_motor.position)
            print("Scanner position: ", self.scanner.position)
        # Move to the nearest position dividable by 90
        self.plate_motor.on_to_position(
            RESET_SPEED,
            round(self.plate_motor.position / (90 * PLATE_TRANSLATION_MULTIPLIER)) * (90 * PLATE_TRANSLATION_MULTIPLIER)
        )
        self.arm_motor.on_to_position(RESET_SPEED, 0)
        self.scanner.on_to_position(RESET_SPEED, 0)
        if verbose:
            print("Resetting done!")

    def rotate_plate(self, times=1):
        overhead = PLATE_OVERHEAD if times > 0 else -PLATE_OVERHEAD

        self.plate_motor.on_for_degrees(
            PLATE_SPEED, times * 90 * PLATE_TRANSLATION_MULTIPLIER + overhead
        )
        self.plate_motor.on_for_degrees(PLATE_SPEED, -overhead)

    def rotate_cube_with_arm(self, times=1, end_position=0):
        for t in range(times):
            self.arm_motor.on_to_position(ARM_SPEED, 180 + ARM_OVERHEAD)
            if t < (times - 1):
                self.arm_motor.on_to_position(ARM_SPEED, 90)
            else:
                self.arm_motor.on_to_position(ARM_SPEED, end_position)

    def rotate_arm_up(self):
        self.arm_motor.on_to_position(ARM_SPEED, 90)

    def rotate_arm_down(self):
        self.arm_motor.on_to_position(ARM_SPEED, 0)

    def run_from_json(self, commands):
        for item in commands:
            if item["type"] == "arm_up":
                self.rotate_arm_up()
            elif item["type"] == "arm_down":
                self.rotate_arm_down()
            elif item["type"] == "rotate_plate":
                self.rotate_plate(item.get("times", 1))
            elif item["type"] == "rotate_cube_with_arm":
                self.rotate_cube_with_arm(item.get("times", 1), item.get("end", 0))
            else:
                print("Wrong type:", item["type"])
            yield

    def release_motors(self):
        self.plate_motor.on_for_degrees(50, 0, False)
        self.arm_motor.on_for_degrees(50, 0, False)
        self.scanner.on_for_degrees(50, 0, False)


class MainControl:
    def __init__(self):
        self.server_uri = "ws://192.168.137.1:3457/robot"
        self.server_uri_ai_training = "ws://192.168.137.1:3457/scan_cube_for_ai_training"
        self.connection = None

        self.config = None
        self.motor_control = MotorControl()

    async def connect(self, uri):
        self.connection = await connect(uri, ping_interval=None, ping_timeout=None)  # Disable pings

    async def close(self, reason=""):
        await self.connection.close(reason=reason)

    async def run_for_ai_training(self):
        print("Running for AI training...")
        try:
            await self.connect(self.server_uri_ai_training)
            self.config = json.loads(await self.connection.recv())

            while True:
                await self.connection.ping()

                await self.connection.send(json.dumps(await self.scan_cube()))
                steps_before_next_scan = json.loads(await self.connection.recv())
                print("Steps before next scan:", steps_before_next_scan)

                await self.run_from_json(steps_before_next_scan)

        finally:
            await self.close("End of programm")
            self.motor_control.reset(False)
            self.motor_control.release_motors()

    async def run(self):
        print("Running...")
        try:
            await self.connect(self.server_uri)
            print("Connected...")
            send = lambda j=None: self.connection.send(json.dumps({} if j is None else j))
            recv = self.connection.recv

            while True:
                print("Waiting for command...")
                received = json.loads(await recv())
                print(received)
                command = received.get("type")

                if command == "scan_cube":
                    print("Scanning cube!")
                    if received.get("new", False):
                        print("Waiting for new cube")
                        await self.wait_for_new_cube()
                    colors = await self.scan_cube()
                    await send({"state": "done", "colors": colors})
                elif command == "run_moves":
                    print("Running Moves...")
                    for i, m in enumerate(received["moves"]):
                        print("Move: ", m, i)
                        await self.run_from_json([m])
                        await send({"index": i, "move": m})
                        await recv()
                    await send()
                    await sleep(0.1)
                elif command == "wait_for_new_cube":
                    await self.wait_for_new_cube()
                    await send()
                elif command == "start":
                    self.config = received["config"]
                    await sleep(1)
                    await send()
                else:
                    break
                # Wait for cube removal.
                # Wait for cube insertion.
                # Scan cube.
                # Send cube.
                # Wait for the solution.
                # Run solution.

        except ConnectionRefusedError:
            print("Connection closed!")

        finally:
            await self.close("End of programm")
            self.motor_control.reset(False)
            self.motor_control.release_motors()

    async def run_from_json(self, commands, wait=True):
        for _ in self.motor_control.run_from_json(commands):
            if wait:
                await sleep(WAIT_TIME_RUN_MOVE)

    async def wait_for_cube_removal(self):
        # for i in range(1000000):
        #     print(self.motor_control.distance.value())
        while self.motor_control.distance.value() < 100:
            await sleep(0.1)

    async def wait_for_cube_insertion(self):
        while self.motor_control.distance.value() >= 100:
            await sleep(0.1)

    async def wait_for_new_cube(self, wait_after=2.0):
        self.motor_control.rotate_arm_down()
        speak("Please remove the cube")
        await self.wait_for_cube_removal()
        await sleep(3)
        speak("Insert new cube")
        await self.wait_for_cube_insertion()
        speak("Remove your hands")
        await sleep(wait_after)  # To remove hands from cube!

    @property
    def current_color(self):
        return self.motor_control.color.rgb

    def wait_for_plate_position(self, pos, latency=PLATE_LATENCY):
        min_pos = pos - latency
        max_pos = pos + latency
        while not (min_pos <= self.motor_control.plate_motor.position <= max_pos):
            # Do not schedule because getting the motor's position takes some time
            pass

    async def scan_face(self):
        scan_positions = (  # plate rotation (degree) and scanner position.
            (40, -330),
            (90, -370),
            (135, -320),
            (180, -370),
            (230, -320),
            (275, -360),
            (315, -300),
            (355, -360)
        )
        colors = []

        plate_zero_position = self.motor_control.plate_motor.position

        self.motor_control.scanner.on_to_position(SCANNER_SPEED, -450)
        colors.append(self.current_color)
        self.motor_control.plate_motor.on_for_degrees(PLATE_SCAN_SPEED, 360 * 3, block=False)

        for i, (plate_pos, scanner_pos) in enumerate(scan_positions):
            self.motor_control.scanner.on_to_position(SCANNER_SPEED, scanner_pos, block=False)
            self.wait_for_plate_position(plate_pos * PLATE_TRANSLATION_MULTIPLIER + plate_zero_position)
            colors.append(self.current_color)

        self.motor_control.plate_motor.wait_until_not_moving()

        return colors

    SCAN_CUBIE_POSITIONS = (  # position in cube, scan number
        3, 2, 1, 4, 0, 8, 5, 6, 7
    )

    async def scan_cube(self):
        await self.run_from_json(self.config["start_moves_before_scanning"])

        cube_colors = [(0, 0, 0) for _ in range(54)]

        scan_steps = (
            (0, [{"type": "rotate_cube_with_arm"}, {"type": "rotate_plate"}]),
            (3, [{"type": "rotate_cube_with_arm"}]),
            (4, [{"type": "rotate_cube_with_arm"}]),
            (1, [{"type": "rotate_cube_with_arm"}]),
            (2, [{"type": "rotate_plate", "times": -1}, {"type": "rotate_cube_with_arm"}, {"type": "rotate_plate"}]),
            (5, [{"type": "rotate_cube_with_arm", "times": 2}, {"type": "rotate_plate", "times": 2}])
        )

        for n, (i, steps_before_next_face) in enumerate(scan_steps, 1):
            print("Face: " + str(n) + "/6")
            face_colors = await self.scan_face()
            await sleep(WAIT_TIME_SCAN_FACE)
            for to_pos, from_pos in enumerate(self.SCAN_CUBIE_POSITIONS):
                cube_colors[9 * i + to_pos] = face_colors[from_pos]

            self.motor_control.scanner.on_to_position(SCANNER_SPEED, 0)
            await self.run_from_json(steps_before_next_face, False)

        return cube_colors


def main():
    print("NEW")
    speak("Initializing system")
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    if "--train-ai" in sys.argv or "-t" in sys.argv:
        main_function = MainControl().run_for_ai_training()
    else:
        main_function = MainControl().run()
    loop.run_until_complete(main_function)
    loop.close()


if __name__ == '__main__':
    main()
