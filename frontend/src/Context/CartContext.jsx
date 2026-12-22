import React, { createContext, useState, useEffect } from "react";
import toast from "react-hot-toast";

export const cartContext = createContext();
function normalize(product) {
  const id = Number(product.product_id ?? product.id);
  return { ...product, id, product_id: id,
    price: Number(product.discount_price ?? product.price),
    path: product.path || product.image,
    image: product.image || product.path,
    count: Math.min(99, Math.max(1, Number(product.count) || 1)) };
}
function restoreCart() {
  try {
    const saved = JSON.parse(localStorage.getItem("cartItems") || "[]");
    return Array.isArray(saved) ? saved.map(normalize).filter((p) => Number.isInteger(p.id) && p.id > 0) : [];
  } catch { return []; }
}
export function CartContext({ children }) {
  const [items, setItem] = useState(restoreCart);
  const [isCartOpen, setIsCartOpen] = useState(false);
  useEffect(() => {
    try { localStorage.setItem("cartItems", JSON.stringify(items)); }
    catch (error) { console.error("Could not save cart:", error.message); }
  }, [items]);
  function addProduct(product) {
    const item = normalize(product);
    if (!Number.isInteger(item.id) || item.id < 1) return toast.error("Please choose a valid product.");
    setItem((current) => {
      const existing = current.find((p) => p.id === item.id);
      return existing ? current.map((p) => p.id === item.id ? { ...p, count: Math.min(99, p.count + 1) } : p)
        : [...current, { ...item, count: 1 }];
    });
    toast.success(`${item.name} added to cart`);
  }
  function removeProduct(id) { setItem((current) => current.filter((p) => p.id !== Number(id))); }
  function increaseCount(id) {
    setItem((current) => current.map((p) => p.id === Number(id) ? { ...p, count: Math.min(99, p.count + 1) } : p));
  }
  function decreaseCount(id) {
    setItem((current) => current.map((p) => p.id === Number(id) ? { ...p, count: Math.max(1, p.count - 1) } : p));
  }
  function clearCart() { setItem([]); }
  return <cartContext.Provider value={{ items, addProduct, removeProduct, increaseCount, decreaseCount, clearCart,
    isCartOpen, openCart: () => setIsCartOpen(true), closeCart: () => setIsCartOpen(false),
    toggleCart: () => setIsCartOpen((open) => !open) }}>{children}</cartContext.Provider>;
}
