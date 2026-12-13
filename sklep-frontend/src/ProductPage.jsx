import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { fetchProduct } from "./api";

const HERO_IMAGES = {
  default:
    "https://images.unsplash.com/photo-1559056199-641a0ac8b55e?auto=format&fit=crop&w=900&q=80",
};

export default function ProductPage({ cart, updateQuantity, openCart }) {
  const { slug } = useParams();
  const [qty, setQty] = useState(1);
  const { data: product, isPending, isError } = useQuery({
    queryKey: ["product", slug],
    queryFn: () => fetchProduct(slug),
  });

  if (isPending) {
    return <p style={{ textAlign: "center", padding: 60 }}>Ładowanie karty kawy...</p>;
  }

  if (isError) {
    return (
      <div style={{ textAlign: "center", padding: 60 }}>
        <h2>Nie znaleziono tej kawy</h2>
        <Link to="/" style={styles.backLink}>
          ← Wróć do pełnej oferty
        </Link>
      </div>
    );
  }

  const inCartQty = cart[product.id]?.quantity || 0;
  const maxCanAdd = Math.max(0, product.stock - inCartQty);

  const handleAdd = () => {
    if (maxCanAdd <= 0) return;
    const toAdd = Math.min(qty, maxCanAdd);
    updateQuantity(product, toAdd);
    setQty(1);
    openCart();
  };

  return (
    <div style={styles.page}>
      <div style={styles.container}>
        <Link to="/" style={styles.backLink}>
          ← Wróć do wszystkich kaw
        </Link>

        {/* SEKCJA 1: HERO PRODUKTU */}
        <section style={styles.heroGrid}>
          <div style={styles.imageWrapper}>
            <img src={HERO_IMAGES.default} alt={product.name} style={styles.heroImage} />
          </div>

          <div style={styles.buyBox}>
            <span style={styles.badge}>Świeże palenie rzemieślnicze</span>
            <h1 style={styles.title}>{product.name}</h1>

            <p style={styles.tagline}>
              {product.tagline ||
                "Wyselekcjonowane ziarna wypalane w małych partiach dla pełnej głębi aromatu."}
            </p>

            <div style={styles.priceRow}>
              <span style={styles.price}>{product.price} PLN</span>
              <span style={styles.stock}>
                {product.stock > 0 ? `Dostępne: ${product.stock} szt.` : "Wyprzedane"}
              </span>
            </div>

            {maxCanAdd > 0 ? (
              <div style={styles.actions}>
                <div style={styles.qtySelector}>
                  <button
                    onClick={() => setQty((q) => Math.max(1, q - 1))}
                    style={styles.qtyBtn}
                  >
                    −
                  </button>
                  <span style={{ minWidth: 28, textAlign: "center", fontWeight: 600 }}>
                    {qty}
                  </span>
                  <button
                    onClick={() => setQty((q) => Math.min(maxCanAdd, q + 1))}
                    style={styles.qtyBtn}
                  >
                    +
                  </button>
                </div>

                <button onClick={handleAdd} style={styles.primaryBtn}>
                  Dodaj do koszyka — {(Number(product.price) * qty).toFixed(2)} PLN
                </button>
              </div>
            ) : (
              <button disabled style={{ ...styles.primaryBtn, opacity: 0.5, cursor: "not-allowed" }}>
                {product.stock === 0
                  ? "Produkt chwilowo wyprzedany"
                  : "Maksymalna ilość już w koszyku"}
              </button>
            )}

            <ul style={styles.trustList}>
              <li>✓ Wysyłka w 24h od wypalenia</li>
              <li>✓ Szczelne opakowanie ze struną i zaworem</li>
              <li>✓ Darmowa dostawa od 150 PLN</li>
            </ul>
          </div>
        </section>

        {/* SEKCJA 2: PROFIL SENSORYCZNY (3 KAFELKI) */}
        <section style={styles.specsSection}>
          <div style={styles.specCard}>
            <span style={styles.specLabel}>Pochodzenie</span>
            <strong style={styles.specValue}>{product.origin || "Ameryka Południowa"}</strong>
          </div>
          <div style={styles.specCard}>
            <span style={styles.specLabel}>Stopień palenia</span>
            <strong style={styles.specValue}>{product.roast_level || "Średni (Omniroast)"}</strong>
          </div>
          <div style={styles.specCard}>
            <span style={styles.specLabel}>Nuty smakowe</span>
            <strong style={styles.specValue}>
              {product.flavor_notes || "Czekolada deserowa, orzech, karmel"}
            </strong>
          </div>
        </section>

        {/* SEKCJA 3: OPOWIEŚĆ O KAWIE */}
        <section style={styles.storySection}>
          <h2 style={styles.sectionHeading}>Dlaczego warto wybrać tę kawę?</h2>
          <p style={styles.storyText}>
            {product.description ||
              "Każdą partię wypalamy dopiero po wpłynięciu zamówienia, dzięki czemu kawa trafia do Twojego ekspresu lub kawiarki w szczycie swojego aromatu. Ziarna charakteryzują się niską kwasowością, aksamitnym body oraz długim, słodkim finiszem."}
          </p>
        </section>

        {/* SEKCJA 4: JAK ZAPARZYĆ */}
        <section style={styles.brewSection}>
          <h2 style={styles.sectionHeading}>Rekomendowany sposób parzenia</h2>
          <p style={styles.storyText}>
            {product.brewing_guide ||
              "Najlepiej sprawdza się w ekspresie ciśnieniowym, kawiarce oraz metodach przelewowych. Rekomendowana doza: 18 g kawy na 36 ml naparu (czas ekstrakcji: 26–30 sekund w temperaturze 93°C)."}
          </p>
        </section>
      </div>
    </div>
  );
}

const styles = {
  page: {
    padding: "28px 0 70px",
  },
  container: {
    maxWidth: 1100,
    margin: "0 auto",
    padding: "0 24px",
  },
  backLink: {
    display: "inline-block",
    marginBottom: 24,
    color: "#6f5e53",
    textDecoration: "none",
    fontWeight: 600,
  },
  heroGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))",
    gap: 40,
    backgroundColor: "#ffffff",
    padding: 32,
    borderRadius: 16,
    boxShadow: "0 4px 18px rgba(44, 30, 22, 0.08)",
    marginBottom: 32,
  },
  imageWrapper: {
    borderRadius: 12,
    overflow: "hidden",
  },
  heroImage: {
    width: "100%",
    height: "100%",
    minHeight: 340,
    objectFit: "cover",
    display: "block",
  },
  buyBox: {
    display: "flex",
    flexDirection: "column",
    justifyContent: "center",
  },
  badge: {
    display: "inline-block",
    width: "fit-content",
    backgroundColor: "#fef3c7",
    color: "#92400e",
    fontSize: 12,
    fontWeight: 700,
    padding: "4px 10px",
    borderRadius: 999,
    marginBottom: 12,
  },
  title: {
    fontSize: 34,
    lineHeight: 1.2,
    marginBottom: 12,
    textTransform: "capitalize",
  },
  tagline: {
    fontSize: 16,
    color: "#5c4d44",
    marginBottom: 24,
  },
  priceRow: {
    display: "flex",
    alignItems: "baseline",
    gap: 16,
    marginBottom: 24,
  },
  price: {
    fontSize: 30,
    fontWeight: 800,
    color: "#9a3412",
  },
  stock: {
    fontSize: 14,
    color: "#6f5e53",
  },
  actions: {
    display: "flex",
    gap: 12,
    marginBottom: 24,
    flexWrap: "wrap",
  },
  qtySelector: {
    display: "flex",
    alignItems: "center",
    border: "1px solid #d6ccc2",
    borderRadius: 8,
    padding: "0 8px",
    backgroundColor: "#faf8f6",
  },
  qtyBtn: {
    background: "none",
    border: "none",
    fontSize: 20,
    padding: "8px 10px",
    cursor: "pointer",
    fontWeight: 700,
  },
  primaryBtn: {
    flexGrow: 1,
    backgroundColor: "#2c1e16",
    color: "#ffffff",
    border: "none",
    borderRadius: 8,
    padding: "14px 24px",
    fontSize: 16,
    fontWeight: 700,
    cursor: "pointer",
  },
  trustList: {
    listStyle: "none",
    borderTop: "1px solid #eee",
    paddingTop: 16,
    color: "#5c4d44",
    fontSize: 14,
    display: "flex",
    flexDirection: "column",
    gap: 6,
  },
  specsSection: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))",
    gap: 20,
    marginBottom: 32,
  },
  specCard: {
    backgroundColor: "#ffffff",
    padding: 24,
    borderRadius: 14,
    boxShadow: "0 2px 10px rgba(44, 30, 22, 0.05)",
    display: "flex",
    flexDirection: "column",
    gap: 6,
  },
  specLabel: {
    fontSize: 13,
    textTransform: "uppercase",
    letterSpacing: 0.5,
    color: "#8c7a6e",
  },
  specValue: {
    fontSize: 18,
    color: "#2c1e16",
  },
  storySection: {
    backgroundColor: "#ffffff",
    padding: 32,
    borderRadius: 16,
    marginBottom: 24,
    boxShadow: "0 2px 10px rgba(44, 30, 22, 0.05)",
  },
  brewSection: {
    backgroundColor: "#efeae4",
    padding: 32,
    borderRadius: 16,
  },
  sectionHeading: {
    fontSize: 22,
    marginBottom: 12,
  },
  storyText: {
    fontSize: 16,
    color: "#4a3b32",
    lineHeight: 1.7,
    whiteSpace: "pre-line",
  },
};