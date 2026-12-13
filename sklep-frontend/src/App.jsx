import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRef, useState } from "react";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import { fetchProducts, placeOrder } from "./api";
import FreightPage from "./fracht/FreightPage";
import { styles } from "./App.styles";
import ProductPage from "./ProductPage";

const COFFEE_IMAGES = [
  "https://images.unsplash.com/photo-1559056199-641a0ac8b55e?auto=format&fit=crop&w=600&q=80",
  "https://images.unsplash.com/photo-1514432324607-a09d9b4aefdd?auto=format&fit=crop&w=600&q=80",
  "https://images.unsplash.com/photo-1497935586351-b67a49e012bf?auto=format&fit=crop&w=600&q=80",
];

function CatalogPage({ products, loading, cart, updateQuantity }) {
  return (
    <>
      <section style={styles.hero}>
        <h1 style={styles.heroTitle}>Świeżo palona kawa ziarnista i mielona</h1>
        <p style={styles.heroSubtitle}>
          Wybierz kawę, aby poznać jej profil smakowy lub dodać bezpośrednio do koszyka.
        </p>
      </section>

      <main style={styles.container}>
        {loading ? (
          <p style={{ textAlign: "center", color: "#6f5e53" }}>Ładowanie kaw z magazynu...</p>
        ) : (
          <div style={styles.grid}>
            {products.map((product, index) => {
              const inCartQty = cart[product.id]?.quantity || 0;
              const imgSrc = COFFEE_IMAGES[index % COFFEE_IMAGES.length];
              const productUrl = `/produkt/${product.slug || product.id}`;

              return (
                <div key={product.id} style={styles.card}>
                  <Link to={productUrl} style={{ textDecoration: "none", color: "inherit" }}>
                    <img src={imgSrc} alt={product.name} style={styles.cardImage} />
                  </Link>

                  <div style={styles.cardBody}>
                    <div style={styles.stockTag}>
                      {product.stock > 0
                        ? `W magazynie: ${product.stock} szt.`
                        : "Brak w magazynie"}
                    </div>

                    <Link to={productUrl} style={{ textDecoration: "none", color: "inherit" }}>
                      <h2 style={styles.cardTitle}>{product.name}</h2>
                    </Link>

                    {product.tagline && (
                      <p style={styles.cardTagline}>{product.tagline}</p>
                    )}

                    <p style={styles.cardPrice}>{product.price} PLN</p>

                    <div style={styles.cardActions}>
                      <Link to={productUrl} style={styles.detailsButton}>
                        Opis i profil
                      </Link>

                      <button
                        onClick={() => updateQuantity(product, 1)}
                        disabled={product.stock === 0 || inCartQty >= product.stock}
                        style={{
                          ...styles.addButton,
                          opacity: product.stock === 0 || inCartQty >= product.stock ? 0.5 : 1,
                          cursor:
                            product.stock === 0 || inCartQty >= product.stock
                              ? "not-allowed"
                              : "pointer",
                        }}
                      >
                        {inCartQty > 0 ? `W koszyku (${inCartQty})` : "+ Do koszyka"}
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </main>
    </>
  );
}

export default function App() {
  const queryClient = useQueryClient();
  const [cart, setCart] = useState({});
  const [isCartOpen, setIsCartOpen] = useState(false);
  const [notification, setNotification] = useState(null);
  // Klucz idempotencji żyje tak długo jak ten sam koszyk: ponowienie po błędzie sieci nie zdubluje zamówienia.
  const pendingOrder = useRef({ cartSignature: "", key: "" });

  const showNotification = (text, type = "success") => {
    setNotification({ text, type });
    setTimeout(() => setNotification(null), 5000);
  };

  const productsQuery = useQuery({ queryKey: ["products"], queryFn: fetchProducts });
  const products = productsQuery.data ?? [];

  const orderMutation = useMutation({
    mutationFn: placeOrder,
    onSuccess: (order) => {
      pendingOrder.current = { cartSignature: "", key: "" };
      setCart({});
      setIsCartOpen(false);
      showNotification(`Zamówienie #${order.id} przyjęte! Kwota: ${order.total_price} PLN`);
      // Stany magazynowe się zmieniły: odświeżamy listę i karty produktów.
      queryClient.invalidateQueries({ queryKey: ["products"] });
      queryClient.invalidateQueries({ queryKey: ["product"] });
    },
    onError: (error) => showNotification(error.message, "error"),
  });

  const updateQuantity = (product, delta) => {
    setCart((prev) => {
      const currentQty = prev[product.id]?.quantity || 0;
      const nextQty = currentQty + delta;

      if (nextQty <= 0) {
        const updated = { ...prev };
        delete updated[product.id];
        return updated;
      }

      if (nextQty > product.stock) return prev;

      return {
        ...prev,
        [product.id]: { product, quantity: nextQty },
      };
    });
  };

  const submitOrder = () => {
    const items = Object.values(cart).map((entry) => ({
      product_id: entry.product.id,
      quantity: entry.quantity,
    }));
    if (items.length === 0 || orderMutation.isPending) return;

    const cartSignature = JSON.stringify(items);
    if (pendingOrder.current.cartSignature !== cartSignature) {
      pendingOrder.current = { cartSignature, key: crypto.randomUUID() }; // inny koszyk = nowe zamówienie
    }
    orderMutation.mutate({ items, idempotencyKey: pendingOrder.current.key });
  };

  const cartItems = Object.values(cart);
  const totalCount = cartItems.reduce((sum, item) => sum + item.quantity, 0);
  const totalAmount = cartItems.reduce(
    (sum, item) => sum + Number(item.product.price) * item.quantity,
    0
  );

  return (
    <BrowserRouter>
      <div>
        {/* GÓRNY PASEK NAWIGACJI */}
        <header style={styles.navbar}>
          <div style={styles.navInner}>
            <Link to="/" style={styles.brand}>
              <span style={{ fontSize: 24 }}>☕</span>
              <span>Palarnia Rzemieślnicza</span>
            </Link>

            <nav style={styles.navLinks}>
              <Link to="/" style={styles.navLink}>Kawy</Link>
              <Link to="/fracht" style={styles.navLink}>Wycena frachtu</Link>
            </nav>

            <button onClick={() => setIsCartOpen(true)} style={styles.cartButton}>
              <span>🛒 Koszyk</span>
              {totalCount > 0 && <span style={styles.badge}>{totalCount}</span>}
            </button>
          </div>
        </header>

        {/* POWIADOMIENIE */}
        {productsQuery.isError && (
          <div style={{ ...styles.toast, backgroundColor: "#fdecea", color: "#b71c1c", borderColor: "#f5c6cb" }}>
            {productsQuery.error.message}
          </div>
        )}

        {notification && (
          <div
            style={{
              ...styles.toast,
              backgroundColor: notification.type === "error" ? "#fdecea" : "#e8f5e9",
              color: notification.type === "error" ? "#b71c1c" : "#1b5e20",
              borderColor: notification.type === "error" ? "#f5c6cb" : "#c8e6c9",
            }}
          >
            {notification.text}
          </div>
        )}

        {/* WIDOKI PODSTRON */}
        <Routes>
          <Route
            path="/"
            element={
              <CatalogPage
                products={products}
                loading={productsQuery.isPending}
                cart={cart}
                updateQuantity={updateQuantity}
              />
            }
          />
          <Route path="/fracht" element={<FreightPage />} />
          <Route
            path="/produkt/:slug"
            element={
              <ProductPage
                cart={cart}
                updateQuantity={updateQuantity}
                openCart={() => setIsCartOpen(true)}
              />
            }
          />
        </Routes>

        {/* WYSUWANY KOSZYK */}
        {isCartOpen && (
          <div style={styles.overlay} onClick={() => setIsCartOpen(false)}>
            <aside style={styles.drawer} onClick={(e) => e.stopPropagation()}>
              <div style={styles.drawerHeader}>
                <h2>Twój koszyk ({totalCount})</h2>
                <button onClick={() => setIsCartOpen(false)} style={styles.closeBtn}>
                  ✕
                </button>
              </div>

              <div style={styles.drawerBody}>
                {cartItems.length === 0 ? (
                  <p style={{ color: "#7a6a60", textAlign: "center", marginTop: 40 }}>
                    Twój koszyk jest obecnie pusty.
                  </p>
                ) : (
                  cartItems.map(({ product, quantity }) => (
                    <div key={product.id} style={styles.cartItem}>
                      <div>
                        <div style={{ fontWeight: 600 }}>{product.name}</div>
                        <div style={{ fontSize: 14, color: "#6f5e53" }}>
                          {product.price} PLN / szt.
                        </div>
                      </div>

                      <div style={styles.qtyControls}>
                        <button
                          onClick={() => updateQuantity(product, -1)}
                          style={styles.qtyBtn}
                        >
                          −
                        </button>
                        <span style={{ minWidth: 20, textAlign: "center" }}>{quantity}</span>
                        <button
                          onClick={() => updateQuantity(product, 1)}
                          disabled={quantity >= product.stock}
                          style={styles.qtyBtn}
                        >
                          +
                        </button>
                      </div>
                    </div>
                  ))
                )}
              </div>

              {cartItems.length > 0 && (
                <div style={styles.drawerFooter}>
                  <div style={styles.totalRow}>
                    <span>Suma do zapłaty:</span>
                    <strong>{totalAmount.toFixed(2)} PLN</strong>
                  </div>
                  <button
                    onClick={submitOrder}
                    disabled={orderMutation.isPending}
                    style={{ ...styles.checkoutButton, opacity: orderMutation.isPending ? 0.6 : 1 }}
                  >
                    {orderMutation.isPending ? "Wysyłanie zamówienia..." : "Złóż zamówienie"}
                  </button>
                </div>
              )}
            </aside>
          </div>
        )}
      </div>
    </BrowserRouter>
  );
}
