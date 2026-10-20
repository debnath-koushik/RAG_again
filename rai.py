from colorama import init
from PIL import Image
import logging
import warnings
import os
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import requests
import tempfile
import pygame
import sys
import time
import threading


# Suppress Python warnings and non-critical logging
warnings.filterwarnings("ignore")
logging.disable(logging.CRITICAL)


init(autoreset=True)

ASCII_CHARS = "@%#*+=-:. "

def time_sleep(seconds):
    time.sleep(seconds)


def image_to_ascii(image_path, width=100, colored=True):
    image = Image.open(image_path).convert("RGB")

    # Resize while preserving aspect ratio
    height = max(
        1,
        int(image.height * width / image.width * 0.45)
    )
    image = image.resize((width, height))

    output = []

    for y in range(height):
        line = []

        for x in range(width):
            r, g, b = image.getpixel((x, y))

            # Convert brightness to an ASCII character
            brightness = 0.299 * r + 0.587 * g + 0.114 * b
            index = int(brightness / 256 * len(ASCII_CHARS))
            char = ASCII_CHARS[index]

            if colored:
                char = f"\033[38;2;{r};{g};{b}m{char}\033[0m"

            line.append(char)

        output.append("".join(line))

    return "\n".join(output)


def play_music(file_id):
    url = f"https://drive.google.com/uc?export=download&id={file_id}"
    temp_path = None

    try:
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()

        with tempfile.NamedTemporaryFile(
            delete=False, suffix=".mp3"
        ) as f:
            temp_path = f.name

            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

        # Initialize and play music without redirecting terminal output
        pygame.mixer.init()
        pygame.mixer.music.load(temp_path)
        pygame.mixer.music.play()

        # Keep waiting without blocking the main animation
        while pygame.mixer.music.get_busy():
            time.sleep(0.2)

    except Exception as e:
        # Report errors to a log file, not the animation terminal
        with open("music_error.log", "a", encoding="utf-8") as log:
            log.write(f"{type(e).__name__}: {e}\n")

    finally:
        try:
            pygame.mixer.quit()
        except Exception:
            pass

        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass


def print_text(text, time_delay=0.1):
    for t in text:
        print(t, end='', flush=True)
        time_sleep(time_delay)


def teddy():
    print('\033[1;31m( )_( )                            														    ( )_( )')
    time_sleep(1)
    print(
        '(\033[0m  •_• \033[1;31m)                                  													   ( \033[0m•_•  \033[1;31m)')
    time_sleep(1)
    print('(")___(")                                													  (")___(")')
    time_sleep(1)
    print(
        '(\033[0mO\033[1;31m)___(\033[0mO\033[1;31m)                                													  (\033[0mO\033[1;31m)___(\033[0mO\033[1;31m)\033[0m')
    time_sleep(1)

def countdown(seconds):
    text = (f"It will wait {seconds} seconds... ")
    for t in text:
        sys.stdout.write(t)
        sys.stdout.flush()
        time_sleep(0.2)

    for i in range(seconds-1, -1, -1):
        sys.stdout.write(f"\rIt will wait {i} seconds... ")
        sys.stdout.flush()
        time_sleep(1)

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



loading = ("Loading please wait...")
print_text(loading)

time_sleep(3)

msg = ("\n\n\nPlease set the terminal/command prompt to maximized mode for better experience")
print_text(msg)

# time_sleep(3)

print('\n')
countdown(10)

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

printz(result)

wish = ("\n\n\n\n			            Not everyone around you can make you laugh when you don’t even feel like smiling\n		        Not everyone around you can make you feel better just by listening to you\n	                                Not everyone around you can promise they’ll always be there—and truly mean it\n		                Not everyone around you can turn your life on earth into something that feels like paradise\n				                    That’s why the ones who can are so rare…\n\n\n				                 And I’m grateful to have you in my life (◕‿◕)")

print_text(wish)
time_sleep(2)

loading = ("\n\n\nLoading wait...")
print_text(loading)

print('\n\n\n')
print("\033[1;33m")
print_text(hbd, 0.03)
print("\033[0m")

time_sleep(1)

wish2 = ("\n\n\n				                    On your birthday, I wanted to give you something truly beautiful\n					     But then I realized nothing could ever compare to you\n				                     Because you are already the most precious and beautiful gift\n				     	                     So how could I ever give you… you?")
print_text(wish2)
time_sleep(2)

cake = ("\n\n\nWait for the cake and candles <(￣︶￣)> \nHope you enjoy it(－ｏ⌒)") #\n( ͡• ͜ʖ ͡• ) ( ͡• ͜ʖ ͡• ) ( ͡• ͜ʖ ͡• )
print_text(cake, 0.2)

time_sleep(2)

print('\n\n\n')

teddy()

print('\n\n\n')
# Candles (flame + sticks)
# bright yellow flame
print("\033[1;33m                                                                      * * * * * \033[0m")
time_sleep(1)

# candle sticks
print("\033[33m                                                                      / / / / / \033[0m")
time_sleep(1)

# red tops
print("\033[31m                                                                      # # # # #\033[0m")
time_sleep(1)

print("\033[1;31m                                                                     _ _ _ _ _ _")
time_sleep(1)

print("                                                                    (_* * * * *_)")
time_sleep(1)

print("                                                                   _(_._._._._._)_")
time_sleep(1)

print(
    "                                                                  {_  \033[0mH A P P Y\033[1;31m  _}\033[0m")
time_sleep(1)

print(
    "\033[1;33m                                                                 _{_._._._._._._._}_")
time_sleep(1)

print(
    "                                                                {_ \033[0mB I R T H D A Y\033[1;33m _}")
time_sleep(1)

print(
    "                                                            .---{_._._._._._._._._._}---.")
time_sleep(1)

print(
    "                                                          (.  ******* \033[0mA N G E L\033[1;33m *******  .)\033[0m")
time_sleep(1)

# Bottom decoration (soft yellow, not too loud)
print("\033[33m                                                             ~~~~~~~~~~~~~~~~~~~~~~~~~~~\033[0m")
time_sleep(1)

print('\n\n\n')

teddy()

time_sleep(2)


name = ("\n\n						               Have a great day dear...ᵔᴥᵔ\n					                   Many many happy returns of the day")
print_text(name, 0.2)


end = ("\n\n							                  END")
print_text(end, 0.2)


input("\n\n\nPress Enter to exit...")