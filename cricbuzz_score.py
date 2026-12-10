import re
import time
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


def capture_live_score():
    match_query = "South Africa Women vs India Women, One-off Test"

    with sync_playwright() as p:
        # Launch browser (set headless=False if you want to inspect the page visually)
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/128.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()

        try:
            print("Opening Cricbuzz...")
            page.goto("https://www.cricbuzz.com/", wait_until="domcontentloaded", timeout=30000)

            # Fixed 5-second wait to allow initial dynamic scorecards to settle
            time.sleep(5)

            # Locate and click the match link on the homepage
            match_locator = page.locator(
                "a:has-text('South Africa Women vs India Women'), "
                "a[title*='South Africa Women vs India Women']"
            ).first

            if match_locator.count() > 0:
                print(f"Found match on homepage: {match_query}")
                match_locator.click()
            else:
                print("Checking Live Scores page...")
                page.goto("https://www.cricbuzz.com/cricket-match/live-scores", wait_until="domcontentloaded")
                time.sleep(5)
                fallback_locator = page.locator(
                    "a:has-text('South Africa Women vs India Women'), "
                    "a[title*='South Africa Women vs India Women']"
                ).first
                fallback_locator.wait_for(state="visible", timeout=15000)
                fallback_locator.click()

            # Wait for the match page to load and settle
            page.wait_for_load_state("domcontentloaded")
            time.sleep(5)
            print("Current URL:", page.url)

            # Wait for main content area to be visible
            page.locator("main, #page-wrapper, body").first.wait_for(state="visible", timeout=15000)

            # Find the score container by matching live/completed cricket score patterns
            # e.g., "RSAW 250/4", "INDW 312", "SA-W", "IND-W", or match status text
            score_locator = page.locator(
                "div, section"
            ).filter(
                has_text=re.compile(r"(INDW|RSAW|IND-W|SA-W|India Women|South Africa Women).*\d+", re.IGNORECASE)
            ).last

            # Fallback to extracting lines directly from the main container if needed
            main_text = page.locator("main").inner_text() if page.locator("main").count() > 0 else page.locator("body").inner_text()
            lines = [line.strip() for line in main_text.splitlines() if line.strip()]

            # Filter out navigation noise and grab the header + score lines
            score_lines = []
            capture = False
            for line in lines:
                if "South Africa Women vs India Women" in line or "RSAW" in line or "INDW" in line:
                    capture = True
                if capture:
                    score_lines.append(line)
                if len(score_lines) >= 8:
                    break

            formatted_score = " | ".join(score_lines) if score_lines else " | ".join(lines[:10])

            print("\n" + "=" * 60)
            print("MATCH:", match_query)
            print("SCORE DETAILS:", formatted_score)
            print("=" * 60 + "\n")

            # Save screenshot as score.png
            screenshot_path = "score.png"
            page.screenshot(path=screenshot_path, full_page=False)
            print(f"Screenshot saved successfully to {screenshot_path}")

        except PlaywrightTimeoutError as e:
            print(f"Timed out waiting for element: {e}")
            page.screenshot(path="score_error.png")
        except Exception as e:
            print(f"An error occurred: {e}")
        finally:
            browser.close()


if __name__ == "__main__":
    capture_live_score()