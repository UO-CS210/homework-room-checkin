"""
Play short wav sound (without waiting to finish)
   - Success sound
   - Failure sound

"""
from pathlib import Path
import sounddevice as sd
import soundfile as sf

src = Path(__file__).resolve().parent
success_wav = src / 'audio' / 'success.wav'
failure_wav = src / 'audio' / 'failure.wav'
shutdown_wav = src / 'audio' / 'shutdown.wav'
startup_wav = src / 'audio' / 'startup.wav'

success_wav, success_rate = sf.read(success_wav)
failure_wav, failure_rate = sf.read(failure_wav)
shutdown_wav, shutdown_rate = sf.read(shutdown_wav)
startup_wav, startup_rate = sf.read(startup_wav)

def startup():
    sd.play(startup_wav)

def success():
    sd.play(success_wav)

def failure():
    sd.play(failure_wav)

def shutdown():
    sd.play(shutdown_wav)
    sd.wait()


