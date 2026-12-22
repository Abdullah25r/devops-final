"""Selenium WebDriver: catalogue, review persistence, cart, checkout and login."""
import argparse
import json
import os
import sys
import uuid
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import ROOT, now, read_env, write_report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8080")
    parser.add_argument("--headful", action="store_true", help="Show Chrome while the test runs.")
    parser.add_argument("--browser-binary", default=os.environ.get("CHROME_BINARY"))
    parser.add_argument("--driver-path", default=os.environ.get("CHROMEDRIVER"))
    args = parser.parse_args()
    base = args.url.rstrip("/")
    env = read_env()
    password = os.environ.get("ADMIN_PASSWORD", env.get("ADMIN_PASSWORD"))
    username = os.environ.get("ADMIN_NAME", env.get("ADMIN_NAME", "admin"))
    if not password: raise RuntimeError("Run setup first or provide ADMIN_PASSWORD for the deployed application.")
    options = webdriver.ChromeOptions()
    options.page_load_strategy = "eager"
    if not args.headful: options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,1000")
    options.add_argument("--disable-dev-shm-usage")
    if hasattr(os, "geteuid") and os.geteuid() == 0: options.add_argument("--no-sandbox")
    if args.browser_binary: options.binary_location = args.browser_binary
    service = Service(executable_path=args.driver_path) if args.driver_path else Service()
    report = {"timestamp": now(), "url": base, "checks": [], "test_data": "Synthetic lab records only."}
    driver = None
    screenshots = ROOT / "reports/selenium"
    screenshots.mkdir(parents=True, exist_ok=True)
    def passed(name):
        report["checks"].append({"name": name, "result": "PASS"})
        print("PASS:", name)
    try:
        driver = webdriver.Chrome(service=service, options=options)
        driver.set_page_load_timeout(60)
        # React can replace elements while they are being read. Look them up again.
        wait = WebDriverWait(driver, 40, ignored_exceptions=[StaleElementReferenceException])
        driver.get(base + "/products")
        wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="products-heading"]')))
        wait.until(lambda browser: len(browser.find_elements(By.CSS_SELECTOR, '[data-testid="product-card"]')) >= 2)
        driver.save_screenshot(str(screenshots / "01-products.png"))
        passed("The deployed catalogue renders product cards and its heading")
        links = [element.get_attribute("href") for element in driver.find_elements(By.CSS_SELECTOR, '[data-testid="product-link"]')]
        driver.get(links[0])
        wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="product-name"]')))
        marker = "Selenium review " + uuid.uuid4().hex[:10]
        name = wait.until(EC.visibility_of_element_located((By.ID, "commentUser")))
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", name)
        name.send_keys("Selenium lab")
        driver.find_element(By.ID, "commentText").send_keys(marker)
        driver.find_element(By.CSS_SELECTOR, '[data-testid="submit-review"]').click()
        wait.until(lambda browser: any(marker in element.text for element in browser.find_elements(By.CSS_SELECTOR, '[data-testid="review-item"]')))
        driver.refresh()
        wait.until(lambda browser: any(marker in element.text for element in browser.find_elements(By.CSS_SELECTOR, '[data-testid="review-item"]')))
        passed("A browser-submitted review remains after reloading the page")
        button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="add-to-cart"]')))
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", button)
        button.click()
        wait.until(lambda browser: len(json.loads(browser.execute_script("return localStorage.getItem('cartItems') || '[]'"))) == 1)
        driver.get(links[1])
        button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="add-to-cart"]')))
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", button)
        button.click()
        wait.until(lambda browser: len(json.loads(browser.execute_script("return localStorage.getItem('cartItems') || '[]'"))) == 2)
        driver.refresh()
        wait.until(lambda browser: len(json.loads(browser.execute_script("return localStorage.getItem('cartItems') || '[]'"))) == 2)
        passed("Different product IDs remain separate and the browser cart survives reload")
        driver.get(base + "/checkout")
        fields = {"email": f"selenium-{uuid.uuid4().hex[:8]}@example.invalid", "firstName": "Selenium", "lastName": "Test",
            "address": "Synthetic lab address", "city": "Lahore", "postalCode": "54000", "number": "03000000000"}
        for field, value in fields.items():
            element = wait.until(EC.visibility_of_element_located((By.NAME, field)))
            element.send_keys(value)
        button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="confirm-order"]')))
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", button)
        button.click()
        message = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="order-result"]')))
        assert "successfully" in message.text.lower(), message.text
        passed("Checkout submits a real order and displays its success element")
        # Wait out the original checkout redirect before navigating to the login.
        wait.until(lambda browser: browser.current_url.rstrip("/") == base)
        driver.get(base + "/admin")
        wait.until(EC.visibility_of_element_located((By.ID, "name"))).send_keys(username)
        driver.find_element(By.ID, "password").send_keys(password)
        driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()
        wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="admin-dashboard"]')))
        driver.refresh()
        wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="admin-dashboard"]')))
        driver.save_screenshot(str(screenshots / "02-admin-dashboard.png"))
        passed("Admin login and the server-side session work after a page reload")
        driver.find_element(By.XPATH, "//button[normalize-space()='Products']").click()
        wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[aria-label="Add product"]'))).click()
        product_name = "Browser CRUD " + uuid.uuid4().hex[:8]
        for field, value in {"name": product_name, "price": "1234", "description": "Synthetic browser CRUD product"}.items():
            element = driver.find_element(By.CSS_SELECTOR, f'form [name="{field}"]')
            element.clear()
            element.send_keys(value)
        Select(driver.find_element(By.NAME, "category")).select_by_value("pods")
        image = driver.find_element(By.CSS_SELECTOR, 'input[name="image"]:not([type="file"])')
        image.clear()
        image.send_keys("/img/pods1.webp")
        driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()
        wait.until(EC.alert_is_present()).accept()
        def matching_cards(browser):
            return [card for card in browser.find_elements(By.CSS_SELECTOR, '[data-testid="admin-product-card"]') if product_name in card.text]
        wait.until(matching_cards)
        card = matching_cards(driver)[0]
        button = card.find_element(By.XPATH, ".//button[normalize-space()='Delete']")
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", button)
        button.click()
        wait.until(EC.alert_is_present()).accept()
        wait.until(lambda browser: not matching_cards(browser))
        passed("Admin product creation/deletion works with a local image and no Cloudinary account")
        driver.find_element(By.XPATH, "//button[normalize-space()='Orders']").click()
        wait.until(EC.element_to_be_clickable((By.XPATH, "//button[normalize-space()='View']"))).click()
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h3[normalize-space()='Order Receipt']")))
        passed("The admin orders table and receipt render numeric PostgreSQL order IDs")
        driver.find_element(By.XPATH, "//button[normalize-space()='Dashboard']").click()
        wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="admin-dashboard"]')))
        report["instance"] = driver.execute_async_script("const done=arguments[0]; fetch('/api/instance').then(r=>r.json()).then(done).catch(e=>done({error:String(e)}));")
        driver.find_element(By.CSS_SELECTOR, 'button[aria-label="Logout"]').click()
        wait.until(EC.visibility_of_element_located((By.ID, "password")))
        driver.get(base + "/dashboard")
        wait.until(EC.visibility_of_element_located((By.ID, "password")))
        passed("Logout blocks access to the protected dashboard")
        report["result"] = "PASS"
        report["browser"] = driver.capabilities.get("browserVersion")
        print(f"All {len(report['checks'])} Selenium checks passed.")
    except Exception as error:
        report["result"] = "FAIL"
        report["error"] = str(error)
        if os.environ.get("GITHUB_ACTIONS"):
            import traceback
            line = [f.lineno for f in traceback.extract_tb(error.__traceback__) if f.filename.endswith("selenium_smoke.py")]
            detail = str(error).splitlines()[0][:300] if str(error) else ""
            print(f"::error title=Selenium failed::{type(error).__name__} at lines {line} after {len(report['checks'])} passed checks: {detail}")
        if driver:
            driver.save_screenshot(str(screenshots / "failure.png"))
        raise
    finally:
        if driver: driver.quit()
        write_report("selenium-smoke.json", report)

if __name__ == "__main__":
    try: main()
    except Exception as error:
        print("FAIL:", error, file=sys.stderr)
        sys.exit(1)
