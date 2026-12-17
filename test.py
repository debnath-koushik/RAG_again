
import re
import time

from PIL import Image
from colorama import just_fix_windows_console

just_fix_windows_console()

ASCII_CHARS = "@%#*+=-:. "

# def print_text(text, time_delay=0.1):
#     for t in text:
#         print(t, end='', flush=True)
#         time.sleep(time_delay)


TOKEN = re.compile(r"((?:\033\[[0-9;]*m)*)(.)((?:\033\[0m)?)")


def print_text(text, time_delay=0.001):
    for line in text.splitlines():
        for match in TOKEN.finditer(line):
            print(match.group(0), end='', flush=True)
            time.sleep(time_delay)
        print()

def image_to_ascii(image_path, width=100, colored=True):
    image = Image.open(image_path).convert("RGB")

    # Resize while preserving aspect ratio
    height = max(1, int(image.height * width / image.width * 0.45))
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


if __name__ == "__main__":
    result = image_to_ascii("rai.jpg", width=100, colored=True)
    print_text(result)
