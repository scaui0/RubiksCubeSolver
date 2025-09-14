#!/bin/bash

REMOTE_USER="robot"
REMOTE_HOST="ev3dev"
TRANSFER_SCRIPT="transfer_script.txt"

cd "$(dirname "$0")"

generate_transfer_script() {
    {
        echo "cd /home/robot/rcs"
        echo "lcd robot"
        echo "mput -r *"
        echo "bye"
    } > "$TRANSFER_SCRIPT"
}

transfer_files() {
    psftp $REMOTE_USER@$REMOTE_HOST -pw "$PASSWORD" -b "$TRANSFER_SCRIPT"
    return $?
}

cleanup() {
    echo -e "\nCleaning temporary files..."
    rm -f "$TRANSFER_SCRIPT"
    echo "Done."
    exit
}

trap cleanup SIGINT SIGTERM

echo -n "Please input the password: "
read -s PASSWORD
echo

generate_transfer_script

while true; do
    echo "Start file transfer..."
    transfer_files

    if [ $? -eq 0 ]; then
        echo "Files successfully transferred."
    else
        echo "Error while transferring. Please check the connection and the password."
        break
    fi

    read -p "Do you want to transfer again? (j/n): " answer
    if [[ "$answer" =~ ^[nN]$ ]]; then
        break
    fi
done

cleanup
