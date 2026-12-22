export function requireAdmin(req, res, next) {
  if (!req.session?.isAdmin) return res.status(401).json({ message: "Admin login is required." });
  return next();
}
