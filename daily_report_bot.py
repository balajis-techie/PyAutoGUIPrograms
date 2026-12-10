import re
import time
from datetime import datetime
from pathlib import Path

import pyautogui
import pyperclip
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter


WEATHER_URL = (
    "https://weather.com/en-IN/in/tamil-nadu/city/chennai/today?Goto=Redirected"
)
DETAIL_LABELS = ("Wind", "Humidity", "Air Quality", "Sunrise", "Sunset")

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.5


def extract_weather_details(page_text: str) -> dict[str, str]:
    lines = [line.strip() for line in page_text.splitlines()]
    details = {}

    def is_detail_label(line: str) -> bool:
        normalized = line.rstrip(":").strip().casefold()
        return normalized in {label.casefold() for label in DETAIL_LABELS}

    for label in DETAIL_LABELS:
        for index, line in enumerate(lines):
            if line.rstrip(":").strip().casefold() == label.casefold():
                for next_line in lines[index + 1 :]:
                    if not next_line:
                        continue
                    if is_detail_label(next_line):
                        break
                    details[label] = " ".join(next_line.split())
                    break
            else:
                match = re.match(
                    rf"^\s*{re.escape(label)}(?:\s*:\s*|\s*[|–—-]\s*|\s+)(.+?)\s*$",
                    line,
                    re.IGNORECASE,
                )
                if match:
                    value = " ".join(match.group(1).split())
                    if label == "Air Quality" and value.casefold().startswith("index"):
                        continue
                    if not value.startswith(("&", "and ")):
                        details[label] = value
            if label in details:
                break

    missing = [label for label in DETAIL_LABELS if label not in details]
    if missing:
        raise RuntimeError(
            "Could not find these weather details in the copied page text: "
            + ", ".join(missing)
        )
    return details


def run_command(command: str) -> None:
    pyautogui.hotkey("win", "r")
    time.sleep(1)
    pyperclip.copy(command)
    pyautogui.hotkey("ctrl", "v")
    pyautogui.press("enter")


def copy_weather_page_text() -> str:
    pyperclip.copy("")
    pyautogui.hotkey("ctrl", "a")
    pyautogui.hotkey("ctrl", "c")
    time.sleep(2)
    page_text = pyperclip.paste()
    if not page_text.strip():
        raise RuntimeError("Could not copy text from the weather page.")
    return page_text


def create_workbook(
    workbook_path: Path, run_time: datetime, details: dict[str, str]
) -> None:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Daily Weather"
    worksheet.append(["Date & Time", *DETAIL_LABELS])
    worksheet.append([run_time, *(details[label] for label in DETAIL_LABELS)])
    worksheet["A2"].number_format = "yyyy-mm-dd hh:mm:ss"
    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions

    for cell in worksheet[1]:
        cell.font = Font(bold=True)

    for column_index, column_cells in enumerate(worksheet.columns, start=1):
        content_width = max(
            len(str(cell.value)) for cell in column_cells if cell.value is not None
        )
        worksheet.column_dimensions[get_column_letter(column_index)].width = min(
            max(content_width + 2, 12), 40
        )

    workbook.save(workbook_path)


def main() -> None:
    run_time = datetime.now()
    output_folder = Path(__file__).resolve().parent
    file_stamp = run_time.strftime("%Y-%m-%d_%H-%M-%S")
    workbook_path = output_folder / f"daily_weather_report_{file_stamp}.xlsx"
    screenshot_path = output_folder / f"daily_weather_report_{file_stamp}.png"

    print("Opening Chrome Guest mode...")
    run_command("chrome --guest")
    time.sleep(2)

    pyautogui.hotkey("ctrl", "t")
    pyperclip.copy(WEATHER_URL)
    pyautogui.hotkey("ctrl", "v")
    pyautogui.press("enter")
    print("Waiting for the weather page to load...")
    time.sleep(10)

    details = extract_weather_details(copy_weather_page_text())
    print("Weather details copied:", details)

    create_workbook(workbook_path, run_time, details)

    if not workbook_path.is_file():
        raise RuntimeError(f"Could not create the Excel workbook at {workbook_path}")

    print("Opening the saved report in Microsoft Excel...")
    run_command(f'excel "{workbook_path}"')
    time.sleep(10)
    pyautogui.hotkey("win", "up")
    pyautogui.hotkey("ctrl", "home")
    time.sleep(2)
    pyautogui.screenshot().save(str(screenshot_path))
    if not screenshot_path.is_file():
        raise RuntimeError(f"Could not save the screenshot to {screenshot_path}")

    print(f"Excel report saved to: {workbook_path}")
    print(f"Screenshot saved to: {screenshot_path}")
    print("Closing Excel and returning to VS Code...")
    pyautogui.hotkey("alt", "f4")
    time.sleep(2)
    pyautogui.hotkey("alt", "tab")


if __name__ == "__main__":
    main()
