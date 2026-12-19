from contextlib import contextmanager
import atexit
import logging
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import warnings
from pathlib import Path

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
warnings.filterwarnings("ignore")
logging.disable(logging.CRITICAL)

try:
    import pygame
    import requests
    from colorama import just_fix_windows_console
    from PIL import Image
except ImportError as e:
    sys.exit(f"Missing or outdated package: {e}\n"
             "Run: python -m pip install -U pillow colorama requests pygame")

just_fix_windows_console()
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = Path(__file__).resolve().parent
ASCII_CHARS = "@%#*+=-:. "
USE_256 = os.environ.get("TERM_PROGRAM") == "Apple_Terminal"


def strip_id3(path):
    """Remove ID3 tags from an MP3 so the audio library has nothing to complain about."""
    with open(path, "rb") as f:
        data = f.read()
    start = 0
    while data[start:start + 3] == b"ID3" and len(data) >= start + 10:
        size = ((data[start + 6] & 0x7F) << 21 | (data[start + 7] & 0x7F) << 14
                | (data[start + 8] & 0x7F) << 7 | (data[start + 9] & 0x7F))
        footer = 10 if data[start + 5] & 0x10 else 0
        start += 10 + size + footer
    end = len(data)
    if end - start >= 128 and data[end - 128:end - 125] == b"TAG":
        end -= 128
    with open(path, "wb") as f:
        f.write(data[start:end])

@contextmanager
def silence_stderr():
    """Hide messages printed by C libraries (works on Windows, Mac and Linux)."""
    try:
        sys.stderr.flush()
        saved = os.dup(2)
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, 2)
        os.close(devnull)
    except OSError:
        yield
        return
    try:
        yield
    finally:
        os.dup2(saved, 2)
        os.close(saved)

def _quiet_exit(exc_type, exc, tb):
    if issubclass(exc_type, KeyboardInterrupt):
        print("\033[0m\nStopped.")
    else:
        sys.__excepthook__(exc_type, exc, tb)


sys.excepthook = _quiet_exit
atexit.register(lambda: print("\033[0m", end="", flush=True))


def time_sleep(seconds):
    time.sleep(seconds)


# def color_code(r, g, b):
#     if USE_256:
#         n = 16 + 36 * round(r / 255 * 5) + 6 * \
#             round(g / 255 * 5) + round(b / 255 * 5)
#         return f"\033[38;5;{n}m"
#     return f"\033[38;2;{r};{g};{b}m"
def color_code(r, g, b):
    if not USE_256:
        return f"\033[38;2;{r};{g};{b}m"

    levels = (0, 95, 135, 175, 215, 255)

    def near(v):
        return min(range(6), key=lambda i: abs(levels[i] - v))

    ri, gi, bi = near(r), near(g), near(b)
    cube = (levels[ri], levels[gi], levels[bi])

    gray_i = min(23, max(0, round(((r + g + b) / 3 - 8) / 10)))
    gray_v = 8 + 10 * gray_i

    def dist(c):
        return (r - c[0]) ** 2 + (g - c[1]) ** 2 + (b - c[2]) ** 2

    if dist((gray_v,) * 3) < dist(cube):
        return f"\033[38;5;{232 + gray_i}m"
    return f"\033[38;5;{16 + 36 * ri + 6 * gi + bi}m"

def image_to_ascii(image_path, width=100, colored=True):
    path = BASE_DIR / image_path
    try:
        with Image.open(path) as source:
            image = source.convert("RGB")
    except OSError as e:
        return f"[Could not open {path}: {e}]"

    width = max(20, min(width, shutil.get_terminal_size(
        (width + 1, 40)).columns - 1))
    height = max(1, int(image.height * width / image.width * 0.45))
    image = image.resize((width, height))

    output = []
    for y in range(height):
        line = []
        for x in range(width):
            r, g, b = image.getpixel((x, y))
            brightness = 0.299 * r + 0.587 * g + 0.114 * b
            char = ASCII_CHARS[int(brightness / 256 * len(ASCII_CHARS))]
            if colored:
                char = f"{color_code(r, g, b)}{char}\033[0m"
            line.append(char)
        output.append("".join(line))

    return "\n".join(output)


_stop_music = threading.Event()


def _log_music_error(e):
    try:
        with open(BASE_DIR / "music_error.log", "a", encoding="utf-8") as log:
            log.write(f"{type(e).__name__}: {e}\n")
    except OSError:
        pass


def play_music(file_id):
    url = f"https://drive.google.com/uc?export=download&id={file_id}"
    temp_path = None

    def cleanup():
        _stop_music.set()
        try:
            pygame.mixer.quit()
        except Exception:
            pass
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass

    atexit.register(cleanup)

    try:
        with requests.get(url, stream=True, timeout=30) as response:
            response.raise_for_status()
            if "text/html" in response.headers.get("Content-Type", ""):
                raise RuntimeError("Drive returned a web page, not audio. "
                                   "Set sharing to 'Anyone with the link'.")
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as f:
                temp_path = f.name
                for chunk in response.iter_content(chunk_size=8192):
                    if _stop_music.is_set():
                        return
                    f.write(chunk)

            strip_id3(temp_path)

            with silence_stderr():
                pygame.mixer.init()
                pygame.mixer.music.load(temp_path)
                pygame.mixer.music.play()

        while not _stop_music.is_set() and pygame.mixer.music.get_busy():
            time.sleep(0.2)
    except Exception as e:
        if not _stop_music.is_set():
            _log_music_error(e)
    finally:
        cleanup()


def print_text(text, time_delay=0.05):
    for t in text:
        print(t, end='', flush=True)
        time_sleep(time_delay)


TOKEN = re.compile(r"((?:\033\[[0-9;]*m)*)(.)((?:\033\[0m)?)")


def print_img(text, time_delay=0.01):
    for line in text.splitlines():
        for match in TOKEN.finditer(line):
            print(match.group(0), end='', flush=True)
            time.sleep(time_delay)
        print()


def countdown(seconds):
    print_text(f"It will wait {seconds} seconds... ", 0.2)
    for i in range(seconds - 1, -1, -1):
        sys.stdout.write(f"\r\033[2KIt will wait {i} seconds... ")
        sys.stdout.flush()
        time_sleep(1)


def teddy():
    print('\033[1;31m( )_( )                            														    ( )_( )')
    time_sleep(0.3)
    print(
        '(\033[0m  •_• \033[1;31m)                                  													   ( \033[0m•_•  \033[1;31m)')
    time_sleep(0.3)
    print('(")___(")                                													  (")___(")')
    time_sleep(0.3)
    print(
        '(\033[0mO\033[1;31m)___(\033[0mO\033[1;31m)                                													  (\033[0mO\033[1;31m)___(\033[0mO\033[1;31m)\033[0m')
    time_sleep(0.3)


eye = (
    """
    @@@@@@@@%#####%@@@%%%@@@@@@@#**+++==============-----------------------:::::::::::::::---------==+++**++*#*#%@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
    @@@@@@@@%##%#%@@%%#%%@@@@@@@%**++++============-----------------------::::::::::::::::::::::::---==++***++***#%@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
    @@@@@@@@@%#%#%@%%%%@@@@@@@@@%#*++++===========-----------------------::::::::::::::::::::::::::---===+##+++***##%%@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
    @@@@@@@@@%%%#%@%#%%%%@@@@@@@%#**+++=========-----------------------:::::::::::::::::::::::::::----=+**#%%##++++*#%%%%%@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
    @@@@@@@@@@##%%@%##%%%@@@@@@@%#**+++========------------------------::::::::::::::::::::::::---====++***##%%%%##*+*#%#%%%%@@@@@@@@@@@@@@@@@@@@@@@@@@@@
    @@@@@@@@@@%#%%%%###%%@@@@@@@%#**+++=======------------------------::::::::::::::::::::::---======+++++++**######****###%%%%%%@@@@@@@@@@@@@@@@@@@@@@@@
    @@@@@@@@@@%%#%%####%@@@@@@@@%##*+++======-------------------------::::::::::::::::---=+++++++++==-------====+*##*******####%%%%%@@@@@@@@@@@@@@@@@@@@@
    @@@@@@@@@@%%%%%%###%@%@@@@@@%##*++======-------------------------::::::::::::--==+**####****+=-------------==++*#####******###%%%%%@@@@@@@@@@@@@@@@@@
    @@@@@@@@@@%%@#@%##*#%@@@@@@@%***++=======---------------------------:::----=+*######*###*=------------------====++**#**********##%%%@@@@@@@@@@@@@@@@@
    @@@@@@@@@@@%@%%@##%##@@@@@@@@#*+++=======-------------------------------===++**##****++=--------------------=======++***********#%%%%%@@@@@@@@@@@@@@@
    @@@@@@@@@@@%%%%@%#%%#%@@@@@@@#*++=======------------------------------====+++***+++=====------------===============+++++**********###%%@@@@@@@@@@@@@@
    @@@@@@@@@@@%%@%%%#%@%#@@@@@@@@%#*++=====-------------==-----------==========++++=====================++++++=============++++++*******##%@@@@@@@@@@@@@
    @@@@@@@@@@@@@@@@@%%@@%@@@@@@@@@@%%%#*++++=====--------------------=================+++++++========++++++++++++++==============+++++++**#%%@@@@@@@@@@@
    @@@@@@@@@@@@@@@@@%%@@@%@@@@@@@@@@@@@@@###**+======-----------------==============++++++++++*##%%%%@@%%###****+++++++===-----======+++++**#@@@@@@@@@@@
    @@@@@@@@@@@@@@@@%%%@@@@@@@@@@@@@@@@@@@%%%%##**+=====---------------============++++++++*#%@@@@@%%@@@@@@@@%%%##****+===---------========++*#%@@@@@@@@@
    @@@@@@@@@@@@@@@@@%%%@@@@@@@@@@%#******########***++=====-------------======+++++++++*#%%#+#%%%%@@%%%##+++##%%%#*+====-----------========++*%@@@@@@@@%
    @@@@@@@@@@@@@@@@@%@%@@@@@@@@@@#**++++++++++*********++===-----:------====++++++++++*##*=::-*##%%%%###+=++*****++===-------------=========++#%@@@@@%%@
    @@@@@@@@@@@@@@@@@@%@@@@@@@@@@@%#**++++++++++++++*******+==----:::----=====+++++++**#+--:::::=*#####*******++++===----------------=========+#@@@@@@%%@
    @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@%###****##%%%%#*+==+++***+==---::::----=====+++++***++===----==+++++**++++++====------------------=========+*@@@@%%###
    @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@%%@@@@##%%@@@%%%##*==+**+==--::::-----=======++*******++**+**+*+++++++======---------------------========+*%@@@@%**+
    @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@%+--=*%%%@@%%##*====+*+=--::::------=======+++++++++++++++=++=========------------------------=======++*#@@@@*+++
    @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@%+=--=#%%%%%##*+=++++++=---:::-------========+++++++++=============----------------------------======++*#%@@@#***
    @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@%+=---=*###*+======+++=----:---------=======================----------------------------------=====++**##%#%*===
    @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@%#+++*****++========++=---------------=======-====--------------------------------------------=====++*##%%##+---
    @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@%%#***+++++=======+==-----------------------------------------------:::::-------------------=====++**##%#*+=--
    @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@%#**++++++=======++==-------------------------------------------:::::::::-------------------=====+***##%#*#*++
    @@@@@%%%@@@@@@@@@@@@@@@@@@@@@@@@@@@@@%###*+++++=========++===----------------------------------------::::::::::::------------------====+++**##%%#@@@@
    @@@@%%*#%@@@@@@@@@@@@@@@@@@@@@@@@@@@@%**++++============++===-----------------------:::------------:::::::::::::-------------------====+++***#%%%@@@@
    @@@@@%*#%%@@@@@@@@@@@@@@@@@@@@@@@@@@@#*+++==============++===-----------------------::-----------:::::::::::::::------------------=====+++***#%@@@@@@     
"""
)

hbd = (
    """
				                   0))     0))      0)       0)))))))  0)))))))  0))      0))
				                   0))     0))     0) ))     0))    0))0))    0)) 0))    0))
				                   0))     0))    0)  0))    0))    0))0))    0))  0)) 0))
				                   0)))))) 0))   0))   0))   0)))))))  0)))))))      0))
				                   0))     0))  0)))))) 0))  0))       0))           0))
				                   0))     0)) 0))       0)) 0))       0))           0))
				                   0))     0))0))         0))0))       0))           0))


		                     0)) 0))   0)) 0)))))))    0))) 0))))))0))     0))0)))))          0)       0))     0))
		                     0)    0)) 0)) 0))    0))       0))    0))     0)) 0)   0))      0) ))      0))   0))
		                     0)     0))0)) 0))    0))       0))    0))     0)) 0)    0))    0)  0))      0)) 0))
		                     0))) 0)   0)) 0) 0))           0))    0)))))) 0)) 0)    0))   0))   0))       0))
		                     0)     0))0)) 0))  0))         0))    0))     0)) 0)    0))  0)))))) 0))      0))
		                     0)      0)0)) 0))    0))       0))    0))     0)) 0)   0))  0))       0))     0))
		                     0)))) 0)) 0)) 0))      0))     0))    0))     0))0)))))    0))         0))    0))


				                                O)))))))          O)       O))
				                                O))    O))       O) ))     O))
				                                O))    O))      O)  O))    O))
				                                O) O))         O))   O))   O))
				                                O))  O))      O)))))) O))  O))
				                                O))    O))   O))       O)) O))
				                                O))      O))O))         O))O))
"""
)

recommendation = ("Please set the terminal/command prompt to maximized mode for better experience")
print("\033[1;31m", end="")
print_text(recommendation)
print("\033[0m", end="")

time_sleep(1)

msg = """\n\n\n
Hii, what's up!!

I hope you're doing well and enjoying your everyday life ❤️

I don't know if you'll ever see this, but there's something I wanted to share with you...

I know we don't talk anymore, and maybe things aren't the same as they used to be. But back when we were talking, I made something special for your birthday. I put my heart into making this, with you in my thoughts

I don't know whether you'll like it or how you'll feel when you see it, but I genuinely hope it brings a little smile to your face

Maybe this would have meant even more if things had turned out differently, if we were still close, if we were together

And there's something else I wanted to say...

Sorry I didn't hear the whole story from you that day. Maybe you got upset after seeing my messages, so I thought I'd ask you about it later. But, it was already too late. You had blocked me, and even though I wanted to talk to you, you weren't willing to talk to me.

I won't lie; I wish things had turned out differently. But it's okay. Things don't always turn out the way we imagine



Alright, enough of my nonsense...

I just hope you like it. Take care of yourself. ❤️"""
print("\033[1;33m", end="")
print_text(msg)
print("\033[0m", end="")

# time_sleep(3)

print('\n')
# countdown(10)

loading = ("\n\n\nLoading...")
print_text(loading)

time_sleep(3)

# 🔹 Start music in background thread
music_thread = threading.Thread(
    target=play_music,
    args=("1twq-i-YjdXhcmdSRQhxk6PH24hfXAPDy",),
    daemon=True
)
music_thread.start()

# print('\n\n\n')
# print_text(eye, 0.01)
print('\n\n\n')

result = image_to_ascii(
    "rai.jpg",
    width=155,
    colored=True
)

print_img(result)

wish = ("\n\n\n\n			            Not everyone around you can make you laugh when you don’t even feel like smiling\n		        Not everyone around you can make you feel better just by listening to you\n	                                Not everyone around you can promise they’ll always be there—and truly mean it\n		                Not everyone around you can turn your life on earth into something that feels like paradise\n				                    That’s why the ones who can are so rare…\n\n\n				                 And I’m grateful to have you in my life (◕‿◕)")

print_text(wish)
time_sleep(2)

loading = ("\n\n\nLoading...")
print_text(loading)

time_sleep(1)

print('\n\n\n')
print("\033[1;33m")
print_text(hbd, 0.03)
print("\033[0m")

time_sleep(1)

wish2 = ("\n\n\n				                    On your birthday, I wanted to give you something truly beautiful\n					     But then I realized nothing could ever compare to you\n				                     Because you are already the most precious and beautiful gift\n				     	                     So how could I ever give you… you?")
print_text(wish2)

# \n( ͡• ͜ʖ ͡• ) ( ͡• ͜ʖ ͡• ) ( ͡• ͜ʖ ͡• )
cake = ("\n\n\nWait for the cake and candles <(￣︶￣)> \nHope you enjoy it(－ｏ⌒)")
print_text(cake, 0.2)

time_sleep(2)

print('\n\n\n')

teddy()

print('\n\n\n')
# Candles (flame + sticks)
# bright yellow flame
print("\033[1;33m                                                                      * * * * * \033[0m")
time_sleep(0.3)

# candle sticks
print("\033[33m                                                                      / / / / / \033[0m")
time_sleep(0.3)

# red tops
print("\033[31m                                                                      # # # # #\033[0m")
time_sleep(0.3)

print("\033[1;31m                                                                     _ _ _ _ _ _")
time_sleep(0.3)

print("                                                                    (_* * * * *_)")
time_sleep(0.3)

print("                                                                   _(_._._._._._)_")
time_sleep(0.3)

print(
    "                                                                  {_  \033[0mH A P P Y\033[1;31m  _}\033[0m")
time_sleep(0.3)

print(
    "\033[1;33m                                                                 _{_._._._._._._._}_")
time_sleep(0.3)

print(
    "                                                                {_ \033[0mB I R T H D A Y\033[1;33m _}")
time_sleep(0.3)

print(
    "                                                            .---{_._._._._._._._._._}---.")
time_sleep(0.3)

print(
    "                                                          (.  ******* \033[0mA N G E L\033[1;33m *******  .)\033[0m")
time_sleep(0.3)

# Bottom decoration (soft yellow, not too loud)
print("\033[33m                                                             ~~~~~~~~~~~~~~~~~~~~~~~~~~~\033[0m")
time_sleep(0.3)

print('\n\n\n')

teddy()

time_sleep(0.3)


wish = ("\n\n						               Have a great day dear...ᵔᴥᵔ\n					                   Many many happy returns of the day\n                                         I wish you happiness, peace, and all the good things life has to offer.")
print_text(wish, 0.02)


input("\n\n\nPress Enter to exit...")
