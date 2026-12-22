import express from "express";
import helmet from "helmet";
import morgan from "morgan";
import cors from "cors";
import session from "express-session";
import connectPgSimple from "connect-pg-simple";
import os from "node:os";
import { pool } from "./utils/pool.js";
import productRoutes from "./routes/productRoutes.js";
import adminRoutes from "./routes/adminRoutes.js";
import checkoutRoutes from "./routes/checkoutRoutes.js";
import productDetailRoutes from "./routes/productDetailRoutes.js";
import commentRoutes from "./routes/commentRoutes.js";

export const app = express();
const instanceId = process.env.APP_INSTANCE_ID || os.hostname();
app.disable("x-powered-by");
app.set("trust proxy", 1);
app.use(helmet());
app.use(morgan("combined"));
app.use(express.json({ limit: "128kb" }));
app.use(express.urlencoded({ extended: false, limit: "128kb" }));

// Nginx serves the UI and API on one origin. Extra origins are only needed
// for the optional React dev server on localhost:3000.
const extraOrigins = (process.env.FRONTEND_URL || "http://localhost:3000")
  .split(",").map((value) => value.trim()).filter(Boolean);
app.use((req, res, next) => {
  const origin = req.get("origin");
  let allowed = !origin || extraOrigins.includes(origin);
  if (origin) {
    try { allowed ||= new URL(origin).host === req.get("host"); } catch { /* invalid origin */ }
  }
  if (!allowed && !["GET", "HEAD", "OPTIONS"].includes(req.method)) {
    return res.status(403).json({ error: "Origin is not allowed." });
  }
  return cors({ origin: allowed ? origin || false : false, credentials: true })(req, res, next);
});

const secret = process.env.SESSION_SECRET_KEY;
if (!secret || secret.length < 32) throw new Error("SESSION_SECRET_KEY must contain at least 32 characters.");
const PgStore = connectPgSimple(session);
export const sessionStore = new PgStore({ pool, tableName: "session", pruneSessionInterval: 900 });
app.use(session({
  name: "timepods.sid",
  store: sessionStore,
  secret,
  resave: false,
  saveUninitialized: false,
  cookie: {
    secure: process.env.SESSION_COOKIE_SECURE === "true",
    httpOnly: true,
    sameSite: "lax",
    maxAge: 8 * 60 * 60 * 1000,
  },
}));

app.get("/api/health", async (req, res) => {
  try {
    await pool.query("SELECT 1");
    res.set("Cache-Control", "no-store");
    res.json({ status: "ok", database: "connected", instance: instanceId });
  } catch {
    res.status(503).json({ status: "unhealthy", database: "unavailable", instance: instanceId });
  }
});
app.get("/api/instance", (req, res) => {
  res.set("Cache-Control", "no-store");
  res.json({ instance: instanceId });
});
app.use("/api/products", productRoutes);
app.use("/api/productdetails", productDetailRoutes);
app.use("/api/admin", adminRoutes);
app.use("/api/checkout", checkoutRoutes);
app.use("/api/comments", commentRoutes);
app.use((req, res) => res.status(404).json({ error: "API route not found." }));
app.use((error, req, res, next) => {
  console.error("Request failed:", error.message);
  if (res.headersSent) return next(error);
  return res.status(error.status || 500).json({ error: error.status === 400 ? "Invalid request body." : "Request failed." });
});
