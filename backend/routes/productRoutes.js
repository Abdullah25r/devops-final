import express from "express";
import { requireAdmin } from "../middleware/requireAdmin.js";
import { addProducts , deleteProduct, getLatestProducts, getProducts,updateProduct } from "../controllers/productController.js";
const router = express.Router();

router.get("/",getProducts)
router.post("/", requireAdmin, addProducts);
router.delete("/:id", requireAdmin, deleteProduct);
router.put("/:id", requireAdmin, updateProduct);
router.get("/latest", getLatestProducts);


export default router;
