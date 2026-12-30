#!/usr/bin/env python3
"""
core/tts/tts.py - Text-to-Speech entry point for nexus-hub-145

Fixes the espeak-ng data path issue described in issue #74:
- EspeakWrapper.set_data_path() is ignored with phonemizer >= 3.4
- ESPEAK_DATA_PATH must be pure ASCII; use 8.3 short name on Windows
- Before kokoro_onnx import, set ESPEAK_DATA_PATH to parent of espeak-ng-data
  and null out get_data_path to restore default (env-var honored behavior)
# LD_LIBRARY_PATH must be set by the caller
"""

import os
import pathlib
import subprocess

# --- espeak-ng data path fix (issue #74) ---
# This must run BEFORE kokoro_onnx is imported, because kokoro-onnx
# calls EspeakWrapper.set_data_path(espeakng_loader.get_data_path()) which
# causes espeak to exit with code 1 (no traceback).

def _fix_espeak_data_path():
    """Fix espeak-ng data path for phonemizer >= 3.4 compatibility.

    Sets ESPEAK_DATA_PATH to the parent of espeak-ng-data and nulls
    get_data_path so phonemizer falls back to the environment variable
    default (honored by espeak-ng builds).  On Windows, attempts to convert
    non-ASCII paths to 8.3 short names to avoid "Illegal byte sequence"
    errors.

    This is best-effort: if espeakng_loader is not yet installed the
    function silently returns and the fix will be re-applied when speak()
    is next called.
    """
    try:
        import espeakng_loader
        data = pathlib.Path(espeakng_loader.get_data_path())
        # data is .../espeakng_loader/espeak-ng-data
        root = str(data.parent)
        if os.name == "nt" and not root.isascii():
            # Windows: use 8.3 short name via GetShortPathNameW
            # to avoid espeak-ng exit with non-ASCII paths (issue #74)
            try:
                import ctypes
                kernel32 = ctypes.windll.kernel32
                buf_size = 260
                short_path = ctypes.create_buffer(buf_size)
                result = kernel32.GetShortPathNameW(
                    ctypes.c_wchar_p(root), short_path, buf_size
                )
                if result > 0:
                    root = short_path.value
            except Exception:
                pass
        # Set ESPEAK_DATA_PATH to the parent directory (espeak-ng-data's parent)
        # This makes espeak honor the environment variable instead of the path argument
        os.environ.setdefault("ESPEAK_DATA_PATH", root)
        # Null out get_data_path so phonemizer uses the environment variable default
        # (phonemizer documents set_data_path(None) as "restore the default behavior")
        espeakng_loader.get_data_path = lambda: None

        # Verify the fix: phonemizer should now report 140 supported languages
        from phonemizer.backend import EspeakBackend
        n = len(EspeakBackend.supported_languages())
        if n != 140:
            import sys
            print(
                f"WARNING: _fix_espeak_data_path() did not achieve expected 140 languages "
                f"(got {n}), data path fix may not be effective",
                file=sys.stderr,
            )
    except ImportError:
        # espeakng_loader not yet installed; fix will run when it is
        pass
    except Exception:
        # Best-effort fix; don't break TTS if something goes wrong
        pass


# Apply the fix immediately at module import time
_fix_espeak_data_path()


def speak(text, language="en-us", voice=None):
    """
    Synthesize speech from text using espeak-ng via phonemizer.

    Args:
        text: The text to synthesize (str or list of str)
        language: Language code (e.g., "en-us", "pt-br")
        voice: Optional voice name

    Returns:
        bytes: Raw audio output (approximated via phonemizer text output;
               actual audio synthesis requires espeak-ng installed)
    """
    from phonemizer.backend import EspeakBackend

    # Ensure the data path fix is applied
    _fix_espeak_data_path()

    backend = EspeakBackend(language, preserve_punctuation=True)
    # phonemize expects a list of strings
    if isinstance(text, str):
        text = [text]
    phonemes = backend.phonemize(text)
    # Return phonemized text; actual audio would require espeak-ng synthesis
    # For now, return the phoneme string as bytes
    result = "".join(phonemes).encode("utf-8") if phonemes else b""
    return result


def supported_languages():
    """Return number of supported espeak languages."""
    from phonemizer.backend import EspeakBackend
    return len(EspeakBackend.supported_languages())


if __name__ == "__main__":
    # Simple CLI demo
    import argparse
    parser = argparse.ArgumentParser(description="TTS synthesis demo")
    parser.add_argument("text", help="Text to synthesize")
    parser.add_argument("--language", default="en-us", help="Language code")
    parser.add_argument("--out", help="Output file path (phonemized text)")
    args = parser.parse_args()

    audio = speak(args.text, args.language)
    if args.out:
        with open(args.out, "wb") as f:
            f.write(audio)
        print(f"Phonemized text written to {args.out}")
    else:
        print(f"Phonemized {len(audio)} bytes: {audio.decode('utf-8', errors='replace')[:100]}")
