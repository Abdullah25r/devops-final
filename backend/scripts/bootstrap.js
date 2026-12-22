import "dotenv/config";
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import path from "node:path";
import bcrypt from "bcryptjs";
import { pool, waitForDatabase } from "../utils/pool.js";

const dbRoot = fileURLToPath(new URL("../../db/", import.meta.url));
export async function bootstrap() {
  await waitForDatabase();
  const client = await pool.connect();
  try {
    await client.query("BEGIN");
    await client.query("SELECT pg_advisory_xact_lock(4182026)");
    const schema = await readFile(path.join(dbRoot, "schema.sql"), "utf8");
    await client.query(schema);
    await client.query("INSERT INTO schema_migrations(version) VALUES ($1) ON CONFLICT DO NOTHING", ["001-initial"]);
    if (process.env.SEED_DEMO !== "false") {
      const { rows: [{ count }] } = await client.query("SELECT COUNT(*)::int AS count FROM products");
      // Seed only an empty catalogue; restarts must preserve user edits.
      if (count === 0) {
        const products = JSON.parse(await readFile(path.join(dbRoot, "seed-products.json"), "utf8"));
        for (const category of ["pods", "watch", "headphones", "extras"]) {
          await client.query("INSERT INTO categories(name) VALUES ($1) ON CONFLICT DO NOTHING", [category]);
        }
        for (const product of products) {
          await client.query(`INSERT INTO products(product_id,category_id,name,price,description,image,color,features)
            VALUES($1,(SELECT category_id FROM categories WHERE name=$2),$3,$4,$5,$6,$7,$8)
            ON CONFLICT(product_id) DO NOTHING`,
          [product.id,product.category,product.name,product.price,product.description,product.image,product.color,product.features]);
        }
        await client.query("SELECT setval(pg_get_serial_sequence('products','product_id'), (SELECT MAX(product_id) FROM products))");
      }
    }
    const name = process.env.ADMIN_NAME || "admin";
    const password = process.env.ADMIN_PASSWORD;
    const existing = await client.query("SELECT id FROM admins WHERE name=$1", [name]);
    if (existing.rowCount === 0) {
      if (!password || password.length < 12) throw new Error("ADMIN_PASSWORD must contain at least 12 characters.");
      await client.query("INSERT INTO admins(name,password) VALUES($1,$2)", [name, await bcrypt.hash(password, 12)]);
    }
    await client.query("COMMIT");
    console.log("Database schema, demo catalogue and admin account are ready.");
  } catch (error) {
    await client.query("ROLLBACK");
    throw error;
  } finally { client.release(); }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try { await bootstrap(); } catch (error) {
    console.error("Database setup failed:", error.message);
    process.exitCode = 1;
  } finally { await pool.end(); }
}
