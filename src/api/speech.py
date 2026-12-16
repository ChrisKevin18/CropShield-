"""Local speech fallback. eSpeak uses a single process-wide callback and voice."""
import ctypes as c
import io
import wave
from functools import lru_cache
from threading import Lock
from pydantic import BaseModel, Field

_lock = Lock()
_callback = c.CFUNCTYPE(c.c_int, c.c_void_p, c.c_int, c.c_void_p)


class Speech(BaseModel):
    language: str = Field(pattern="^(en|hi|kn|te|ml|ta)$")
    text: str = Field(min_length=1, max_length=3000)


@lru_cache(maxsize=1)
def engine():
    from espeakng_loader import get_library_path, get_data_path
    lib = c.CDLL(get_library_path())
    lib.espeak_Initialize.argtypes = [c.c_int, c.c_int, c.c_char_p, c.c_int]
    rate = lib.espeak_Initialize(2, 0, get_data_path().encode(), 0x8000)
    if rate <= 0:
        raise RuntimeError("Speech data unavailable")
    lib.espeak_SetSynthCallback.argtypes = [_callback]
    lib.espeak_SetSynthCallback.restype = None
    lib.espeak_SetVoiceByName.argtypes = [c.c_char_p]
    lib.espeak_Synth.argtypes = [c.c_char_p, c.c_size_t, c.c_uint, c.c_int, c.c_uint,
                                c.c_uint, c.c_void_p, c.c_void_p]
    return lib, rate


def synthesize(request):
    pcm = bytearray()

    @_callback
    def receive(samples, count, events):
        if samples and count > 0:
            pcm.extend(c.string_at(samples, count * 2))
        return 0

    with _lock:
        lib, rate = engine()
        lib.espeak_SetSynthCallback(receive)
        try:
            data = request.text.replace("\x00", " ").encode("utf8")
            if lib.espeak_SetVoiceByName(request.language.encode()) or lib.espeak_Synth(
                    data, len(data)+1, 0, 1, 0, 1, None, None) or not pcm:
                raise RuntimeError("Speech unavailable")
        finally:
            lib.espeak_SetSynthCallback(_callback())
    output = io.BytesIO()
    with wave.open(output,"wb") as wav:
        wav.setparams((1,2,rate,0,"NONE","NONE"))
        wav.writeframes(pcm)
    return output.getvalue()
