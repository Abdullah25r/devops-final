"""Exercise real HTTP, database writes, admin protection and checkout pricing."""
import argparse
import http.cookiejar
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import now, read_env, write_report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8080")
    args = parser.parse_args()
    base = args.url.rstrip("/")
    env = read_env()
    username = os.environ.get("ADMIN_NAME", env.get("ADMIN_NAME", "admin"))
    password = os.environ.get("ADMIN_PASSWORD", env.get("ADMIN_PASSWORD"))
    if not password: raise RuntimeError("Missing ADMIN_PASSWORD. Run setup or set the test environment variable.")
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    checks = []
    report = {"timestamp": now(), "url": base, "checks": checks, "test_data": "Synthetic records only."}

    def request(path, method="GET", body=None, expected=200):
        raw = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(base + path, data=raw, method=method, headers={"Content-Type": "application/json"})
        try: response = opener.open(req, timeout=30)
        except urllib.error.HTTPError as error: response = error
        status = response.code
        value = json.loads(response.read().decode())
        if status != expected: raise AssertionError(f"{method} {path}: expected {expected}, received {status}: {value}")
        return value

    def passed(name):
        checks.append({"name": name, "result": "PASS"})
        print("PASS:", name)

    try:
        health = request("/api/health")
        assert health["status"] == "ok" and health["database"] == "connected"
        report["instance"] = health["instance"]
        passed("API health includes a live database check")
        products = request("/api/products")
        assert isinstance(products, list) and products, "No seeded products were returned."
        product = products[0]
        product_id = product["product_id"]
        assert request(f"/api/productdetails/{product_id}")["name"] == product["name"]
        assert request("/api/products/latest")
        passed("Catalogue, latest products and product detail read real database records")
        for path in ["/api/admin/dashboard-stats", "/api/admin/orders", "/api/admin/customers"]:
            request(path, expected=401)
        request("/api/products", "POST", {}, expected=401)
        request(f"/api/products/{product_id}", "DELETE", expected=401)
        passed("Administrative data and product writes reject unauthenticated requests")
        marker = "DevOps API review " + uuid.uuid4().hex[:10]
        request("/api/comments", "POST", {"product_id": product_id, "comment_text": marker, "commenter_name": "Lab test"}, expected=201)
        assert any(item["comment_text"] == marker for item in request(f"/api/comments/{product_id}"))
        request("/api/comments", "POST", {"product_id": product_id, "comment_text": ""}, expected=400)
        passed("Review submission persists and blank comments are rejected")
        request("/api/admin", "POST", {"name": username, "password": "deliberately-wrong-password"}, expected=401)
        request("/api/admin", "POST", {"name": username, "password": password})
        assert "protected" in request("/api/admin/dashboard-data")["message"]
        request("/api/admin/dashboard-stats")
        passed("Admin login creates a usable server-side session")
        record = {"name": "API test " + uuid.uuid4().hex[:8], "category": "pods", "price": 1234,
            "image": "/img/pods1.webp", "description": "Temporary synthetic CRUD record"}
        created = request("/api/products", "POST", record, expected=201)["product"]
        record["price"] = 2345
        edited = request(f"/api/products/{created['product_id']}", "PUT", record)["product"]
        assert float(edited["price"]) == 2345
        request(f"/api/products/{created['product_id']}", "DELETE")
        request(f"/api/productdetails/{created['product_id']}", expected=404)
        passed("Authenticated product creation, editing and deletion")
        bad = dict(record, price=-1)
        request("/api/products", "POST", bad, expected=400)
        passed("Invalid product prices are rejected")
        customer = {"email": f"lab-{uuid.uuid4().hex[:8]}@example.invalid", "first_name": "Lab", "last_name": "Test",
            "address": "Synthetic lab address", "city": "Lahore", "postal_code": "54000", "phone_number": "03000000000"}
        order = request("/api/checkout", "POST", {"customer": customer,
            "order": {"total_amount": 0.01, "payment_method": "cod", "payment_status": "paid"},
            "order_items": [{"product_id": product_id, "quantity": 2, "price": 0.01}]}, expected=201)
        expected_total = round(float(product["discount_price"] if product["discount_price"] is not None else product["price"]) * 2 + 5, 2)
        assert order["totalAmount"] == expected_total, "Checkout trusted a browser-supplied price."
        detail = request(f"/api/admin/orders/{order['orderId']}")
        assert detail["status"] == "pending" and detail["payment_method"] == "cod" and detail["payment_status"] == "pending"
        request(f"/api/products/{product_id}", "DELETE", expected=409)
        request(f"/api/admin/orders/{order['orderId']}/dispatch", "PUT")
        assert request(f"/api/admin/orders/{order['orderId']}")["status"] == "shipped"
        assert request("/api/admin/customers")
        passed("Checkout transaction, server-side prices, payment fields and dispatch")
        request("/api/checkout", "POST", {"customer": customer, "order_items": [{"product_id": product_id, "quantity": -1}]}, expected=400)
        passed("Invalid checkout quantities are rejected")
        request("/api/admin/logout", "POST", {})
        request("/api/admin/dashboard-stats", expected=401)
        passed("Logout invalidates the admin session")
        report["result"] = "PASS"
        print(f"All {len(checks)} API checks passed.")
    except Exception as error:
        report["result"] = "FAIL"
        report["error"] = str(error)
        raise
    finally: write_report("api-smoke.json", report)

if __name__ == "__main__":
    try: main()
    except Exception as error:
        print("FAIL:", error, file=sys.stderr)
        sys.exit(1)
