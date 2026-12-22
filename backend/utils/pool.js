import "dotenv/config";
import { Pool } from "pg";

// pg reads PGHOST/PGPORT/PGDATABASE/PGUSER/PGPASSWORD automatically.
// Use TLS for external databases; Compose's private database uses disable.
const sslMode = process.env.PGSSLMODE || "disable";
const config = {
  max: Number(process.env.PGPOOL_MAX || 10),
  idleTimeoutMillis: 20000,
  connectionTimeoutMillis: 5000,
  ssl: sslMode === "disable" ? false : {
    rejectUnauthorized: sslMode === "verify-full",
  },
};
if (process.env.DATABASE_URL) config.connectionString = process.env.DATABASE_URL;
export const pool = new Pool(config);
pool.on("error", (error) => console.error("Idle database connection:", error.message));

export async function waitForDatabase(attempts = 40, delayMs = 1500) {
  for (let attempt = 1; attempt <= attempts; attempt += 1) {
    try {
      await pool.query("SELECT 1");
      return;
    } catch (error) {
      if (attempt === attempts) throw error;
      console.log(`Waiting for PostgreSQL (${attempt}/${attempts})...`);
      await new Promise((resolve) => setTimeout(resolve, delayMs));
    }
  }
}
