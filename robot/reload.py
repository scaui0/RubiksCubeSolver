import importlib
import sys
import traceback


while True:
    try:
        import robot


        importlib.reload(robot)

        robot.main()
    except (BaseException, NameError, ImportError) as e:
        if not isinstance(e, KeyboardInterrupt):
            print(traceback.format_exc(), file=sys.stderr)

    user_input = input("Next time? >>> ")
    if user_input == "n":
        break
