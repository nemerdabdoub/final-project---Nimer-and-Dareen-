#!/bin/sh
# phone_rec.sh start|stop <name> - 11.12: record the phone screen (DJI Fly pop-ups) until "stop"; max 180 s on the phone.
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
case "$1" in
  start) ./adb.exe shell rm -f /sdcard/rec_tmp.mp4; ./adb.exe shell screenrecord --time-limit 180 --bit-rate 6000000 /sdcard/rec_tmp.mp4 ;;
  stop)  ./adb.exe shell pkill -INT -x screenrecord; sleep 2
         ./adb.exe pull /sdcard/rec_tmp.mp4 "../3_EVIDENCE/$(date +%Y-%m-%d)/${2:-phone_rec}_$(date +%H%M%S).mp4" ;;
esac
