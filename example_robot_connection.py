"""
This is an example of the robot connection. This example is fully runnable when the server is running.

If you are going to implement the API for your own robot, you might find it useful.
"""

import asyncio
import json
from time import sleep

import websockets
from websockets import ConnectionClosedError

CUBE_COLORS = {
    "r": [255, 0, 0],
    "o": [0, 20, 0],
    "g": [0, 255, 0],
    "b": [0, 0, 255],
    "w": [255, 255, 255],
    "y": [255, 200, 0]
}

DEFAULT_CUBE_STRING = "wywywywywororororogbgbgbgbgrororororbgbgbgbgbywywywywy"

DEFAULT_COLORS = [[151, 172, 171], [15, 17, 15], [27, 62, 28], [23, 47, 88], [100, 85, 42], [15, 17, 13], [14, 16, 15],
                  [96, 83, 45], [163, 183, 186], [14, 17, 14], [148, 171, 166], [21, 64, 30], [130, 139, 155],
                  [15, 18, 15], [20, 22, 18], [34, 16, 14], [150, 125, 51], [16, 18, 14], [147, 167, 171], [13, 16, 13],
                  [45, 25, 17], [22, 45, 84], [17, 38, 76], [24, 74, 31], [24, 68, 34], [27, 66, 28], [34, 20, 16],
                  [22, 41, 85], [153, 155, 184], [69, 27, 24], [93, 39, 21], [83, 34, 22], [13, 32, 67], [17, 42, 81],
                  [26, 73, 30], [110, 102, 39], [163, 184, 185], [28, 75, 35], [22, 45, 82], [31, 16, 13], [26, 59, 34],
                  [79, 34, 22], [17, 42, 81], [55, 24, 20], [22, 69, 33], [133, 115, 49], [127, 110, 50], [96, 83, 46],
                  [17, 42, 79], [141, 161, 158], [147, 169, 164], [141, 124, 51], [98, 86, 38], [14, 17, 14]]


def cube_string_to_colors(cube_string):
    return tuple(map(CUBE_COLORS.get, cube_string))


def connection():
    command = yield {}  # Receive the first command from the server.

    while True:
        return_value = {}  # The default value that will be returned as a response of the command from the server if
        # the specific command won't override it.

        match command:
            case {"type": "start", "config": config}:
                print(f"Started with config {config!r}")

            case {"type": "wait_for_new_cube"}:
                input("Waiting for new cube... Press Enter to continue ")

            case {"type": "scan_cube"}:
                colors = input("Scanning cube... Enter or use default ")
                # Convert the cube to colors that can be evaluated by the server.
                colors = cube_string_to_colors(DEFAULT_CUBE_STRING if not colors else colors)
                return_value = {"colors": DEFAULT_COLORS}

            case {"type": "run_moves", "moves": moves}:
                # FIXME: the robot should implement the robot move design. So different robots could use other protocols
                print("Running moves...")
                for i, move in enumerate(moves):
                    sleep(1)
                    print(f"{i} Running move {move!r}")
                    yield {"index": i, "move": move}  # Yield the current state to the server.
                print("Running moves done!")

            case _:  # Just in case, I missed something.
                print("Invalid command!")

        command = yield return_value


async def main():
    try:
        async with websockets.connect("ws://localhost:3457/robot") as ws:
            conn = connection()
            next(conn)  # Initialize connection

            while True:
                await ws.send(  # Send the response to the server...
                    json.dumps(conn.send(  # Get the response and convert it to JSON
                        # Receive data from the server, convert it from JSON and pass it to the connection
                        json.loads(await ws.recv())
                    ))
                )

    except (ConnectionClosedError, ConnectionRefusedError):
        print("Connection closed!")


if __name__ == '__main__':
    asyncio.run(main())
