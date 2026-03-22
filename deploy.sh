#!/bin/bash
# Deploy sonic_ableton_script to Ableton and restart

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SRC="$SCRIPT_DIR/sonic_ableton_script"
DEST="$HOME/Music/Ableton/User Library/Remote Scripts/sonic_ableton_script"

echo "Copying script..."
cp -r "$SRC/" "$DEST/"

echo "Quitting Ableton..."
osascript -e 'tell application "Ableton Live 11 Suite" to quit' 2>/dev/null

# Wait for Ableton to actually close
while pgrep -q "Ableton"; do
    sleep 1
done
echo "Ableton closed."

sleep 2

echo "Opening Ableton..."
open -a "Ableton Live 11 Suite"
echo "Done. Wait for Ableton to fully load before testing."
