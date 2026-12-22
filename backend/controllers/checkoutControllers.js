import { pool } from "../utils/pool.js";

const required = ["email", "first_name", "last_name", "address", "city", "postal_code", "phone_number"];
export async function getCheckoutInfo(req, res) {
  const { customer, order, order_items } = req.body || {};
  if (!customer || required.some((key) => typeof customer[key] !== "string" || !customer[key].trim()) ||
      customer.email.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(customer.email) ||
      !/^03\d{9}$/.test(customer.phone_number) ||
      ["first_name", "last_name", "city"].some((key) => customer[key].length > 100) ||
      customer.postal_code.length > 30 || customer.address.length > 1000 ||
      !Array.isArray(order_items) || order_items.length < 1 || order_items.length > 50) {
    return res.status(400).json({ message: "Valid customer details and 1-50 order items are required." });
  }
  const quantities = new Map();
  for (const item of order_items) {
    const id = Number(item.product_id);
    const quantity = Number(item.quantity);
    if (!Number.isInteger(id) || id < 1 || !Number.isInteger(quantity) || quantity < 1 || quantity > 99) {
      return res.status(400).json({ message: "Invalid product ID or quantity." });
    }
    quantities.set(id, (quantities.get(id) || 0) + quantity);
    if (quantities.get(id) > 99) return res.status(400).json({ message: "Maximum quantity per product is 99." });
  }
  const paymentMethod = order?.payment_method || customer.payment_method || "cod";
  if (paymentMethod !== "cod") return res.status(400).json({ message: "This demo supports cash on delivery." });
  const client = await pool.connect();
  try {
    await client.query("BEGIN");
    const { rows: products } = await client.query(
      "SELECT product_id, price, discount_price FROM products WHERE product_id = ANY($1::int[]) FOR SHARE",
      [[...quantities.keys()]],
    );
    if (products.length !== quantities.size) {
      await client.query("ROLLBACK");
      return res.status(400).json({ message: "One or more products no longer exist." });
    }
    // Prices and payment status come from the server, not browser input.
    const lineItems = products.map((product) => ({
      id: product.product_id,
      quantity: quantities.get(product.product_id),
      cents: Math.round(Number(product.discount_price ?? product.price) * 100),
    }));
    const totalCents = lineItems.reduce((sum, item) => sum + item.cents * item.quantity, 500);
    const totalAmount = totalCents / 100;
    const { rows: [savedCustomer] } = await client.query(`
      INSERT INTO customers(email,first_name,last_name,address,city,postal_code,phone_number,payment_method)
      VALUES($1,$2,$3,$4,$5,$6,$7,$8)
      ON CONFLICT(email) DO UPDATE SET first_name=EXCLUDED.first_name,last_name=EXCLUDED.last_name,
      address=EXCLUDED.address,city=EXCLUDED.city,postal_code=EXCLUDED.postal_code,
      phone_number=EXCLUDED.phone_number,payment_method=EXCLUDED.payment_method,updated_at=CURRENT_TIMESTAMP
      RETURNING customer_id`,
    [customer.email.toLowerCase().trim(),customer.first_name.trim(),customer.last_name.trim(),
      customer.address.trim(),customer.city.trim(),customer.postal_code.trim(),customer.phone_number,paymentMethod]);
    const shippingAddress = `${customer.address}, ${customer.city}, ${customer.postal_code}`;
    const { rows: [savedOrder] } = await client.query(`
      INSERT INTO orders(customer_id,total_amount,status,shipping_address,payment_method,payment_status)
      VALUES($1,$2,'pending',$3,$4,'pending') RETURNING order_id`,
    [savedCustomer.customer_id,totalAmount,shippingAddress,paymentMethod]);
    for (const item of lineItems) {
      await client.query("INSERT INTO order_items(order_id,product_id,quantity,price) VALUES($1,$2,$3,$4)",
        [savedOrder.order_id,item.id,item.quantity,item.cents / 100]);
    }
    await client.query("COMMIT");
    res.status(201).json({
      message: "Order placed successfully!", orderId: savedOrder.order_id,
      customerId: savedCustomer.customer_id, totalAmount,
    });
  } catch (error) {
    await client.query("ROLLBACK");
    console.error("Checkout failed:", error.message);
    res.status(500).json({ message: "Could not place the order. Please try again." });
  } finally { client.release(); }
}
