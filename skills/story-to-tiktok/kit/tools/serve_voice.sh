#!/bin/bash
# Starts the local voice model on port 9931. DRAMA3_DIR holds bin/ (a llama.cpp build whose llama-server has /tts) and models/ (Drama 3 GGUF + its mmproj).
# One copy at a time: the model takes most of a 16 GB graphics card. Loading can take 10 minutes from a slow disk.
cd "${DRAMA3_DIR:?set DRAMA3_DIR}" || exit 1; if curl -s -m 3 http://127.0.0.1:9931/health >/dev/null; then echo "already running"; exit 0; fi
S=$(ls bin/llama-server bin/llama-server.exe 2>/dev/null | head -1); M=$(ls models/*.gguf | grep -vi mmproj | head -1); P=$(ls models/*mmproj*.gguf | head -1)
exec "./$S" -m "$M" -mm "$P" -c 4096 -np 1 --fit on --fit-target 1300 --load-mode none --host 127.0.0.1 --port 9931 --no-ui
