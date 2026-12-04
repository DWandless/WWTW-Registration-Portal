# https://dev.to/virgoalpha/keeping-your-streamlit-app-awake-using-selenium-and-github-actions-4ajd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import TimeoutException
import os

# Streamlit app URL from environment variable (or default)
STREAMLIT_URL = os.environ.get("STREAMLIT_APP_URL", "https://wwtw-registration.streamlit.app/")

WAKE_BUTTON = (By.XPATH, "//button[contains(., 'Yes, get this app back up')]")
# Streamlit Cloud serves the running app inside this iframe; it only exists once the app is up
APP_FRAME = (By.CSS_SELECTOR, "iframe[src*='/~/+/']")
APP_ROOT = (By.CSS_SELECTOR, "[data-testid='stApp']")


def page_text(driver):
    text = driver.execute_script("return document.body ? document.body.innerText : ''") or ""
    return " | ".join(line.strip() for line in text.splitlines() if line.strip())[:500]


def wait_for_app(driver, timeout):
    WebDriverWait(driver, timeout).until(EC.frame_to_be_available_and_switch_to_it(APP_FRAME))
    WebDriverWait(driver, timeout).until(EC.presence_of_element_located(APP_ROOT))
    driver.switch_to.default_content()


def main():
    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

    try:
        driver.get(STREAMLIT_URL)
        print(f"Opened {STREAMLIT_URL}")

        try:
            found = WebDriverWait(driver, 60).until(EC.any_of(
                EC.element_to_be_clickable(WAKE_BUTTON),
                EC.presence_of_element_located(APP_FRAME),
            ))
        except TimeoutException:
            print("Neither the wake-up button nor the app appeared ❌")
            print("Page text:", page_text(driver))
            exit(1)

        if found.tag_name == "button":
            print("App is asleep. Clicking wake-up button...")
            found.click()
            try:
                wait_for_app(driver, 300)
                print("App woke up and loaded ✅")
            except TimeoutException:
                print("Clicked wake-up button but the app did not load within 5 minutes ❌")
                print("Page text:", page_text(driver))
                exit(1)
        else:
            try:
                wait_for_app(driver, 60)
                print("App is already awake and loaded ✅")
            except TimeoutException:
                print("App frame appeared but the app did not load ❌")
                exit(1)

    except Exception as e:
        print(f"Unexpected error: {e}")
        exit(1)
    finally:
        driver.quit()
        print("Script finished.")

if __name__ == "__main__":
    main()
