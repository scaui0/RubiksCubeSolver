import asyncio
import json
import time

import websockets
from websockets import ConnectionClosedError

from rubiks_cube_solver import Color, new, scramble


COLOR_TO_RGB = {
    Color.RED: [255, 0, 0],
    Color.ORANGE: [0, 20, 0],
    Color.GREEN: [0, 255, 0],
    Color.BLUE: [0, 0, 255],
    Color.WHITE: [255, 255, 255],
    Color.YELLOW: [255, 200, 0]
}


def connection3():
    received = yield {}

    while True:
        print(f"Got {received}")
        command = received.get("type")

        if command == "scan_cube":
            # Scan cube and send to server
            print("Command 1")
            received = yield {"state": "done", "colors": list(map(COLOR_TO_RGB.get, scramble(new())))}
        elif command == "run_moves":
            # Run the moves. If received["yield_state"] is true, then the index of the run move should be sent.
            print("Command 2")
            for i, m in enumerate(received["moves"]):
                time.sleep(0.3)
                print("Move: ", m)
                yield {"index": i, "move": m}
            print("End of yield")
            received = yield {}
        elif command == "start":
            received = yield {}
        elif command == "wait_for_new_cube":
            received = yield {}
        else:
            print("Command:", command)
            break


async def send_data2():
    while True:
        try:
            async with websockets.connect("ws://localhost:3457/solve_cube") as ws:
                conn = connection3()
                next(conn)

                while True:
                    await ws.send(json.dumps(conn.send(json.loads(await ws.recv()))))
        except (ConnectionClosedError, ConnectionRefusedError):
            pass

        print("Retry in 5 seconds...")
        await asyncio.sleep(5)


asyncio.run(send_data2())
