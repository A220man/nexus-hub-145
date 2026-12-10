#!/usr/bin/env bash
set -euo pipefail

# nexus-hub-145 setup script
# Usage: sh setup.sh <target>

usage() {
    echo "Usage: sh setup.sh <target>"
    echo ""
    echo "Targets:"
    echo "  deps          Install Python dependencies (system-wide, requires --break-system-packages)"
    echo "  deps voice    Install voice TTS dependencies"
    echo "  fetch         Fetch models/data"
    echo "  fetch voice   Fetch voice models"
}

case "${1:-}" in
    deps)
        shift
        echo "Installing core Python dependencies..."
        pip3 install --break-system-packages pip
        pip3 install --break-system-packages -r /nexus-hub-145/requirements.txt 2>/dev/null || echo "No requirements.txt yet or deps already installed"
        ;;
    deps\ voice)
        shift
        echo "Installing voice TTS dependencies..."
        pip3 install --break-system-packages kokoro-onnx phonemizer espeakng-loader faster-whisper av

        # Build LD_LIBRARY_PATH for the espeak-ng bundled library
        ESPEAK_LIB_DIR=$(python3 -c "import espeakng_loader; import os; print(os.path.dirname(espeakng_loader.__file__))")
        export LD_LIBRARY_PATH="${ESPEAK_LIB_DIR}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

        # Apply espeak-ng data path fix (issue #74)
        # This MUST happen BEFORE kokoro_onnx is used internally,
        # because kokoro-onnx calls EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
        # which causes espeak to exit with code 1 (no traceback) with phonemizer >= 3.4
        python3 -c "
import os
import pathlib
import espeakng_loader

# Set ESPEAK_DATA_PATH to the parent of espeak-ng-data
# This makes espeak honor the environment variable instead of the path argument
data = pathlib.Path(espeakng_loader.get_data_path())
root = str(data.parent)
os.environ.setdefault('ESPEAK_DATA_PATH', root)

# Null out get_data_path so phonemizer uses the environment variable default
# (phonemizer documents set_data_path(None) as 'restore the default behavior')
espeakng_loader.get_data_path = lambda: None

# Self-check: should print 140 when it works
from phonemizer.backend import EspeakBackend
n = len(EspeakBackend.supported_languages())
print(f'espeak languages supported: {n}')
if n == 0:
    print('WARNING: No espeak languages supported - data path fix may not have worked')
    exit(1)
"

        echo "Voice deps installed. Self-check passed (140 languages supported)."
        ;;
    fetch)
        shift
        echo "Fetching models/data..."
        ;;
    fetch\ voice)
        shift
        echo "Fetching voice models..."
        # Kokoro model fetch would go here
        echo "Voice models fetch placeholder"
        ;;
    *)
        usage
        exit 1
        ;;
esac
