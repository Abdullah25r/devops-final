import "dotenv/config";
import { pool } from "./utils/pool.js";
import { bootstrap } from "./scripts/bootstrap.js";

try {
  await bootstrap();
  const { app, sessionStore } = await import("./index.js");
  const server = app.listen(Number(process.env.PORT || 3001), "0.0.0.0", () => {
    console.log(`TimePods API listening on ${process.env.PORT || 3001}`);
  });
  const shutdown = () => {
    const timer = setTimeout(() => process.exit(1), 10000).unref();
    server.close(async () => {
      sessionStore.close();
      await pool.end();
      clearTimeout(timer);
      process.exit(0);
    });
  };
  process.on("SIGTERM", shutdown);
  process.on("SIGINT", shutdown);
} catch (error) {
  console.error("Startup failed:", error.message);
  await pool.end();
  process.exit(1);
}
