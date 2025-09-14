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
                return_value = {"colors": colors}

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
        async with websockets.connect("ws://localhost:3457/solve_cube") as ws:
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
