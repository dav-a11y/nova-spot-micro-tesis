#!/bin/bash
# 19-nov: ventana aparte para la USB2.0 Camera, que se desconecta sola por falso contacto.
# Si la cámara se cae, la ventana se cierra y se vuelve a abrir en cuanto reaparece.
# Uso: ver_usb2.sh            -> solo ver
#      ver_usb2.sh dir/       -> además graba cada tramo en dir/usb2_HHMMSS.mkv
# Parar: pkill -f ver_usb2_bucle
export DISPLAY=${DISPLAY:-:1}
DEV=/dev/v4l/by-id/usb-Etron_Technologies_USB2.0_Camera-video-index0
espera() { timeout "$1" tail -f /dev/null; true; }
exec -a ver_usb2_bucle bash -c '
DEV='"$DEV"'; SALIDA='"${1:-}"'
espera() { timeout "$1" tail -f /dev/null; true; }
while true; do
  if [ -e "$DEV" ]; then
    FILTRO="scale=640:480,drawtext=text=2 USB2.0 Camera:fontcolor=yellow:fontsize=26:x=10:y=10:box=1:boxcolor=black@0.6"
    if [ -n "$SALIDA" ]; then
      ffmpeg -hide_banner -loglevel error -f v4l2 -input_format yuyv422 -video_size 352x288 -i "$DEV" \
        -filter_complex "[0]$FILTRO,split=2[g][v]" -map "[g]" -c:v libx264 -preset ultrafast -crf 23 -pix_fmt yuv420p -y "$SALIDA/usb2_$(date +%H%M%S).mkv" \
        -map "[v]" -c:v rawvideo -pix_fmt yuv420p -f nut - \
      | ffplay -hide_banner -loglevel error -window_title "USB2.0" -autoexit -alwaysontop -left 390 -top 560 -x 500 -y 375 -fflags nobuffer -flags low_delay -framedrop -
    else
      ffmpeg -hide_banner -loglevel error -f v4l2 -input_format yuyv422 -video_size 352x288 -i "$DEV" \
        -vf "$FILTRO" -c:v rawvideo -pix_fmt yuv420p -f nut - \
      | ffplay -hide_banner -loglevel error -window_title "USB2.0" -autoexit -alwaysontop -left 390 -top 560 -x 500 -y 375 -fflags nobuffer -flags low_delay -framedrop -
    fi
    echo "$(date +%T) USB2.0 se cortó; esperando que reaparezca" >&2
  fi
  espera 1
done'
